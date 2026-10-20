import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import {
  candidatePipeline, debugRound, designRoundSpec, designSpaceDenial, designatedOwner, dispatchMessage, handoffWorktrees, insideAny,
  intakeDenial, intakeState, renderIntake,
  parseDesignSpace, planDispatch, renderWorkContext, teammateTeamToolDenial, writeScopeDenial,
} from './policy.mjs';
import { apply, ensureCandidateWorktree } from './index.mjs';

const task = (id, over = {}) => ({ id, revision: 1, subject: `subject ${id}`, description: '',
  status: 'pending', blockedBy: [], writeScopes: [], ready: true, ...over });
const member = (name, over = {}) => ({ id: `s-${name}`, name, role: 'teammate', status: 'inactive', ...over });
const lead = { id: 's-lead', name: 'lead', role: 'lead', status: 'running' };
const ABS = process.platform === 'win32' ? 'C:/w' : '/w';

// ---- pure policy ---------------------------------------------------------
test('mi-owner tag is parsed only as a whole line with a valid teammate name', () => {
  assert.equal(designatedOwner(task('t1', { description: 'x\nmi-owner: implementor\ny' })), 'implementor');
  assert.equal(designatedOwner(task('t2', { description: 'see mi-owner: implementor' })), undefined);
  assert.equal(designatedOwner(task('t3', { description: 'mi-owner: Bad_Name' })), undefined);
});

test('only ready, unowned, pending tasks with an active designated teammate are dispatched', () => {
  const tasks = [
    task('t1', { description: 'mi-owner: impl' }),
    task('t2', { description: 'mi-owner: impl', ready: false }),
    task('t3', { description: 'mi-owner: impl', ownerName: 'impl', status: 'in_progress' }),
    task('t4', { description: 'mi-owner: gone' }),
    task('t5', { description: 'mi-owner: prov' }),
    task('t6', { description: 'no tag' }),
    task('t7', { description: 'mi-owner: lead' }),
  ];
  const members = [lead, member('impl'), member('gone', { status: 'failed' }), member('prov', { status: 'provisioning' })];
  assert.deepEqual(planDispatch(tasks, members), [{ taskId: 't1', revision: 1, owner: 'impl' }]);
  assert.deepEqual(planDispatch(tasks, members, new Set(['t1@1'])), []);
});

test('handoff message names the task worktree and the worktree handed over by the previous stage', () => {
  const writer = task('t2', { description: `mi-worktree: ${ABS}/repo/worktrees/c` });
  const perf = task('t3', { blockedBy: ['t2'], writeScopes: [`${ABS}/repo/records/c/evidence`],
    description: `mi-worktree: ${ABS}/repo/worktrees/c` });
  assert.deepEqual(handoffWorktrees(perf, [writer, perf]).map(w => w.path), [`${ABS}/repo/worktrees/c`]);
  const message = dispatchMessage(perf, [writer, perf]);
  assert.match(message, /Worktree handoff:\n- .*worktrees\/c \(this task\)/);
  assert.match(message, /You may write only inside: .*evidence/);
  const fromBlocker = dispatchMessage(task('t4', { blockedBy: ['t2'] }), [writer]);
  assert.match(fromBlocker, /worktrees\/c \(from t2\)/);
  assert.match(fromBlocker, /grants no write scope/);
});

test('teammates may only complete their own tasks and message the Lead or their own children', () => {
  assert.match(teammateTeamToolDenial('team_task_create', {}), /Only the Team Lead/);
  for (const action of ['claim', 'release', 'edit', 'set_dependencies', 'reopen', 'delete', 'reassign']) {
    assert.match(teammateTeamToolDenial('team_task_update', { action }), /only complete/);
  }
  assert.equal(teammateTeamToolDenial('team_task_update', { action: 'complete' }), undefined);
  assert.equal(teammateTeamToolDenial('send_message', { target: 'lead' }), undefined);
  assert.match(teammateTeamToolDenial('send_message', { target: 'evid' }), /only "lead"/);
  assert.equal(teammateTeamToolDenial('send_message', { target: 'child-1' }, { ownChildIds: new Set(['child-1']) }), undefined);
  assert.equal(teammateTeamToolDenial('send_message', { target: 'evid' }, { messageTargets: 'any' }), undefined);
});

