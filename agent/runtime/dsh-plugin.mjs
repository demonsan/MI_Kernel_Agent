// Optional Cordis plugin for an APPROVED MI Kernel Agent task. Mount only in a
// dedicated profile after records/continuity.json has been sealed. No DSH core
// patch is needed; without mounting this plugin the Markdown rules are advisory.
import { randomUUID } from 'node:crypto';
import { realpathSync } from 'node:fs';
import { isAbsolute, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadContinuity } from './continuity-state.mjs';

export const name = 'mi-kernel-continuity-guard';
export const inject = ['agentTeams', 'jobs', 'goals'];

function samePath(a, b) {
  const lhs = resolve(a);
  const rhs = resolve(b);
  return process.platform === 'win32' ? lhs.toLowerCase() === rhs.toLowerCase() : lhs === rhs;
}

function successfulCompactionSeq(agent) {
  for (const event of agent.session.snapshotEvents().slice().reverse()) {
    if (event.type === 'compaction/end' && !event.data.error) return event.seq;
  }
  return null;
}

function sourcedContext(text) {
  return {
    id: randomUUID(), role: 'user',
    content: [{ type: 'text', text }],
    source: { kind: 'mi-kernel-continuity' },
  };
}

function stateText(state) {
  const pending = state.branches.filter(branch => !['completed', 'failed', 'cancelled', 'superseded'].includes(branch.status));
  return `<mi-kernel-continuity>\nApproved objective: ${state.objective}\nRun: ${state.runId}; continuity revision: ${state.revision}\nActive checkpoint: ${state.activeCheckpoint.id}; index sha256: ${state.checkpointIndex.sha256}\nLead branch ledger sha256: ${state.branchLedger.sha256}\nOpen branches: ${JSON.stringify(pending.map(branch => ({ id: branch.id, status: branch.status, owner: branch.ownerSessionId ?? null, job: branch.jobId ?? null, dependencies: branch.dependencies })))}\nBefore new dispatch, reconcile task files and actual jobs. A branch that is ready is NOT whole-task completion. The Planner owns checkpoint meaning; the Lead owns branch/job state.\n</mi-kernel-continuity>`;
}

function sealCommand(taskRoot) {
  const script = fileURLToPath(new URL('./seal.mjs', import.meta.url));
  return `node "${script}" refresh --task-root "${resolve(taskRoot)}"`;
}

function repairAllowed(exec, taskRoot, workspace, plannerTarget) {
  if (['read', 'grep', 'glob', 'job_list', 'list_agents', 'team_task_get', 'team_task_list', 'get_goal', 'ask_user_question'].includes(exec.name)) return true;
  if (exec.name === 'update_goal' && exec.arguments?.action === 'resume') return true;
  if (exec.name === 'send_message' && plannerTarget && exec.arguments?.target === plannerTarget) return true;
  if (exec.name === 'pwsh') {
    return exec.arguments?.command === sealCommand(taskRoot)
      && samePath(exec.arguments?.workdir ?? workspace, workspace)
      && exec.arguments?.run_in_background !== true;
  }
  if (exec.name === 'edit' || exec.name === 'write') {
    const file = exec.arguments?.file_path;
    if (typeof file !== 'string') return false;
    try {
      const actual = realpathSync(resolve(workspace, file));
      return ['records/branch-ledger.md', 'records/branches-state.json']
        .some(name => samePath(actual, realpathSync(resolve(taskRoot, name))));
    } catch { return false; }
  }
  return false;
}

/** The configuration is deliberately exact to avoid blocking unrelated Web sessions. */
export function apply(ctx, config = {}) {
  const taskRoot = config.taskRoot;
  const sessionWorkspace = config.sessionWorkspace;
  if (typeof taskRoot !== 'string' || !isAbsolute(taskRoot)
    || typeof sessionWorkspace !== 'string' || !isAbsolute(sessionWorkspace)) {
    throw new Error('mi-kernel-continuity-guard: taskRoot and sessionWorkspace must be absolute paths');
  }
  const injected = new WeakMap();
  const target = agent => {
    if (!agent?.session?.header?.cwd || !samePath(agent.session.header.cwd, sessionWorkspace)) return false;
    return ctx.agentTeams.tryMembership(agent)?.role === 'lead';
  };
  const observedJobs = lead => {
    const ids = new Set([String(lead.id)]);
    for (const member of ctx.agentTeams.listMembers(lead)) ids.add(String(member.id));
    const result = new Map();
    for (const id of ids) {
      for (const job of ctx.jobs.list(id)) {
        if (String(job.owner) === id) result.set(String(job.id), {
          id: String(job.id), owner: id, status: job.status,
        });
      }
    }
    return [...result.values()];
  };
  const check = lead => {
    const goal = ctx.goals.get(lead);
    if (goal?.objective === undefined || goal.phase !== 'active') {
      throw new Error('Lead has no active persisted runtime goal matching the approved task');
    }
    return loadContinuity(taskRoot, {
      liveJobs: observedJobs(lead), goalObjective: goal.objective,
    });
  };

  // Runs at every model step, including goal continuations after compaction.
  // Delegate first so compaction registered downstream runs before validation;
  // compaction registered upstream has already run when this listener begins.
  ctx.on('agent/pre-step', async ({ agent, step }, next) => {
    const decision = await next();
    if (!target(agent) || decision.kind !== 'enter') return decision;
    let state;
    try { state = check(agent); }
    catch (error) {
      ctx.logger.warn(`MI continuity guard entered repair-only mode: ${String(error)}`);
      const recovery = `<mi-kernel-continuity-blocked>\nNo new branch/task/tool dispatch is allowed: ${String(error)}\nInspect the task-root goal, checkpoint, signed branches, Lead ledger and actual jobs. Coordinate checkpoint repairs with the Planner. Only the Lead may change its ledger and machine branch state. When reconciled, run this exact foreground command from the configured session workspace:\n${sealCommand(taskRoot)}\nThe command does NOT attest that a child job is alive; the runtime checks real jobs again after sealing. If the task root or live jobs cannot be reconciled, stop and ask the human instead of continuing from a compaction summary.\n</mi-kernel-continuity-blocked>`;
      return { ...decision, messages: [...decision.messages, sourcedContext(recovery)] };
    }
    const marker = `${state.revision}:${successfulCompactionSeq(agent)}`;
    if (step !== 1 && injected.get(agent) === marker) return decision;
    injected.set(agent, marker);
    return { ...decision, messages: [...decision.messages, sourcedContext(stateText(state))] };
  });

  // Protect against files/jobs changing BETWEEN the model preflight and a
  // tool dispatch. This applies to all Lead tools, not just spawn_teammate.
  ctx.on('tools/pre-execute', async (exec, next) => {
    if (!target(exec.agent)) return next();
    try { check(exec.agent); }
    catch (error) {
      const planner = ctx.agentTeams.listMembers(exec.agent).find(member => member.name === (config.plannerName ?? 'planner'));
      if (repairAllowed(exec, taskRoot, sessionWorkspace, planner?.target)) return next();
      ctx.logger.warn(`MI continuity guard denied ${exec.name}: ${String(error)}`);
      return { kind: 'deny', reason: `MI continuity state is stale or unverifiable: ${String(error)}` };
    }
    return next();
  });
}
