// MI Kernel Agent team plugin for DSH 0.2.1 Agent Teams.
//
// DSH already provides the roster, a durable task board (DAG + ready flag +
// CAS revisions), wake-on-message and parallel `subagent` activations. This
// plugin adds:
//   1. Auto-dispatch: a ready, unowned task tagged `mi-owner: <teammate>` is
//      reassigned to that teammate (as the Lead) and the teammate is woken.
//      The wake message names the worktree being handed over and the write scope.
//   2. Work context: each Team member gets a required runtime-context entry
//      (`mi-team:work`) listing its own work; re-emitted after compaction.
//   3. Authority: only the Lead creates/assigns tasks. A teammate may only
//      complete its own tasks, message the Lead (and its own subagents), and
//      dispatch work to its own subagents.
//   4. Worktree isolation: file-writing tools (`write`, `edit`) of a teammate
//      AND of its subagents are allowed only inside the write_scopes of the
//      teammate's in-progress tasks. `mi_candidate_pipeline` creates a git
//      worktree per candidate and scopes the writer to it.
//   5. Lead tools `mi_candidate_pipeline` and `mi_correctness_debug_round`.
// It never edits kernels, never runs GPU work and never marks anything correct.
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { isAbsolute, join, resolve } from 'node:path';
import {
  DEFAULT_AXES, candidatePipeline, debugRound, designRoundSpec, designSpaceDenial, dispatchMessage, planDispatch,
  insideAny, intakeDenial, intakeState, readTag, renderIntake, renderWorkContext, resolveScopes, sketchDenial,
  teammateTeamToolDenial, writeScopeDenial,
} from './policy.mjs';
import { ensureCandidateWorktree, repositoryRoot } from './worktree.mjs';

export { ensureCandidateWorktree } from './worktree.mjs';

export const name = 'mi-kernel-team';
export const inject = ['agentTeams', 'agents'];

const CONTEXT_ORDER = 126; // just after DSH's team:identity (125)
const RETRYABLE = new Set(['TEAM_TASK_STALE_REVISION', 'TEAM_TASK_BLOCKED', 'TEAM_TASK_INVALID_TRANSITION',
  'TEAM_TASK_ALREADY_CLAIMED', 'TEAM_TASK_DELETED', 'TEAM_TASK_NOT_FOUND']);
const TEAM_TOOLS = new Set(['team_task_create', 'team_task_update', 'send_message']);

function text(value) {
  return [{ type: 'text', text: value }];
}