test('write scope: inside allowed, outside/traversal/no-scope denied, case-insensitive on Windows', () => {
  const scopes = [`${ABS}/repo/worktrees/c`];
  assert.equal(writeScopeDenial('src/k.cpp', `${ABS}/repo/worktrees/c`, scopes, 'impl'), undefined);
  assert.equal(writeScopeDenial(`${ABS}/repo/worktrees/c/a/b.cpp`, '/', scopes, 'impl'), undefined);
  assert.match(writeScopeDenial(`${ABS}/repo/main.cpp`, '/', scopes, 'impl'), /outside the task's write scope/);
  assert.match(writeScopeDenial('../../main.cpp', `${ABS}/repo/worktrees/c`, scopes, 'impl'), /outside/);
  assert.match(writeScopeDenial(`${ABS}/repo/worktrees/c-evil/x`, '/', scopes, 'impl'), /outside/);
  assert.match(writeScopeDenial('x', `${ABS}`, [], 'impl'), /no in-progress task with a write scope/);
  if (process.platform === 'win32') assert.ok(insideAny('C:/W/REPO/worktrees/C/x', scopes));
});

test('pipeline and debug-round templates: tags, worktree scope, no self-certification', () => {
  const specs = candidatePipeline({ candidateId: 'cand-a', hypothesis: 'swizzle LDS', designOwner: 'arch',
    writerOwner: 'impl', evidenceOwner: 'evid', goldenRevision: 'G1',
    worktreePath: `${ABS}/repo/worktrees/cand-a`, recordsDir: `${ABS}/repo/records/experiments/cand-a`, baseDir: `${ABS}/repo` });
  assert.deepEqual(specs.map(s => s.key), ['design', 'writer', 'perf']);
  assert.equal(designatedOwner({ description: specs[1].description }), 'impl');
  assert.deepEqual(specs[1].writeScopes, ['worktrees/cand-a', 'records/experiments/cand-a/implementation']);
  assert.match(specs[1].description, /mi-worktree: .*worktrees\/cand-a/);
  assert.match(specs[2].description, /hidden gate ONCE/);
  assert.match(specs[2].description, /mi_correctness_debug_round/);
  assert.ok(!specs[2].writeScopes.some(s => s.includes('worktrees')), 'evidence never writes the worktree');
  assert.throws(() => candidatePipeline({ candidateId: 'c', hypothesis: 'h', designOwner: 'a',
    writerOwner: 'x', evidenceOwner: 'x', worktreePath: `${ABS}/t`, recordsDir: `${ABS}/r` }), /self-certification/);
  assert.throws(() => candidatePipeline({ candidateId: 'c', hypothesis: 'h', designOwner: 'a', writerOwner: 'x',
    evidenceOwner: 'y', worktreePath: `${ABS}/elsewhere/wt`, recordsDir: `${ABS}/repo/r`, baseDir: `${ABS}/repo` }),
  /not inside the Lead working directory/);
  const round = debugRound({ candidateId: 'cand-a', round: 1, reproducer: 'case 17 V2 tail, abs err',
    writerOwner: 'impl', evidenceOwner: 'evid', worktreePath: `${ABS}/repo/worktrees/cand-a`, recordsDir: `${ABS}/repo/r`, baseDir: `${ABS}/repo` });
  assert.deepEqual(round[0].writeScopes, ['worktrees/cand-a', 'r/implementation']);
  assert.equal(designatedOwner({ description: round[0].description }), 'impl');
  assert.equal(designatedOwner({ description: round[1].description }), 'evid');
  assert.match(round[0].description, /Public reproducer: case 17/);
});

test('teammate and lead contexts', () => {
  assert.equal(renderWorkContext({ role: 'lead', name: 'lead', tasks: [], members: [lead] }), '');
  const tasks = [
    task('t1', { status: 'in_progress', ownerName: 'impl', writeScopes: [`${ABS}/wt`],
      description: `mi-stage: writer\nmi-candidate: cand-a\nmi-worktree: ${ABS}/wt` }),
    task('t2', { description: 'mi-owner: impl', ready: false, blockedBy: ['t9'] }),
    task('t3', { description: 'no tag' }),
    task('t4', { status: 'in_progress', ownerName: 'gone' }),
  ];
  const members = [lead, member('impl'), member('gone', { status: 'failed' })];
  const mate = renderWorkContext({ role: 'teammate', name: 'impl', tasks, members, children: [{ id: 'c1', status: 'running' }] });
  assert.match(mate, /Only the Lead assigns tasks/);
  assert.match(mate, /worktree .*\/wt/);
  assert.match(mate, /Your write scope: .*\/wt/);
  assert.match(mate, /t2 .* blocked by t9/);
  assert.match(mate, /c1 running/);
  const boss = renderWorkContext({ role: 'lead', name: 'lead', tasks, members });
  assert.match(boss, /need your decision[\s\S]*t3/);
  assert.match(boss, /owner is not active[\s\S]*t4 .* owner gone/);
});

// ---- git worktree ----------------------------------------------------------
function tempRepo(t) {
  const dir = mkdtempSync(join(tmpdir(), 'mi-team-git-'));
  t.after(() => {
    try { execFileSync('git', ['-C', dir, 'worktree', 'prune']); } catch { /* ignore */ }
    rmSync(dir, { recursive: true, force: true });
  });
  const run = args => execFileSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  run(['init', '-q']);
  run(['config', 'user.email', 't@t']); run(['config', 'user.name', 't']);
  writeFileSync(join(dir, 'a.txt'), 'a');
  run(['add', '.']); run(['commit', '-qm', 'init']);
  return dir;
}

// ---- DSH wiring with a fake Agent Teams service ---------------------------
function fakeDsh(repo, services = {}) {
  const hooks = new Map();
  const contexts = [];
  const tools = new Map();
  const sent = [];
  const tasks = [];
  const mkAgent = (id, parentSession) => ({
    id, status: 'idle', session: { header: { parentSession, cwd: repo } },
    ctx: {
      systemPrompt: { context: entry => { contexts.push({ agent: id, entry }); return () => {}; } },
      tools: { register: def => { tools.set(def.name, def); return () => tools.delete(def.name); } },
    },
  });
  const leadAgent = mkAgent('s-lead');
  const impl = mkAgent('s-impl', 's-lead');
  const implChild = mkAgent('child-1', 's-impl');
  const roster = [lead, member('impl'), member('evid'), member('arch')];
  const agents = [leadAgent, impl, implChild];
  const children = []; // subagent catalog rows: { parent, id, createdAt }
  let nextId = 1;
  const view = t => ({ ...t, ready: t.blockedBy.every(b => tasks.find(x => x.id === b)?.status === 'completed') });
  const ctx = {
    logger: { warn: () => {} },
    on: (n, fn) => { hooks.set(n, fn); },
    effect: () => {},
    get: name => services[name] ?? (name === 'subagents'
      ? { listChildren: async id => children.filter(c => c.parent === id).map(({ id: cid, createdAt }) => ({ id: cid, createdAt, mode: 'continuable', label: 'x' })) }
      : undefined),
    agents: { list: () => agents, get: id => agents.find(a => a.id === id) },
    agentTeams: {
      tryMembership: a => a === leadAgent ? { role: 'lead', name: 'lead', root: leadAgent }
        : a === impl ? { role: 'teammate', name: 'impl', root: leadAgent } : undefined,
      listMembers: () => roster,
      listTasks: () => tasks.map(view),
      createTask: async (caller, req) => {
        assert.equal(caller, leadAgent);
        const t = { id: `task-${nextId++}`, revision: 1, subject: req.subject, description: req.description,
          status: 'pending', blockedBy: req.blockedBy ?? [], writeScopes: req.writeScopes ?? [] };
        tasks.push(t); return view(t);
      },
      updateTask: async (caller, req) => {
        assert.equal(caller, leadAgent);
        const t = tasks.find(x => x.id === req.taskId);
        if (t.revision !== req.expectedRevision) throw Object.assign(new Error('stale'), { code: 'TEAM_TASK_STALE_REVISION' });
        if (req.action === 'reassign') { t.status = 'in_progress'; t.ownerName = req.owner; }
        t.revision += 1; return view(t);
      },
      sendMessage: async (caller, req) => { assert.equal(caller, leadAgent); sent.push(req); return { messageId: 'm' }; },
    },
  };
  return { ctx, hooks, contexts, tools, sent, tasks, children, leadAgent, impl, implChild };
}

const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const fire = async f => { f.hooks.get('session/event')({ id: 's-lead' }, { type: 'team/task' }); await tick(); await tick(); };
const gate = (f, agent, name, args) => f.hooks.get('tools/pre-execute')({ agent, name, arguments: args }, async () => ({ kind: 'allow' }));

test('pipeline creates a worktree, chains stages, and every handoff names the worktree', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  apply(f.ctx);
  await tick();
  assert.ok(f.tools.has('mi_candidate_pipeline') && f.tools.has('mi_correctness_debug_round'));
  await assert.rejects(() => f.tools.get('mi_candidate_pipeline').execute({}, { agent: f.impl }), /Lead only/);
  const out = await f.tools.get('mi_candidate_pipeline').execute({ candidate_id: 'cand-a', hypothesis: 'h',
    design_owner: 'arch', writer_owner: 'impl', evidence_owner: 'evid' }, { agent: f.leadAgent });
  assert.ok(existsSync(out.worktree) && out.branch === 'mi/cand-a');
  assert.deepEqual(f.tasks.map(x => x.blockedBy), [[], [out.design], [out.writer]]);
  await fire(f);
  assert.deepEqual(f.sent.map(m => m.target), ['arch']);
  f.tasks[0].status = 'completed'; f.tasks[0].revision += 1;
  await fire(f);
  assert.equal(f.sent[1].target, 'impl');
  assert.match(f.sent[1].content[0].text, /Worktree handoff:[\s\S]*worktrees\/mi\/cand-a \(this task\)/);
  f.tasks[1].status = 'completed'; f.tasks[1].revision += 1;
  await fire(f);
  assert.equal(f.sent[2].target, 'evid');
  assert.match(f.sent[2].content[0].text, /worktrees\/mi\/cand-a/);
  // Gate FAIL -> Lead opens a debug round; budget is enforced.
  const round = await f.tools.get('mi_correctness_debug_round').execute({ candidate_id: 'cand-a', reproducer: 'case 3 V2' }, { agent: f.leadAgent });
  assert.equal(round.round, 1);
  await f.tools.get('mi_correctness_debug_round').execute({ candidate_id: 'cand-a', reproducer: 'case 4' }, { agent: f.leadAgent });
  await assert.rejects(() => f.tools.get('mi_correctness_debug_round').execute({ candidate_id: 'cand-a', reproducer: 'x' }, { agent: f.leadAgent }), /budget/);
});

