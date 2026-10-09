import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { ContinuityError, loadContinuity, sha256 } from './continuity-state.mjs';
import { seal } from './seal.mjs';
import { apply } from './dsh-plugin.mjs';

const OBJECTIVE = 'Produce evidence-backed kernel examples';

function fixture(t) {
  const root = mkdtempSync(resolve('agent/runtime/continuity-test-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const put = (path, text) => {
    const file = join(root, path);
    mkdirSync(resolve(file, '..'), { recursive: true });
    writeFileSync(file, text, 'utf8');
  };
  put('records/goal.md', `# Goal\n${OBJECTIVE}\n`);
  put('records/checkpoints.md', '# Active: C1\n');
  put('records/branch-ledger.md', '# Lead branch ledger\n(no branches)\n');
  put('records/branches-state.json', JSON.stringify({ format: 1, branches: [] }));
  put('records/approvals/G1.md', 'Approved exact goal and spec\n');
  put('evidence/runs/r1/checkpoints/C1.md', '# C1 active\n');
  const start = () => seal(root, { action: 'init', runId: 'r1', objective: OBJECTIVE,
    checkpointId: 'C1', checkpointRecord: 'evidence/runs/r1/checkpoints/C1.md',
    approval: 'records/approvals/G1.md' });
  return { root, put, start };
}

function hasCode(code) {
  return error => error instanceof ContinuityError && error.code === code;
}

test('sealed state survives a cold reload and refuses a stale checkpoint', t => {
  const { root, put, start } = fixture(t);
  const state = start();
  assert.equal(state.revision, 1);
  assert.equal(loadContinuity(root, { liveJobs: [] }).activeCheckpoint.id, 'C1');
  put('records/checkpoints.md', '# Active: C2\n');
  assert.throws(() => loadContinuity(root, { liveJobs: [] }), hasCode('STALE_FILE'));
});

test('an open branch must match the current checkpoint and a real live job', t => {
  const { root, put, start } = fixture(t);
  const initial = start();
  put('records/branches/A.md', '# A: still running\n');
  put('records/branch-ledger.md', '# Lead branch ledger\nA running\n');
  put('records/branches-state.json', JSON.stringify({ format: 1, branches: [{
    id: 'A', status: 'running', ownerSessionId: 'teammate-1', jobId: 'subagent-1',
    checkpointId: 'C1', checkpointIndexSha256: initial.checkpointIndex.sha256,
    dependencies: [], record: { path: 'records/branches/A.md' },
  }] }));
  const updated = seal(root, { action: 'refresh' });
  assert.equal(updated.branches[0].record.sha256, sha256(readFileSync(join(root, 'records/branches/A.md'))));
  const live = [{ id: 'subagent-1', owner: 'teammate-1', status: 'running' }];
  assert.equal(loadContinuity(root, { liveJobs: live }).branches[0].id, 'A');
  assert.throws(() => loadContinuity(root, { liveJobs: [] }), hasCode('UNKNOWN_JOB'));
  assert.throws(() => loadContinuity(root, { liveJobs: [...live,
    { id: 'subagent-2', owner: 'teammate-1', status: 'running' }] }), hasCode('UNTRACKED_JOB'));
  put('records/checkpoints.md', '# Active: C2\n');
  put('evidence/runs/r1/checkpoints/C2.md', '# C2 active\n');
  assert.throws(() => seal(root, { action: 'refresh', checkpointId: 'C2',
    checkpointRecord: 'evidence/runs/r1/checkpoints/C2.md' }), hasCode('STALE_BRANCH'));
});

test('a refresh cannot silently remove an already recorded branch', t => {
  const { root, put, start } = fixture(t);
  const initial = start();
  put('records/branches/A.md', '# A completed\n');
  put('records/branch-ledger.md', '# Lead branch ledger\nA completed\n');
  put('records/branches-state.json', JSON.stringify({ format: 1, branches: [{
    id: 'A', status: 'completed', checkpointId: 'C1',
    checkpointIndexSha256: initial.checkpointIndex.sha256, dependencies: [],
    record: { path: 'records/branches/A.md' },
  }] }));
  seal(root, { action: 'refresh' });
  put('records/branches-state.json', JSON.stringify({ format: 1, branches: [] }));
  assert.throws(() => seal(root, { action: 'refresh' }), hasCode('LOST_BRANCH'));
});

test('a goal edit without a changed human approval cannot be resealed', t => {
  const { root, put, start } = fixture(t);
  start();
  put('records/goal.md', `# Goal\n${OBJECTIVE}\nNew acceptance threshold\n`);
  assert.throws(() => seal(root, { action: 'refresh' }), hasCode('APPROVAL_REQUIRED'));
});

test('the plugin re-injects after compaction and blocks stale tool dispatch', async t => {
  const { root, put, start } = fixture(t);
  start();
  const hooks = new Map();
  const events = [];
  const warnings = [];
  const agent = { id: 'lead', session: {
    header: { cwd: root }, snapshotEvents: () => events,
  } };
  const ctx = {
    agentTeams: { tryMembership: () => ({ role: 'lead' }), listMembers: () => [{ id: 'lead' }] },
    jobs: { list: () => [] },
    goals: { get: () => ({ phase: 'active', objective: OBJECTIVE }) },
    on: (event, fn) => { hooks.set(event, fn); },
    logger: { warn: warning => warnings.push(warning) },
  };
  apply(ctx, { taskRoot: root, sessionWorkspace: root });
  const pre = hooks.get('agent/pre-step');
  const next = () => Promise.resolve({ kind: 'enter', messages: [] });
  const first = await pre({ agent, step: 1 }, next);
  assert.equal(first.messages.length, 1);
  assert.match(first.messages[0].content[0].text, /Active checkpoint: C1/);
  const second = await pre({ agent, step: 2 }, next);
  assert.equal(second.messages.length, 0);
  events.push({ type: 'compaction/end', seq: 200, data: { turn: 2 } });
  const afterCompact = await pre({ agent, step: 2 }, next);
  assert.equal(afterCompact.messages.length, 1);
  put('records/branch-ledger.md', '# Changed without sealing\n');
  const recovery = await pre({ agent, step: 3 }, next);
  assert.equal(recovery.kind, 'enter');
  assert.match(recovery.messages.at(-1).content[0].text, /mi-kernel-continuity-blocked/);
  const gate = hooks.get('tools/pre-execute');
  const allow = () => Promise.resolve({ kind: 'allow' });
  const blocked = await gate({ agent, name: 'spawn_teammate' }, allow);
  assert.equal(blocked.kind, 'deny');
  assert.match(blocked.reason, /STALE_FILE/);
  assert.equal((await gate({ agent, name: 'edit', arguments: {
    file_path: join(root, 'records/branch-ledger.md'),
  } }, allow)).kind, 'allow');
  assert.equal((await gate({ agent, name: 'pwsh', arguments: {
    command: 'arbitrary shell command', workdir: root,
  } }, allow)).kind, 'deny');
  seal(root, { action: 'refresh' });
  assert.equal((await gate({ agent, name: 'spawn_teammate' }, allow)).kind, 'allow');
  assert.ok(warnings.length >= 2);
});

test('a plugin without explicit scope fails rather than silently disabling enforcement', () => {
  assert.throws(() => apply({ on() {} }, {}), /taskRoot and sessionWorkspace/);
});
