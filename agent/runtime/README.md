# MI Kernel continuity guard — opt-in runtime prototype

**DSH core code does not need to change.** DSH already exposes
`agent/pre-step` (model context/reject) and `tools/pre-execute` (tool deny).
`dsh-plugin.mjs` is a separate project-local Cordis plugin using those seams.
It is **not installed in the current Web session**. The example
[`cordis.patch.example.yml`](cordis.patch.example.yml) must be adapted for an
approved, dedicated profile; a patch file sitting here does not enable it.
Do not start a replacement Web server just to test this plugin.

## Scope of its guarantee

After G0/G1, before mounting the plugin, the Lead must have a *private* task
root with its approved `records/goal.md`, Planner `records/checkpoints.md`,
active `evidence/runs/<run-id>/checkpoints/<id>.md`, Lead
`records/branch-ledger.md`, `records/branches-state.json` and a separate human
approval file. The Lead sets the same-session runtime goal to the exact
approved objective and runs `seal.mjs init`; only then mount the plugin with
absolute `taskRoot` and exact `sessionWorkspace`. The plugin acts only on an
Agent Teams **Lead** in that workspace. It requires the DSH Agent Teams,
local jobs, and goal services. If any is absent, its `inject` dependencies
prevent mounting instead of silently claiming enforcement.

`records/branches-state.json` is the Lead-owned machine projection of the
branch ledger, for example:

```json
{
  "format": 1,
  "branches": [
    {
      "id": "A",
      "status": "running",
      "checkpointId": "C1",
      "checkpointIndexSha256": "<actual SHA-256 of records/checkpoints.md>",
      "dependencies": [],
      "ownerSessionId": "<teammate session id>",
      "jobId": "<background job id>",
      "record": { "path": "records/branches/A.md" }
    }
  ]
}
```

Use a private task root; neither the manifest nor internal evidence belongs
in a public remote. Initial example commands (run from this repo, supplying
**real approved paths** rather than the placeholders):

```text
node agent/runtime/seal.mjs init --task-root "<TASK_ROOT>" --run-id "<run-id>" --checkpoint-id C1 --checkpoint-record evidence/runs/<run-id>/checkpoints/C1.md --approval records/approvals/<approval-id>.md --objective "<approved goal sentence>"
node agent/runtime/seal.mjs refresh --task-root "<TASK_ROOT>"
```

The seal atomically writes `records/continuity.json`, pins the exact file
hashes, and never silently drops a previously tracked branch. Refresh after
any legitimate Planner checkpoint or Lead ledger/branch transition **before
new dispatch**. Open branches must explicitly reference the current checkpoint
hash; a changed checkpoint never silently re-scopes old work. An active
branch also needs a real matching live DSH background job in its owner's job
registry. A missing job, untracked job, stale hash, changed goal without a
different human approval, missing file, or inconsistent branch projection
fails closed. Versioned `goal.md`/checkpoint/ledger bytes are the durable
source; a compaction-generated summary is not.

On each Lead model step the plugin reads and validates the sealed files and
live jobs. It re-injects a bounded recovery reminder after a compaction or a
new turn. Before each Lead tool execution it rechecks again, so a stale file
or a just-finished job cannot authorize another dispatch. When invalid it
enters **repair-only mode**: reads, job/Team observation, messaging the named
Planner, edits of the Lead's existing ledger/machine projection, and an exact
foreground `seal.mjs refresh` command are allowed; new subagents, teammates,
GPU jobs and promotion tools are denied. The Lead must ask for human help if
reconciliation is impossible. Other teammates are not blocked by the Lead's
recovery guard; they still own and settle their existing children.

## What it does NOT prove

- **Not yet deployed or tested against a live DSH Web process.** Tests use a
  fake Cordis context and forced compaction event. Enabling the opt-in plugin
  in a dedicated profile, validating its exact DSH APIs and a real
  compaction/recovery run remain prerequisites before saying production
  continuity is guaranteed.
- This is an integrity and fail-closed preflight, **not a transactional job
  launcher, independent evaluator, GPU scheduler, or source of human approval**.
  The explicit `seal` command cannot prove a job is alive; the plugin checks
  DSH's live job registry. After a host crash, jobs missing from that registry
  remain `unknown` until a human or separate authoritative process reconciles
  them. Do not relabel `inactive` as completed or start a duplicate.
- A valid hash attests that a file did not change since sealing; it does not
  prove that the author interpreted a performance counter correctly or that
  the human approval is genuine. Preserve approvals and evidence separately.
  A compromised owner able to alter both a file and its seal remains outside
  this threat model. Files require the task's approved retention and backups.
- The plugin targets the configured Lead workspace only. Teammate tasks still
  receive goal/checkpoint revisions in their task packets; this plugin does
  not silently grant them permissions or rewrite their context.

Run the zero-GPU, zero-model regression suite directly (Node's `--test`
subprocess transport can be unavailable under confined Windows hosts):

```text
node agent/runtime/continuity.test.mjs
```