test('team scope: other Teams are untouched; mi tags or includeRootSessionIds opt in; excluded roots get nothing', async t => {
  const repo = tempRepo(t);
  // Not opted in: no context, no enforcement, Lead tools offered so the Lead can opt in.
  const plain = fakeDsh(repo);
  apply(plain.ctx);
  await tick();
  assert.ok(plain.tools.has('mi_design_round'));
  assert.equal((await gate(plain, plain.impl, 'team_task_create', {})).kind, 'allow');
  assert.equal((await gate(plain, plain.impl, 'send_message', { target: 'evid' })).kind, 'allow');
  assert.equal((await gate(plain, plain.implChild, 'write', { file_path: join(repo, 'x.txt') })).kind, 'allow');
  assert.equal(plain.contexts.find(c => c.agent === 's-impl').entry.text(), '');
  // A tagged task opts the Team in.
  plain.tasks.push({ id: 'task-1', revision: 1, subject: 's', description: 'mi-stage: design', status: 'pending', blockedBy: [], writeScopes: [] });
  assert.equal((await gate(plain, plain.impl, 'team_task_create', {})).kind, 'deny');
  assert.match(plain.contexts.find(c => c.agent === 's-impl').entry.text(), /MI team work/);
  // Excluded root (e.g. a task with its own approved continuity plugin): nothing at all, even with tags.
  const other = fakeDsh(repo);
  other.tasks.push({ id: 'task-1', revision: 1, subject: 's', description: 'mi-owner: impl', status: 'pending', blockedBy: [], writeScopes: [] });
  apply(other.ctx, { excludeRootSessionIds: ['s-lead'] });
  await tick();
  await fire(other);
  assert.equal(other.tools.size, 0);
  assert.equal(other.contexts.length, 0);
  assert.equal(other.sent.length, 0, 'no auto-dispatch');
  assert.equal(other.tasks[0].ownerName, undefined);
  assert.equal((await gate(other, other.impl, 'write', { file_path: join(repo, 'x.txt') })).kind, 'allow');
  assert.equal((await gate(other, other.impl, 'team_task_create', {})).kind, 'allow');
});

