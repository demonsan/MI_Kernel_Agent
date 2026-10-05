# GPU scheduling boundaries — DRAFT, NOT AN INSTALLED LOCK

A worktree, idle probe and Markdown lease ledger do not isolate a device.
Before any GPU job, obtain task-scoped authorization, bind the physical
resource and record the owner, process/job, time range and lease token in a
private task record. A failed or unavailable probe is **unknown**, not idle.
Neither this document nor a skill instruction grants GPU or administrative
permission.

| Resource scope | Work | Required coordination |
|---|---|---|
| `single-gpu` | Authorized functional/correctness tests or ordinary unprofiled single-GPU timing | Validated device identity and binding, enforceable per-device exclusive reservation **and** compatible node admission. Jobs may overlap only on independently reserved devices and only when the test protocol permits that overlap. |
| `node-exclusive` | Profiler/counter/trace sessions, multi-GPU work, or separately authorized global clock/power/debug changes | Exclusive node admission with all affected devices accounted for; no other GPU job on that node until capture and cleanup finish. |

An idle check establishes only what its probe can observe at one instant. It
is neither a lock nor proof that *a particular GPU* is idle if its check is
node-wide. Do not weaken an existing gate to manufacture per-device
parallelism. If the scheduler, idle mapping, leases or all-submitters
coordination are missing, do **not** run parallel GPU tests: choose one
supervised serial owner or defer the affected run. Do not seize an expired
lease without confirming the actual process has stopped.

Correctness and functional tests answer pass/fail, never supply rankings.
Timings obtained concurrently on *different* devices are comparable only if
the approved protocol has validated host load, power/thermal coupling,
memory/fabric effects and other tenants, with environment recorded through
the run. Otherwise mark timings contaminated and rerun under controlled
serial conditions. Never rank by profiler-instrumented time. This is a
policy proposal; no scheduler, lock or parallel-comparability study is
provided or claimed by this public repository.