export function apply(ctx, config = {}) {
  const autoDispatch = config.autoDispatch !== false;
  const enforceWriteScopes = config.enforceWriteScopes !== false;
  const messageTargets = config.teammateMessages === 'any' ? 'any' : 'lead-only';
  const writeTools = new Set(Array.isArray(config.writeTools) ? config.writeTools : ['write', 'edit']);
  const maxDebugRounds = Number.isSafeInteger(config.maxDebugRounds) && config.maxDebugRounds > 0 ? config.maxDebugRounds : 2;
  const maxContextItems = Number.isSafeInteger(config.maxContextItems) && config.maxContextItems > 0
    ? config.maxContextItems : 12;
  const positive = (value, fallback) => (Number.isSafeInteger(value) && value > 0 ? value : fallback);
  const defaultMinFamilies = positive(config.minDesignFamilies, 4);
  const defaultMinAxes = Math.min(positive(config.minDesignAxes, 3), defaultMinFamilies);
  const defaultMinSubagents = Number.isSafeInteger(config.minIdeationSubagents) && config.minIdeationSubagents >= 0
    ? config.minIdeationSubagents : 3; // 0 disables the subagent-count check
  const worktreeDirectory = typeof config.worktreeDirectory === 'string' && config.worktreeDirectory.trim()
    ? config.worktreeDirectory : 'worktrees'; // fallback pool; the DSH service uses its own `directory` config
  const readSpace = dir => {
    const file = dir ? join(dir, 'design-space.md') : undefined;
    return file && existsSync(file) ? readFileSync(file, 'utf8') : undefined;
  };
  const dispatchedAt = new Map(); // taskId -> ms when this process assigned it (subagent count window)
  const installed = new Map(); // agent -> disposer
  const leadTools = new Map(); // lead agent -> disposer
  const attempted = new Set(); // `${taskId}@${revision}`
  const scheduled = new Set(); // lead agents with a pending dispatch pass

  const dirOf = agent => ctx.get?.('workingDirectory')?.get?.(agent.session) ?? agent.session?.header?.cwd ?? process.cwd();

  // Team scope. Other Teams in the same DSH process (e.g. a task running its own
  // approved continuity plugin) must not be affected:
  //   excluded  — listed in excludeRootSessionIds: no tools, context, dispatch or enforcement at all;
  //   enabled   — listed in includeRootSessionIds, or its board has a task tagged mi-owner:/mi-stage:
  //               (created by the mi_* Lead tools or by hand): context, dispatch and enforcement apply;
  //   otherwise — only the Lead tools are offered so the Lead can opt in.
  const listOf = value => new Set((Array.isArray(value) ? value : []).map(String));
  const excludedRoots = listOf(config.excludeRootSessionIds);
  const includedRoots = listOf(config.includeRootSessionIds);
  const MI_TAG = /^\s*mi-(owner|stage):/mi;
  const isExcluded = lead => excludedRoots.has(String(lead?.id));

  // Intake gate: read host-attested human messages of the root session.
  const intakeGate = config.intakeGate !== false;
  const intakeRoots = listOf(config.intakeRootSessionIds);
  const intakeCache = new WeakMap(); // session -> { count, state }
  const humanTexts = session => {
    let events = [];
    try { events = session?.snapshotEvents?.() ?? []; } catch { events = []; }
    return { count: events.length, texts: events
      .filter(e => e?.type === 'user/message' && e.data?.source?.kind === 'user')
      .map(e => (e.data.content ?? []).map(b => (b?.type === 'text' ? b.text : '')).join('\n')) };
  };
  const intakeOf = lead => {
    if (!intakeGate || lead === undefined || isExcluded(lead)) return { required: false, approved: undefined };
    const cached = intakeCache.get(lead.session);
    const { count, texts } = humanTexts(lead.session);
    if (cached && cached.count === count) return cached.state;
    const state = intakeState(texts, intakeRoots.has(String(lead.id)));
    if (lead.session) intakeCache.set(lead.session, { count, state });
    return state;
  };

  const teamEnabled = lead => {
    if (lead === undefined || isExcluded(lead)) return false;
    if (includedRoots.has(String(lead.id)) || intakeOf(lead).required) return true;
    try { return ctx.agentTeams.listTasks(lead).some(t => MI_TAG.test(t.description ?? '')); } catch { return false; }
  };

  const childrenOf = agent => ctx.agents.list()
    .filter(child => child !== agent && child.session?.header?.parentSession === agent.id
      && ctx.agentTeams.tryMembership(child) === undefined)
    .map(child => ({ id: String(child.id), status: child.status }));

  /** The teammate responsible for an agent: itself, or the teammate its subagent tree hangs off. */
  const responsibleTeammate = agent => {
    const own = ctx.agentTeams.tryMembership(agent);
    if (own !== undefined) return own.role === 'teammate' ? { lead: own.root, name: own.name } : undefined;
    const members = new Map(); // session id -> { lead, name }
    for (const live of ctx.agents.list()) {
      const m = ctx.agentTeams.tryMembership(live);
      if (m?.role !== 'lead') continue;
      for (const row of ctx.agentTeams.listMembers(live)) {
        if (row.role === 'teammate') members.set(String(row.id), { lead: live, name: row.name });
      }
    }
    let id = agent.session?.header?.parentSession;
    for (let hops = 0; id !== undefined && hops < 16; hops++) {
      if (members.has(String(id))) return members.get(String(id));
      const next = ctx.agents.get(id)?.session?.header ?? ctx.get?.('sessions')?.get?.(id)?.header;
      id = next?.parentSession;
    }
    return undefined;
  };

  const render = agent => {
    const membership = ctx.agentTeams.tryMembership(agent);
    if (membership === undefined || !teamEnabled(membership.root)) return '';
    try {
      const lead = membership.root;
      const intake = membership.role === 'lead' ? renderIntake(intakeOf(lead)) : '';
      const work = renderWorkContext({
        role: membership.role, name: membership.name,
        tasks: ctx.agentTeams.listTasks(lead), members: ctx.agentTeams.listMembers(lead),
        children: membership.role === 'teammate' ? childrenOf(agent) : [], max: maxContextItems,
      });
      return [intake, work].filter(Boolean).join('\n');
    } catch (error) {
      ctx.logger?.warn?.(`mi-kernel-team: work context unavailable: ${String(error)}`);
      return '';
    }
  };

  const install = agent => {
    const membership = ctx.agentTeams.tryMembership(agent);
    if (installed.has(agent) || membership === undefined || isExcluded(membership.root)) return;
    const scoped = agent.ctx;
    if (scoped?.systemPrompt === undefined) return;
    installed.set(agent, scoped.systemPrompt.context({
      name: 'mi-team:work', order: CONTEXT_ORDER, required: true, text: () => render(agent),
    }));
  };

  const requireLead = (exec, lead, tool) => {
    if (exec.agent !== lead || ctx.agentTeams.tryMembership(exec.agent)?.role !== 'lead') {
      throw new Error(`${tool} is Team Lead only`);
    }
  };
  const teammateNames = lead => new Set(ctx.agentTeams.listMembers(lead)
    .filter(m => m.role === 'teammate' && m.status !== 'superseded').map(m => m.name));
  const createChain = async (lead, specs, first = []) => {
    const ids = {};
    let previous = first;
    for (const spec of specs) {
      const task = await ctx.agentTeams.createTask(lead, {
        subject: spec.subject, description: spec.description, blockedBy: previous, writeScopes: spec.writeScopes,
      });
      ids[spec.key] = task.id;
      previous = [task.id];
    }
    return ids;
  };

  const names = { type: 'string', pattern: '^[a-z][a-z0-9-]{0,63}$' };
  const pipelineTool = lead => ({
    name: 'mi_candidate_pipeline',
    description: 'Create the MI candidate pipeline on the Team task board: design → writer (bring-up) → hidden gate + performance, '
      + 'chained by blockers, tagged with mi-owner so each stage is assigned and its owner woken automatically when ready. '
      + 'Creates a git worktree per candidate (branch mi/<candidate_id>) and scopes the writer to it. Team Lead only.',
    parameters: {
      type: 'object', additionalProperties: false,
      required: ['candidate_id', 'hypothesis', 'design_owner', 'writer_owner', 'evidence_owner'],
      properties: {
        candidate_id: { type: 'string', pattern: '^[A-Za-z0-9_-]{1,64}$', description: 'Stable candidate id, e.g. cand-lds-swizzle.' },
        hypothesis: { type: 'string', description: 'One-paragraph mechanism and predicted, falsifiable effect.' },
        design_owner: { ...names, description: 'Architect teammate name.' },
        writer_owner: { ...names, description: 'Implementor teammate name.' },
        evidence_owner: { ...names, description: 'Evidence Owner teammate name (must differ from writer).' },
        golden_revision: { type: 'string', description: 'Current golden revision, if established.' },
        repo_dir: { type: 'string', description: 'Git repository for the worktree (default: your working directory).' },
        base: { type: 'string', description: 'Commit-ish the worktree starts from (default HEAD).' },
        records_dir: { type: 'string', description: 'Records directory (default <repo>/records/experiments/<candidate_id>).' },
        create_worktree: { type: 'boolean', description: 'Create the git worktree (default true). false: worktree_path must already exist.' },
        worktree_path: { type: 'string', description: 'Existing absolute worktree path when create_worktree is false.' },
        blocked_by: { type: 'array', items: { type: 'string' }, description: 'Existing task ids the design task waits for.' },
        sketch: { type: 'string', pattern: '^[A-Za-z0-9_-]{1,32}/F[0-9]{1,3}$', description: 'Design-space sketch this candidate promotes, e.g. r2/F3; must be a SKETCHED family of a completed mi_design_round.' },
      },
    },
    output: {
      schema: {
        type: 'object', additionalProperties: false, required: ['design', 'writer', 'perf', 'worktree'],
        properties: {
          design: { type: 'string' }, writer: { type: 'string' }, perf: { type: 'string' },
          worktree: { type: 'string' }, branch: { type: 'string' }, records: { type: 'string' },
          worktree_via: { type: 'string' },
        },
      },
      render: (_args, value) => text(JSON.stringify(value)),
    },
    async execute(args, exec) {
      requireLead(exec, lead, 'mi_candidate_pipeline');
      const members = teammateNames(lead);
      for (const field of ['design_owner', 'writer_owner', 'evidence_owner']) {
        if (!members.has(args[field])) throw new Error(`${field} "${args[field]}" is not a teammate`);
      }
      const sketchProblem = sketchDenial(args.sketch, ctx.agentTeams.listTasks(lead), readSpace);
      if (sketchProblem !== undefined) throw new Error(sketchProblem);
      const repoDir = resolve(dirOf(lead), args.repo_dir ?? '.');
      let tree;
      let branch;
      let via = 'provided';
      if (args.create_worktree === false) {
        if (!isAbsolute(args.worktree_path ?? '') || !existsSync(args.worktree_path)) {
          throw new Error('create_worktree:false needs an existing absolute worktree_path');
        }
        tree = resolve(args.worktree_path);
      } else {
        const made = await ensureCandidateWorktree({
          repoDir, candidateId: args.candidate_id, base: args.base, directory: worktreeDirectory,
          service: ctx.get?.('worktrees'), workingDirectory: ctx.get?.('workingDirectory'), lead, signal: exec.signal,
        });
        tree = made.path;
        branch = made.branch;
        via = made.via;
      }
      let rootForRecords = repoDir;
      try { rootForRecords = repositoryRoot(repoDir); } catch { /* not a repo: use repoDir */ }
      const records = resolve(rootForRecords, args.records_dir ?? join('records', 'experiments', args.candidate_id));
      for (const sub of ['design', 'implementation', 'evidence']) mkdirSync(join(records, sub), { recursive: true });
      const specs = candidatePipeline({
        candidateId: args.candidate_id, hypothesis: args.hypothesis,
        designOwner: args.design_owner, writerOwner: args.writer_owner, evidenceOwner: args.evidence_owner,
        goldenRevision: args.golden_revision, worktreePath: tree, recordsDir: records, baseDir: dirOf(lead),
        sketch: args.sketch,
      });
      const ids = await createChain(lead, specs, args.blocked_by ?? []);
      return { ...ids, worktree: tree.replace(/\\/g, '/'), ...branch ? { branch } : {}, records: records.replace(/\\/g, '/'), worktree_via: via };
    },
  });

  const debugTool = lead => ({
    name: 'mi_correctness_debug_round',
    description: 'After an Evidence Owner reports a hidden-gate FAIL, open the next correctness-debug round for that candidate: '
      + 'a debug task for the original writer in the same worktree, and a re-gate task for the Evidence Owner blocked by it. '
      + 'Refuses once the debug-round budget is spent (then do Lead triage). Team Lead only.',
    parameters: {
      type: 'object', additionalProperties: false, required: ['candidate_id', 'reproducer'],
      properties: {
        candidate_id: { type: 'string', pattern: '^[A-Za-z0-9_-]{1,64}$' },
        reproducer: { type: 'string', description: 'PUBLIC reproducer from the Evidence Owner: case IDs, V family, error class. Never hidden values.' },
      },
    },
    output: {
      schema: {
        type: 'object', additionalProperties: false, required: ['debug', 'regate', 'round'],
        properties: { debug: { type: 'string' }, regate: { type: 'string' }, round: { type: 'number' } },
      },
      render: (_args, value) => text(JSON.stringify(value)),
    },
    async execute(args, exec) {
      requireLead(exec, lead, 'mi_correctness_debug_round');
      const tasks = ctx.agentTeams.listTasks(lead).filter(t => readTag(t.description, 'mi-candidate') === args.candidate_id);
      const writer = tasks.find(t => readTag(t.description, 'mi-stage') === 'writer');
      const perf = tasks.find(t => readTag(t.description, 'mi-stage') === 'perf');
      if (!writer || !perf) throw new Error(`no writer/perf tasks found for candidate ${args.candidate_id}`);
      const used = tasks.filter(t => readTag(t.description, 'mi-stage') === 'debug').length;
      if (used >= maxDebugRounds) {
        throw new Error(`debug-round budget (${maxDebugRounds}) spent for ${args.candidate_id}: do Lead triage instead (bring-up-and-triage §4)`);
      }
      const worktree = readTag(writer.description, 'mi-worktree');
      const recordsScope = (writer.writeScopes ?? []).find(s => /\/implementation$/.test(s.replace(/\\/g, '/')));
      if (!worktree || !recordsScope) throw new Error('writer task lacks mi-worktree or records scope');
      const base = dirOf(lead);
      const specs = debugRound({
        candidateId: args.candidate_id, round: used + 1, reproducer: args.reproducer,
        writerOwner: readTag(writer.description, 'mi-owner'), evidenceOwner: readTag(perf.description, 'mi-owner'),
        worktreePath: worktree, recordsDir: resolve(base, recordsScope.replace(/[\\/]implementation$/, '')), baseDir: base,
      });
      const ids = await createChain(lead, specs);
      return { ...ids, round: used + 1 };
    },
  });

  const designRoundTool = lead => ({
    name: 'mi_design_round',
    description: 'Open a design-space round BEFORE choosing candidates: an ideation task for the Architect that must map the '
      + 'option space across distinct mechanism families/axes, fanning out one subagent per family in one message plus a '
      + 'red-team child, into <records>/design-space/<round>/design-space.md. Completion is gated on breadth. '
      + 'Pick candidates from it with mi_candidate_pipeline(sketch: "<round>/F<n>"). Team Lead only.',
    parameters: {
      type: 'object', additionalProperties: false, required: ['round', 'objective', 'architect'],
      properties: {
        round: { type: 'string', pattern: '^[A-Za-z0-9_-]{1,32}$', description: 'Round id, e.g. r1.' },
        objective: { type: 'string', description: 'What to improve and for which buckets/gfx; current evidence (baseline, ATT/PMC if any).' },
        architect: { ...names, description: 'Architect teammate name.' },
        min_families: { type: 'integer', minimum: 1, description: `Minimum considered families (default ${defaultMinFamilies}).` },
        min_axes: { type: 'integer', minimum: 1, description: `Minimum distinct axes (default ${defaultMinAxes}).` },
        axes: { type: 'array', items: { type: 'string' }, description: `Axes to cover (default: ${DEFAULT_AXES.join(', ')}).` },
        records_dir: { type: 'string', description: 'Round directory (default <your dir>/records/design-space/<round>).' },
        blocked_by: { type: 'array', items: { type: 'string' }, description: 'Task ids this round waits for (rarely needed: do not wait for ATT).' },
      },
    },
    output: {
      schema: {
        type: 'object', additionalProperties: false, required: ['task', 'directory'],
        properties: { task: { type: 'string' }, directory: { type: 'string' } },
      },
      render: (_args, value) => text(JSON.stringify(value)),
    },
    async execute(args, exec) {
      requireLead(exec, lead, 'mi_design_round');
      if (!teammateNames(lead).has(args.architect)) throw new Error(`architect "${args.architect}" is not a teammate`);
      const base = dirOf(lead);
      const roundDir = resolve(base, args.records_dir ?? join('records', 'design-space', args.round));
      const minFamilies = args.min_families ?? defaultMinFamilies;
      const spec = designRoundSpec({
        round: args.round, objective: args.objective, architect: args.architect, minFamilies,
        minAxes: args.min_axes ?? Math.min(defaultMinAxes, minFamilies), axes: args.axes, roundDir, baseDir: base,
        minSubagents: defaultMinSubagents,
      });
      mkdirSync(roundDir, { recursive: true });
      const task = await ctx.agentTeams.createTask(lead, {
        subject: spec.subject, description: spec.description, blockedBy: args.blocked_by ?? [], writeScopes: spec.writeScopes,
      });
      return { task: task.id, directory: roundDir.replace(/\\/g, '/') };
    },
  });

  /** Breadth gate when a teammate completes its ideation task. */
  const ideationDenial = async (agent, membership, args) => {
    if (args?.action !== 'complete' || typeof args.task_id !== 'string') return undefined;
    const task = ctx.agentTeams.listTasks(membership.root).find(t => t.id === args.task_id);
    if (!task || readTag(task.description, 'mi-stage') !== 'ideation') return undefined;
    const dir = readTag(task.description, 'mi-design-space');
    const file = dir ? join(dir, 'design-space.md') : undefined;
    const content = file && existsSync(file) ? readFileSync(file, 'utf8') : undefined;
    const minFamilies = Number(readTag(task.description, 'mi-min-families')) || defaultMinFamilies;
    const minAxes = Number(readTag(task.description, 'mi-min-axes')) || defaultMinAxes;
    const tagged = Number(readTag(task.description, 'mi-min-subagents'));
    const minSubagents = Number.isSafeInteger(tagged) && tagged >= 0 ? tagged : defaultMinSubagents;
    let childrenStarted;
    const since = dispatchedAt.get(task.id);
    const subagents = ctx.get?.('subagents');
    if (since !== undefined && subagents?.listChildren) {
      try {
        childrenStarted = (await subagents.listChildren(agent.id)).filter(c => Number(c.createdAt) >= since).length;
      } catch { childrenStarted = undefined; }
    }
    return designSpaceDenial(content, { minFamilies, minAxes, childrenStarted, minSubagents });
  };

  // Lead tools appear only for a Lead that actually has teammates, so ordinary
  // sessions (every root is an implicit Team Lead) are not cluttered.
  const syncLeadTools = lead => {
    let hasTeam = false;
    try {
      hasTeam = !isExcluded(lead)
        && ctx.agentTeams.listMembers(lead).some(m => m.role === 'teammate' && m.status !== 'superseded');
    } catch { hasTeam = false; }
    const current = leadTools.get(lead);
    if (hasTeam && current === undefined && lead.ctx?.tools !== undefined) {
      const disposers = [lead.ctx.tools.register(pipelineTool(lead)), lead.ctx.tools.register(debugTool(lead)),
        lead.ctx.tools.register(designRoundTool(lead))];
      leadTools.set(lead, () => { for (const d of disposers) d(); });
    } else if (!hasTeam && current !== undefined) {
      current();
      leadTools.delete(lead);
    }
  };

  const dispatch = async lead => {
    if (!teamEnabled(lead)) return;
    const tasks = ctx.agentTeams.listTasks(lead);
    const members = ctx.agentTeams.listMembers(lead);
    for (const step of planDispatch(tasks, members, attempted)) {
      attempted.add(`${step.taskId}@${step.revision}`);
      try {
        dispatchedAt.set(step.taskId, Date.now());
        const task = await ctx.agentTeams.updateTask(lead, {
          taskId: step.taskId, expectedRevision: step.revision, action: 'reassign', owner: step.owner,
        });
        // A resident owner enters its worktree before it reads the message; a cold one on agent/created.
        const ownerRow = members.find(m => m.name === step.owner);
        const resident = ownerRow && ctx.agents.get(ownerRow.id);
        if (resident) await bindWorktreeCwd(resident);
        await ctx.agentTeams.sendMessage(lead, {
          target: step.owner, content: text(dispatchMessage(task, ctx.agentTeams.listTasks(lead))),
          signal: AbortSignal.timeout(30_000),
        });
      } catch (error) {
        if (!RETRYABLE.has(error?.code)) ctx.logger?.warn?.(`mi-kernel-team: dispatch ${step.taskId} failed: ${String(error)}`);
      }
    }
  };

  const schedule = lead => {
    if (lead === undefined || scheduled.has(lead)) return;
    scheduled.add(lead);
    queueMicrotask(() => {
      scheduled.delete(lead);
      if (ctx.agents.get(lead.id) !== lead) return;
      syncLeadTools(lead);
      if (autoDispatch) void dispatch(lead).catch(error => ctx.logger?.warn?.(`mi-kernel-team: ${String(error)}`));
    });
  };

  // Put a writer/debug owner's working directory into its candidate worktree, once per (agent, task):
  // relative paths and the subagents it starts then land in the worktree. Evidence is never moved.
  const boundCwd = new Set(); // `${agentId}:${taskId}`
  const bindWorktreeCwd = async agent => {
    const membership = agent && ctx.agentTeams.tryMembership(agent);
    const directories = ctx.get?.('workingDirectory');
    if (membership?.role !== 'teammate' || !directories?.set || !teamEnabled(membership.root)) return;
    for (const task of ctx.agentTeams.listTasks(membership.root)) {
      const stage = readTag(task.description, 'mi-stage');
      const tree = readTag(task.description, 'mi-worktree');
      if (task.ownerName !== membership.name || task.status !== 'in_progress' || !tree || !['writer', 'debug'].includes(stage)) continue;
      const key = `${agent.id}:${task.id}`;
      if (boundCwd.has(key)) continue;
      boundCwd.add(key);
      if (!existsSync(tree) || insideAny(dirOf(agent), [tree])) continue;
      try { await directories.set(agent, tree); }
      catch (error) { ctx.logger?.warn?.(`mi-kernel-team: could not enter worktree ${tree}: ${String(error)}`); }
    }
  };

  const touch = agent => {
    install(agent);
    const membership = ctx.agentTeams.tryMembership(agent);
    if (membership !== undefined) schedule(membership.root);
  };

  // Authority and worktree isolation.
  ctx.on('tools/pre-execute', async (exec, next) => {
    const agent = exec.agent;
    if (agent === undefined) return next();
    const membership = ctx.agentTeams.tryMembership(agent);
    // Intake gate: the Lead of an intake-marked session builds nothing before human G0/G1 approval.
    if (membership?.role === 'lead' && membership.root === agent) {
      const reason = intakeDenial(exec.name, intakeOf(agent));
      if (reason !== undefined) return { kind: 'deny', reason };
    }
    if (exec.name === 'create_worktree' && membership?.role !== 'lead' && teamEnabled(responsibleTeammate(agent)?.lead)) {
      return { kind: 'deny', reason: 'Worktrees are created by the Lead\'s mi_candidate_pipeline (one per candidate, tied to its task write scope); use the worktree named in your dispatch message.' };
    }
    if (membership?.role === 'teammate' && TEAM_TOOLS.has(exec.name) && teamEnabled(membership.root)) {
      const ownChildIds = new Set(childrenOf(agent).map(c => c.id));
      const reason = teammateTeamToolDenial(exec.name, exec.arguments, { messageTargets, ownChildIds })
        ?? (exec.name === 'team_task_update' ? await ideationDenial(agent, membership, exec.arguments) : undefined);
      if (reason !== undefined) return { kind: 'deny', reason };
    }
    if (enforceWriteScopes && writeTools.has(exec.name)) {
      const owner = responsibleTeammate(agent);
      if (owner !== undefined && teamEnabled(owner.lead)) {
        const base = dirOf(owner.lead);
        const scopes = resolveScopes([...new Set(ctx.agentTeams.listTasks(owner.lead)
          .filter(t => t.ownerName === owner.name && t.status === 'in_progress')
          .flatMap(t => t.writeScopes ?? []))], base);
        const reason = writeScopeDenial(exec.arguments?.file_path, dirOf(agent), scopes, owner.name);
        if (reason !== undefined) return { kind: 'deny', reason };
      }
    }
    return next();
  });

  for (const agent of ctx.agents.list()) touch(agent);
  ctx.on('agent/created', ({ agent }) => { touch(agent); void bindWorktreeCwd(agent); });
  ctx.on('agent/status', ({ agent }) => { touch(agent); });
  ctx.on('agent/disposed', ({ agent }) => {
    installed.get(agent)?.();
    installed.delete(agent);
    leadTools.get(agent)?.();
    leadTools.delete(agent);
  });
  // Task-board and roster commits land as `team/task` / `team/member` events
  // in the Lead session; react to them without waiting for a model step.
  ctx.on('session/event', (session, event) => {
    if (event?.type !== 'team/task' && event?.type !== 'team/member') return;
    const lead = ctx.agents.get(session.id);
    if (lead !== undefined && ctx.agentTeams.tryMembership(lead)?.role === 'lead') schedule(lead);
  });
  ctx.effect(() => () => {
    for (const dispose of installed.values()) dispose();
    for (const dispose of leadTools.values()) dispose();
    installed.clear();
    leadTools.clear();
  }, 'mi-kernel-team');
}