test('pre-execute: teammate authority and write scope apply to the teammate and its subagents', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  apply(f.ctx, { includeRootSessionIds: ['s-lead'] });
  await tick();
  assert.equal((await gate(f, f.impl, 'team_task_create', {})).kind, 'deny');
  assert.equal((await gate(f, f.impl, 'team_task_update', { action: 'claim' })).kind, 'deny');
  assert.equal((await gate(f, f.impl, 'team_task_update', { action: 'complete' })).kind, 'allow');
  assert.equal((await gate(f, f.impl, 'send_message', { target: 'evid' })).kind, 'deny');
  assert.equal((await gate(f, f.impl, 'send_message', { target: 'lead' })).kind, 'allow');
  assert.equal((await gate(f, f.impl, 'send_message', { target: 'child-1' })).kind, 'allow');
  assert.equal((await gate(f, f.leadAgent, 'team_task_create', {})).kind, 'allow');
  // No in-progress task -> no writes for the teammate or its subagent; Lead unaffected.
  assert.match((await gate(f, f.impl, 'write', { file_path: join(repo, 'x.txt') })).reason, /no in-progress task/);
  assert.equal((await gate(f, f.implChild, 'write', { file_path: join(repo, 'x.txt') })).kind, 'deny');
  assert.equal((await gate(f, f.leadAgent, 'write', { file_path: join(repo, 'x.txt') })).kind, 'allow');
  const out = await f.tools.get('mi_candidate_pipeline').execute({ candidate_id: 'cand-b', hypothesis: 'h',
    design_owner: 'arch', writer_owner: 'impl', evidence_owner: 'evid' }, { agent: f.leadAgent });
  f.tasks[1].status = 'in_progress'; f.tasks[1].ownerName = 'impl';
  assert.equal((await gate(f, f.impl, 'edit', { file_path: join(out.worktree, 'k.cpp') })).kind, 'allow');
  assert.equal((await gate(f, f.implChild, 'write', { file_path: join(out.worktree, 'sub', 'k.cpp') })).kind, 'allow');
  assert.equal((await gate(f, f.impl, 'write', { file_path: join(out.records, 'implementation', 'n.md') })).kind, 'allow');
  assert.match((await gate(f, f.impl, 'write', { file_path: join(repo, 'a.txt') })).reason, /worktree isolation/);
  assert.equal((await gate(f, f.implChild, 'write', { file_path: join(out.records, 'evidence', 'x.md') })).kind, 'deny');
  assert.equal((await gate(f, f.impl, 'read', { file_path: join(repo, 'a.txt') })).kind, 'allow');
});

