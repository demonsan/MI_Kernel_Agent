// Fresh round optimizers. The root remains a stable control plane; model rotation
// changes neither the task nor its budgets. No GPU command is executed here.
import { randomUUID } from 'node:crypto';

const text = (v, field) => { if (typeof v !== 'string' || !v.trim()) throw new Error(`${field} is required`); return v.trim(); };
const key = value => String(value).toLowerCase().replace(/[^a-z0-9]+/g, '');
export function normalizeOptimizerModels(rows, minimum = 2) {
  if (!Array.isArray(rows) || rows.length < minimum) throw new Error('Intake must confirm at least TWO different optimizer_models before automatic optimization');
  const identities = new Set(), modelIds = new Set(), routes = new Set();
  return rows.map(r => {
    const provider = text(r.provider, 'optimizer.provider'), model = text(r.model, 'optimizer.model');
    const identity = text(r.model_identity ?? r.resolved_name ?? model, 'optimizer.model_identity');
    const route = `${provider}/${model}`;
    if (routes.has(route) || identities.has(key(identity)) || modelIds.has(key(model))) throw new Error('Different endpoints or aliases of the SAME model do not count as different optimizers');
    routes.add(route); identities.add(key(identity)); modelIds.add(key(model));
    if (r.reasoning_effort !== undefined) text(r.reasoning_effort, 'optimizer.reasoning_effort');
    return { provider, model, model_identity: identity, ...(r.resolved_name ? { resolved_name: r.resolved_name } : {}),
      ...(r.reasoning_effort ? { reasoning_effort: r.reasoning_effort } : {}) };
  });
}
export function rotationEnabled(state) { return Boolean(state?.optimizer_models?.length >= 2); }
export function isCurrentOptimizer(state, actorId) {
  return rotationEnabled(state) && state.optimizer?.session_id === String(actorId) && state.optimizer.round === state.round && state.optimizer.phase === state.phase && !['finished', 'failed', 'interrupted'].includes(state.optimizer.status);
}
export function isOptimizerAuthor(state, actorId) {
  return state?.optimizer?.session_id === String(actorId) || (state?.optimizer_history ?? []).some(r => r.session_id === String(actorId));
}
export function nextOptimizerModels(state) {
  const models = state.optimizer_models;
  if (!models?.length) throw new Error('No confirmed model table: update intake, never guess a fallback');
  const start = state.last_optimizer_index === undefined ? 0 : (state.last_optimizer_index + 1) % models.length;
  return Array.from({ length: models.length }, (_, i) => ({ route: models[(start + i) % models.length], index: (start + i) % models.length }))
    .filter(x => key(x.route.model_identity) !== key(state.previous_round_model ?? state.last_optimizer_model ?? ''));
}
export async function resolveOptimizerModels(ctx, root, rows, signal, minimum = 2) {
  const models = normalizeOptimizerModels(rows, minimum);
  const allowed = ctx.get?.('subagentModelSelection')?.allowedModelsFor?.(root.session);
  if (!allowed) throw new Error('Model selection is not enabled for this session; intake must enable/confirm the child allowlist, not bypass it');
  const llm = ctx.get?.('llm') ?? ctx.llm;
  if (!llm?.resolveModelInfo || !llm?.resolveCallConfig) throw new Error('Live model identity/effort resolution is unavailable; mark the intake route unresolved');
  const names = new Set();
  for (const r of models) {
    if (!allowed.some(a => a.provider === r.provider && a.model === r.model)) throw new Error(`Optimizer route ${r.provider}/${r.model} is not allowed for this Session`);
    const info = await llm.resolveModelInfo(r.provider, r.model, signal);
    if (names.has(key(info.name))) throw new Error('The resolved metadata identifies duplicate optimizer models; aliases do not provide diversity');
    names.add(key(info.name)); r.resolved_name = info.name;
    if (r.model_identity === r.model) r.model_identity = info.name;
    await llm.resolveCallConfig({ provider: r.provider, model: r.model, ...(r.reasoning_effort ? { reasoningEffort: r.reasoning_effort } : {}) }, signal);
  }
  return normalizeOptimizerModels(models, minimum);
}
export function optimizerHandoff(state, rootDir) {
  const negatives = state.history.slice(-3).map(h => ({ round: h.round, phase: h.phase, champion: h.champion,
    evidence: h.evidence.map(e => ({ kernel: e.kernel, correctness: e.correctness, measurement: e.measurement, mechanism: e.mechanism, note: e.note, proof: e.proof })) }));
  return [
    `ROUND_OPTIMIZER: phase ${state.phase}, round ${state.round}. You alone perform this round's optimization; the parent is only its control plane.`,
    `Task root: ${rootDir}. Fixed objective: ${state.objective}. ONLY ${state.target_gfx}/${state.wiki_arch}.`,
    `Frozen spec ${state.spec_revision}; golden ${state.golden_revision}; native ${JSON.stringify(state.native_baseline)}; targets ${JSON.stringify(state.targets)}.`,
    `Current champion ${JSON.stringify(state.champion)}; global limits ${state.max_rounds} rounds / ${state.max_wall_seconds}s since ${state.started_at}. Never re-init or expand the goal/budget.`,
    'Fresh context: do NOT inherit the previous optimizer\'s plan as a rule. Re-analyze current behavior yourself. Previous raw evidence/negatives are observations, not architectural instructions.',
    JSON.stringify({ recent_evidence: negatives }),
    ...(state.skill_requirements ? [
      `MANDATORY METHODS (your own receipts; skills root ${state.skills_root ?? 'MI_Kernel_Agent/skills'}): call mi_skill for ${state.skill_requirements.optimizer.join(', ')} FIRST. The DSH skill tool or the parent's load does not count, and profile/analyze/code edits are refused until you have them.`,
      'Then USE them, do not merely read them: plan counters with kernel-wiki pmc_plan.py/bottleneck_pmc.py (--arch matching the pinned gfx), capture with the arch profiling skill (rocprofv3 under gpu-lock; narrow ATT then smallest PMC set), and run rocprof-report analyze_run.py / kernel-wiki capture_check.py on the capture; bind the analysis output as mi_loop profile analysis_path. Search existing optimization recipes with mi_wiki AND kernel-wiki query.py, citing page ids. Missing capability => say unknown and record the gap, never invent counters.'] : []),
    'Execute PROFILE -> your own same-arch mi_wiki analysis + reference retrieval -> mi_loop analyze (wiki review AND exactly two extra profile_directions) -> implementation.',
    'Use mi_loop status for the actual current round/champion. Hardware facts and tightly coupled optimization levers must come from YOUR current-round kernel-wiki receipts. Unknown is unknown, never another architecture\'s guess.',
    'You may use mi_worker/mi_branch and fresh subagents for distinct directions. Each child owns one worktree; it must do its own wiki queries. At default depth 2, root=0, you=1, writer=2, so writers cannot fan out again.',
    ...(state.measurement_protocol ? [`PERFORMANCE BASIS (frozen at intake): ${state.measurement_protocol.harness}(testGraph=True) from aiter ${state.measurement_protocol.aiter_commit}, num_iters=${state.measurement_protocol.num_iters}, num_warmup=${state.measurement_protocol.num_warmup}, num_rotate_args=${state.measurement_protocol.num_rotate_args}. Keep the candidate graph-capturable (no host sync or fresh allocation inside the call) and use this same harness for your own bring-up timing so numbers are comparable; the independent verifier's run of it ranks. rocprof/PMC/ATT/SPM runs diagnose and never rank.`] : []),
    'Bring up and debug only against public golden cases. Never read/write records/sealed, never certify your own code. Shared GPU commands require the gpu-lock skill and approved reservations. Profiled times do not rank.',
    'Collect every owned worker/job result, freeze source/build/code-object identity and write a compact handoff under records. Then report FROZEN/BLOCKED/FAILED candidates to the parent and FINISH. Parent registers an independent verifier, consumes gate/timing/profile evidence, settles, and AUTOMATICALLY launches the next confirmed different-model optimizer.',
    'No routine human questions. If blocked, report the concrete condition to the parent; only it owns stop/permissions/acceptance. Do not keep doing the next round yourself.',
    'Load prompts/kernel-loop-single.md and docs/fixed-round-loop.md only as needed; they describe contracts, not authority to run hardware.',
  ].join('\n');
}
export function createOptimizerRuntime({ ctx, readState, writeState, rootDir, provider = 'spawn', canStart }) {
  const live = new Map(), pending = new Set();
  const pause = (root, state, detail) => {
    state.status = 'PAUSED'; state.stage = 'STOP'; state.stop = { reason: 'permission', code: 'optimizer_model_unavailable', detail };
    state.revision += 1; writeState(root, state);
    return { status: state.status, round: state.round, needs_model_confirmation: true, detail };
  };
  return {
    async resolveModels(root, models, signal, minimum = 2) { return resolveOptimizerModels(ctx, root, models, signal, minimum); },
    async start(root, signal) {
      let state = readState(root);
      if ((Date.now() - state.started_at) / 1000 >= state.max_wall_seconds) throw new Error('Wall budget expired; model recovery cannot reset it');
      if (!rotationEnabled(state)) throw new Error('Intake optimizer_models confirmation is missing; do not continue under the old model');
      const old = state.optimizer;
      if (old && ['starting', 'running'].includes(old.status) && typeof ctx.agents?.get === 'function' && !live.has(old.session_id) && !pending.has(old.session_id) && !ctx.agents.get(old.session_id)) {
        old.status = 'interrupted';
        const row = state.optimizer_history?.find(h => h.session_id === old.session_id); if (row) row.status = 'interrupted';
        return pause(root, state, 'Previous optimizer is no longer live after restart. Reconcile owned jobs, then start a fresh optimizer under the same confirmed table and remaining budget.');
      }
      if (state.status === 'PAUSED' && state.stop?.code === 'optimizer_model_unavailable') {
        if ((Date.now() - state.started_at) / 1000 >= state.max_wall_seconds) throw new Error('Wall budget expired; model recovery cannot reset it');
        state.status = 'RUNNING'; state.stage = 'PROFILE'; state.profile = null; state.analysis = null; state.participants = {}; state.evidence = {};
      }
      if (state.status !== 'RUNNING' || state.stage !== 'PROFILE') throw new Error('Start a round optimizer only at PROFILE; settle the completed round first');
      if (state.optimizer?.round === state.round && !['failed', 'interrupted'].includes(state.optimizer.status)) throw new Error('This round already has an optimizer; do not create duplicate planners/writers');
      const service = ctx.get?.('subagents');
      const backend = service?.getProvider?.(provider);
      if (!service?.startActivation || !backend || backend.inheritsParentContext || !backend.capabilities?.agentOptions) return pause(root, state, 'A fresh in-process subagent backend with explicit model options is unavailable');
      let choice;
      for (const candidate of nextOptimizerModels(state)) {
        try {
          const allowed = ctx.get?.('subagentModelSelection')?.allowedModelsFor?.(root.session);
          const r = candidate.route;
          if (!allowed?.some(a => a.provider === r.provider && a.model === r.model)) throw new Error('Confirmed route is no longer allowed');
          const llm = ctx.get?.('llm') ?? ctx.llm;
          const info = await llm.resolveModelInfo(r.provider, r.model, signal);
          if (key(info.name) !== key(r.resolved_name ?? r.model_identity)) throw new Error('Resolved identity changed');
          await llm.resolveCallConfig({ provider: r.provider, model: r.model, ...(r.reasoning_effort ? { reasoningEffort: r.reasoning_effort } : {}) }, signal);
          const actual = { ...r, resolved_name: info.name };
          if (key(actual.model_identity) !== key(candidate.route.model_identity)) throw new Error('Confirmed model identity changed; re-confirm intake');
          choice = { ...candidate, route: actual }; break;
        } catch { /* only confirmed DIFFERENT models can be attempted; no same-model fallback */ }
      }
      if (!choice) return pause(root, state, 'No available, confirmed DIFFERENT optimizer model; update/restore the approved model table once');
      if (canStart && !canStart(root)) return { status: 'waiting-runtime-goal', round: state.round };
      if ((Date.now() - state.started_at) / 1000 >= state.max_wall_seconds) throw new Error('Wall budget expired during model resolution');
      const sessionId = `optimizer-${randomUUID()}`;
      const record = { session_id: sessionId, phase: state.phase, round: state.round, index: choice.index,
        ...choice.route, status: 'starting', started_at: Date.now() };
      state.last_optimizer_index = choice.index; state.last_optimizer_model = choice.route.model_identity;
      state.optimizer = record; state.optimizer_history ??= []; state.optimizer_history.push({ ...record });
      state.revision += 1; writeState(root, state); // reserve identity BEFORE materialization, so child tools see their authority
      pending.add(sessionId);
      try {
        const activation = await service.startActivation({ provider, label: `round-${state.round}-${choice.route.model_identity}`,
          childId: sessionId, request: { parent: root, cwd: rootDir(root), prompt: [{ type: 'text', text: optimizerHandoff(state, rootDir(root)) }],
            agentOptions: { provider: choice.route.provider, model: choice.route.model, ...(choice.route.reasoning_effort ? { reasoningEffort: choice.route.reasoning_effort } : {}) } }, signal, delivery: 'parent' });
        pending.delete(sessionId); live.set(sessionId, activation);
        const fresh = readState(root);
        if (fresh.optimizer?.session_id === sessionId) { fresh.optimizer.status = 'running'; fresh.revision += 1; writeState(root, fresh); }
        activation.result.then(result => {
          live.delete(sessionId);
          const latest = readState(root);
          const status = result.stopReason === 'completed' ? 'finished' : 'failed';
          const history = latest.optimizer_history.find(h => h.session_id === sessionId);
          if (history) { history.status = status; history.stop_reason = result.stopReason; }
          if (latest.optimizer?.session_id === sessionId) { latest.optimizer.status = status; latest.optimizer.stop_reason = result.stopReason; }
          latest.revision += 1; writeState(root, latest);
        }, () => {
          live.delete(sessionId);
          const latest = readState(root);
          const history = latest.optimizer_history.find(h => h.session_id === sessionId);
          if (history) history.status = 'failed';
          if (latest.optimizer?.session_id === sessionId) latest.optimizer.status = 'failed';
          latest.revision += 1; writeState(root, latest);
        }).catch(error => ctx.logger?.warn?.(`optimizer result tracking: ${String(error)}`));
        return { status: 'started', round: state.round, optimizer: record };
      } catch {
        pending.delete(sessionId);
        state = readState(root); state.optimizer.status = 'failed';
        const history = state.optimizer_history.find(h => h.session_id === sessionId); if (history) history.status = 'failed';
        return pause(root, state, 'Confirmed round optimizer could not start; no model/goal/budget substitution was made');
      }
    },
    async dispose() { await Promise.allSettled([...live.values()].map(a => a.dispose())); live.clear(); },
  };
}
