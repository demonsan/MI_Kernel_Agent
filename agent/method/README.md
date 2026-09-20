# agent/method/

How results are judged.

| File | Holds |
|---|---|
| [`performance.md`](performance.md) | Roofline definitions, measurement protocol, evidence constraints |
| [`parameterization.md`](parameterization.md) | Tunable axes, extension envelopes, tuning-space pruning |

These are judgement criteria, not bounds on a run — which is why they are
separate from [`../policies/`](../policies/README.md). A policy says what a
run may do; a method says whether what it produced counts.