test('autoDispatch:false keeps context and tools but never reassigns', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  apply(f.ctx, { autoDispatch: false });
  await tick();
  await f.tools.get('mi_candidate_pipeline').execute({ candidate_id: 'c', hypothesis: 'h',
    design_owner: 'arch', writer_owner: 'impl', evidence_owner: 'evid' }, { agent: f.leadAgent });
  await fire(f);
  assert.equal(f.sent.length, 0);
});

// ---- design-space rounds ---------------------------------------------------
const GOOD_SPACE = [
  '# Design-space round r1',
  '## Considered families',
  '### F1: LDS swizzle | axis: memory-access-layout | status: SKETCHED',
  '### F2: Split-K | axis: work-decomposition | status: SKETCHED',
  '### F3: Double buffer | axis: pipelining-overlap | status: NEEDS-DIAGNOSIS',
  '### F4: Wider MFMA | axis: instruction-selection | status: REJECTED',
  '## Ranking',
  '| 1 | F1 |',
  '## Red-team',
  'F1 may not matter if the kernel is latency bound.',
].join('\n');

test('design-space gate: families, distinct axes, statuses, ranking, red-team, subagents', () => {
  const opts = { minFamilies: 4, minAxes: 3, minSubagents: 3, childrenStarted: 4 };
  assert.equal(designSpaceDenial(GOOD_SPACE, opts), undefined);
  assert.match(designSpaceDenial(undefined, opts), /design-space\.md is missing/);
  const one = '### F1: Only idea | axis: tiling-blocking | status: SKETCHED\n## Ranking\n## Red-team\n';
  const reason = designSpaceDenial(one, opts);
  assert.match(reason, /only 1 considered families/);
  assert.match(reason, /only 1 distinct axes/);
  const variants = ['### F1: a | axis: tiling-blocking | status: SKETCHED', '### F2: b | axis: tiling-blocking | status: SKETCHED',
    '### F3: c | axis: tiling-blocking | status: REJECTED', '### F4: d | axis: tiling-blocking | status: SKETCHED', '## Ranking', '## Red-team'].join('\n');
  assert.match(designSpaceDenial(variants, opts), /only 1 distinct axes .*variants of one idea/);
  assert.match(designSpaceDenial(GOOD_SPACE.replace('## Red-team', '## Notes'), opts), /Red-team/);
  assert.match(designSpaceDenial(GOOD_SPACE, { ...opts, childrenStarted: 1 }), /only 1 subagent/);
  assert.equal(designSpaceDenial(GOOD_SPACE, { ...opts, childrenStarted: undefined }), undefined, 'unknown window skips the child check');
  assert.match(designSpaceDenial(GOOD_SPACE.replace('status: REJECTED', 'status: maybe'), opts), /without a valid/);
  assert.equal(parseDesignSpace(GOOD_SPACE).families.length, 4);
});

test('design round spec and sketch provenance', () => {
  const spec = designRoundSpec({ round: 'r1', objective: 'cut LDS bank conflicts on bucket M', architect: 'arch',
    minFamilies: 4, minAxes: 3, roundDir: `${ABS}/repo/records/design-space/r1`, baseDir: `${ABS}/repo`, minSubagents: 3 });
  assert.deepEqual(spec.writeScopes, ['records/design-space/r1']);
  assert.equal(designatedOwner(spec), 'arch');
  assert.match(spec.description, /mi-stage: ideation/);
  assert.match(spec.description, /Fan out in ONE message/);
  assert.match(spec.description, /Do NOT wait for ATT\/PMC/);
  assert.throws(() => designRoundSpec({ round: 'r1', objective: 'x', architect: 'arch', minFamilies: 2, minAxes: 3,
    roundDir: `${ABS}/repo/d`, baseDir: `${ABS}/repo`, minSubagents: 1 }), /min_axes/);
  const specs = candidatePipeline({ candidateId: 'c1', hypothesis: 'h', designOwner: 'arch', writerOwner: 'impl', evidenceOwner: 'evid',
    worktreePath: `${ABS}/repo/worktrees/c1`, recordsDir: `${ABS}/repo/records/experiments/c1`, baseDir: `${ABS}/repo`, sketch: 'r1/F2' });
  assert.match(specs[0].description, /mi-sketch: r1\/F2/);
  assert.throws(() => candidatePipeline({ candidateId: 'c1', hypothesis: 'h', designOwner: 'arch', writerOwner: 'impl',
    evidenceOwner: 'evid', worktreePath: `${ABS}/repo/w`, recordsDir: `${ABS}/repo/r`, baseDir: `${ABS}/repo`, sketch: 'F2' }), /sketch/);
});

test('lead context asks for a design round when design is not ahead of implementation', () => {
  const writerOpen = task('t1', { status: 'in_progress', ownerName: 'impl', description: 'mi-stage: writer' });
  const text = renderWorkContext({ role: 'lead', name: 'lead', tasks: [writerOpen], members: [lead, member('impl')] });
  assert.match(text, /ideation rounds open 0, design cards open 0, writer\/debug open 1\. Design is not ahead/);
  const withRound = renderWorkContext({ role: 'lead', name: 'lead', members: [lead, member('impl')],
    tasks: [writerOpen, task('t2', { description: 'mi-stage: ideation' })] });
  assert.doesNotMatch(withRound, /Design is not ahead/);
});

test('mi_design_round: Architect completion is gated on breadth and on subagents started in the round', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  apply(f.ctx);
  await tick();
  const out = await f.tools.get('mi_design_round').execute({ round: 'r1', objective: 'reduce LDS conflicts', architect: 'impl' }, { agent: f.leadAgent });
  assert.ok(existsSync(out.directory));
  await fire(f);
  const round = f.tasks.find(x => x.id === out.task);
  assert.equal(round.ownerName, 'impl');
  assert.deepEqual(round.writeScopes, ['records/design-space/r1']);
  // The Architect (and its subagents) may write in the round directory.
  assert.equal((await gate(f, f.implChild, 'write', { file_path: join(out.directory, 'sketch-F1.md') })).kind, 'allow');
  const complete = () => gate(f, f.impl, 'team_task_update', { task_id: out.task, expected_revision: round.revision, action: 'complete' });
  assert.match((await complete()).reason, /design-space\.md is missing/);
  writeFileSync(join(out.directory, 'design-space.md'), '### F1: only | axis: tiling-blocking | status: SKETCHED\n## Ranking\n## Red-team\n');
  assert.match((await complete()).reason, /only 1 considered families/);
  writeFileSync(join(out.directory, 'design-space.md'), GOOD_SPACE);
  assert.match((await complete()).reason, /only 0 subagent/);
  f.children.push({ parent: 's-impl', id: 'old', createdAt: 0 });
  for (const id of ['c1', 'c2', 'c3']) f.children.push({ parent: 's-impl', id, createdAt: Date.now() });
  assert.equal((await complete()).kind, 'allow');
  // Other tasks are not affected by the ideation gate.
  assert.equal((await gate(f, f.impl, 'team_task_update', { task_id: 'task-999', action: 'complete' })).kind, 'allow');
});

test('sketch provenance: optional, but when given it must be a SKETCHED family of a completed round', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  apply(f.ctx);
  await tick();
  const pipe = extra => f.tools.get('mi_candidate_pipeline').execute({ candidate_id: `c${Math.random().toString(36).slice(2, 7)}`,
    hypothesis: 'h', design_owner: 'arch', writer_owner: 'impl', evidence_owner: 'evid', ...extra }, { agent: f.leadAgent });
  await pipe({}); // no sketch: allowed (intake/G0/G1 is the entry gate, not a design round)
  await assert.rejects(() => pipe({ sketch: 'r1/F1' }), /no design-space round "r1"/);
  const round = await f.tools.get('mi_design_round').execute({ round: 'r1', objective: 'map', architect: 'impl' }, { agent: f.leadAgent });
  await assert.rejects(() => pipe({ sketch: 'r1/F1' }), /not completed yet/);
  writeFileSync(join(round.directory, 'design-space.md'), GOOD_SPACE);
  f.tasks.find(x => x.id === round.task).status = 'completed';
  await assert.rejects(() => pipe({ sketch: 'r1/F4' }), /REJECTED, not SKETCHED/);
  await assert.rejects(() => pipe({ sketch: 'r1/F3' }), /NEEDS-DIAGNOSIS, not SKETCHED/);
  const ok = await pipe({ sketch: 'r1/F1' });
  assert.match(f.tasks.find(x => x.id === ok.design).description, /mi-sketch: r1\/F1/);
});

test('intake state: marker and approval only from human messages; revoke closes it again', () => {
  assert.deepEqual(intakeState(['hello']), { required: false, approved: undefined });
  assert.deepEqual(intakeState(['MI-INTAKE: optimize gemm']), { required: true, approved: undefined });
  assert.deepEqual(intakeState(['MI-G0G1-APPROVED: rc1']), { required: false, approved: undefined }, 'approval before marker does not count');
  assert.equal(intakeState(['MI-INTAKE', 'looks good\nMI-G0G1-APPROVED: plan@abc123 spec@def456']).approved, 'plan@abc123 spec@def456');
  assert.equal(intakeState(['MI-INTAKE', 'MI-G0G1-APPROVED: r1', 'MI-G0G1-REVOKED scope changed']).approved, undefined);
  assert.equal(intakeState([], true).required, true, 'intakeRootSessionIds forces the gate');
  assert.match(intakeDenial('spawn_teammate', { required: true }), /Intake gate: G0\/G1 is not approved/);
  assert.equal(intakeDenial('read', { required: true }), undefined, 'read-only intake work stays allowed');
  assert.equal(intakeDenial('spawn_teammate', { required: true, approved: 'x' }), undefined);
  assert.equal(intakeDenial('spawn_teammate', { required: false }), undefined);
  assert.match(renderIntake({ required: true }), /Intake gate OPEN/);
  assert.match(renderIntake({ required: true, approved: 'r1' }), /approved by the human \("r1"\)/);
});

test('intake gate on the Lead: blocks team building until the HUMAN approves; agent messages cannot approve', async t => {
  const repo = tempRepo(t);
  const f = fakeDsh(repo);
  const events = [];
  const human = text => events.push({ type: 'user/message', data: { source: { kind: 'user' }, content: [{ type: 'text', text }] } });
  const agentMsg = text => events.push({ type: 'user/message', data: { source: { kind: 'agent-message' }, content: [{ type: 'text', text }] } });
  f.leadAgent.session.snapshotEvents = () => events;
  apply(f.ctx);
  await tick();
  // Ordinary session (no marker): nothing blocked.
  assert.equal((await gate(f, f.leadAgent, 'spawn_teammate', {})).kind, 'allow');
  human('MI-INTAKE: optimize FP8 GEMM on gfx950');
  for (const tool of ['spawn_teammate', 'subagent', 'workflow', 'team_task_create', 'mi_candidate_pipeline', 'mi_design_round']) {
    assert.match((await gate(f, f.leadAgent, tool, {})).reason, /Intake gate/, tool);
  }
  assert.equal((await gate(f, f.leadAgent, 'read', { file_path: 'spec.md' })).kind, 'allow');
  assert.match(f.contexts.find(c => c.agent === 's-lead').entry.text(), /Intake gate OPEN/);
  // A teammate/agent relay or the Lead's own words cannot approve.
  agentMsg('MI-G0G1-APPROVED: forged');
  assert.equal((await gate(f, f.leadAgent, 'spawn_teammate', {})).kind, 'deny');
  human('Approved.\nMI-G0G1-APPROVED: runcfg@1a2b spec@3c4d plan@5e6f');
  assert.equal((await gate(f, f.leadAgent, 'spawn_teammate', {})).kind, 'allow');
  assert.match(f.contexts.find(c => c.agent === 's-lead').entry.text(), /approved by the human \("runcfg@1a2b spec@3c4d plan@5e6f"\)/);
  // The marked session is an MI team from the start: teammate rules apply even before the first mi task.
  assert.equal((await gate(f, f.impl, 'team_task_create', {})).kind, 'deny');
  human('MI-G0G1-REVOKED: budget change');
  assert.equal((await gate(f, f.leadAgent, 'spawn_teammate', {})).kind, 'deny');
  // Excluded roots are never gated.
  const g = fakeDsh(repo);
  g.leadAgent.session.snapshotEvents = () => [{ type: 'user/message', data: { source: { kind: 'user' }, content: [{ type: 'text', text: 'MI-INTAKE' }] } }];
  apply(g.ctx, { excludeRootSessionIds: ['s-lead'] });
  assert.equal((await gate(g, g.leadAgent, 'spawn_teammate', {})).kind, 'allow');
});
// ---- worktrees ----------------------------------------------------------------
function hookRepo(t) {
  const repo = tempRepo(t);
  const marker = join(repo, '..', `hook-ran-${Math.random().toString(36).slice(2)}`);
  t.after(() => rmSync(marker, { force: true }));
  writeFileSync(join(repo, '.git', 'hooks', 'post-checkout'), `#!/bin/sh\necho ran > "${marker.replace(/\\/g, '/')}"\n`, { mode: 0o755 });
  return { repo, marker };
}

test('git fallback: mi/<cand> worktree, repository hooks never run, excluded, reused', async t => {
  const { repo, marker } = hookRepo(t);
  // Control: a plain `git worktree add` in this repository DOES run the hook.
  execFileSync('git', ['-C', repo, 'worktree', 'add', '-b', 'control', join(repo, '..', `ctl-${Math.random().toString(36).slice(2)}`)], { stdio: 'ignore' });
  assert.ok(existsSync(marker), 'control: the post-checkout hook runs without protection');
  rmSync(marker, { force: true });
  const made = await ensureCandidateWorktree({ repoDir: repo, candidateId: 'cand-a' });
  assert.equal(made.via, 'git');
  assert.equal(made.branch, 'mi/cand-a');
  assert.match(made.path.replace(/\\/g, '/'), /worktrees\/mi\/cand-a$/);
  assert.ok(existsSync(join(made.path, 'a.txt')), 'checked out');
  assert.equal(existsSync(marker), false, 'repository hook must not run in the plugin process');
  assert.match(readFileSync(join(repo, '.git', 'info', 'exclude'), 'utf8'), /^\/worktrees\/$/m);
  assert.equal(execFileSync('git', ['-C', repo, 'status', '--porcelain'], { encoding: 'utf8' }).trim(), '');
  const again = await ensureCandidateWorktree({ repoDir: repo, candidateId: 'cand-a' });
  assert.deepEqual([again.via, again.created], ['existing', false]);
});

test('DSH worktree service path: Lead is pointed at the repo for creation and restored afterwards', async t => {
  const repo = tempRepo(t);
  const dirs = new Map();
  const lead = { id: 'L', session: {} };
  const workingDirectory = { get: s => dirs.get(s) ?? 'C:/somewhere/else', set: async (agent, p) => { dirs.set(agent.session, p); return p; } };
  const calls = [];
  const service = {
    create: async (agent, req) => {
      calls.push({ cwd: workingDirectory.get(agent.session), req });
      const path = join(repo, 'worktrees', ...req.name.split('/'));
      execFileSync('git', ['-C', repo, 'worktree', 'add', '-b', req.name, path, req.from], { stdio: 'ignore' });
      await workingDirectory.set(agent, path); // the real service moves its caller
      return { path, branch: req.name, baseCommit: 'x', repositoryRoot: repo };
    },
  };
  const made = await ensureCandidateWorktree({ repoDir: repo, candidateId: 'cand-s', service, workingDirectory, lead });
  assert.equal(made.via, 'dsh-worktrees');
  assert.deepEqual(calls.map(c => c.req), [{ name: 'mi/cand-s', from: 'HEAD' }]);
  assert.equal(resolve(calls[0].cwd).toLowerCase(), realpathSync.native(repo).toLowerCase(), 'service ran from the repository');
  assert.equal(workingDirectory.get(lead.session), 'C:/somewhere/else', 'Lead working directory restored');
  const reuse = await ensureCandidateWorktree({ repoDir: repo, candidateId: 'cand-s', service, workingDirectory, lead });
  assert.equal(reuse.via, 'existing');
  assert.equal(calls.length, 1, 'existing worktree is reused, not recreated');
});

test('dispatch puts the writer (not Evidence) into the candidate worktree; teammates cannot create worktrees', async t => {
  const repo = tempRepo(t);
  const dirs = new Map();
  const workingDirectory = { get: s => dirs.get(s) ?? repo, set: async (agent, p) => { dirs.set(agent.session, p); return p; } };
  const f = fakeDsh(repo, { workingDirectory });
  apply(f.ctx, { includeRootSessionIds: ['s-lead'] });
  await tick();
  const out = await f.tools.get('mi_candidate_pipeline').execute({ candidate_id: 'cand-w', hypothesis: 'h',
    design_owner: 'arch', writer_owner: 'impl', evidence_owner: 'evid' }, { agent: f.leadAgent });
  assert.equal(workingDirectory.get(f.leadAgent.session), repo, 'Lead stays in its directory');
  f.tasks[0].status = 'completed'; f.tasks[0].revision += 1; // design done -> writer becomes ready
  await fire(f);
  assert.equal(f.tasks[1].ownerName, 'impl');
  assert.equal(resolve(workingDirectory.get(f.impl.session)).toLowerCase(), resolve(out.worktree).toLowerCase(), 'writer entered its worktree');
  assert.match((await gate(f, f.impl, 'create_worktree', { name: 'mine' })).reason, /created by the Lead/);
  assert.match((await gate(f, f.implChild, 'create_worktree', {})).reason, /created by the Lead/);
});
