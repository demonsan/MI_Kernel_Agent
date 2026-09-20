# improvements/

Changes to the agent itself — its knowledge, its skills, its workflows, its
policies — and the record of which were admitted.

Reserved. Nothing here is wired up yet.

| Path | Holds |
|---|---|
| `proposals/` | A proposed change, its motivating evidence, and its expected effect |
| `ledger.md` | What was admitted, what was rejected, and what a later run overturned |
| [`sft-collection.md`](sft-collection.md) | Recording runs as training data: why it is middleware rather than a skill, and what a harness port needs |

The knowledge base already keeps a corrections ledger for facts it got
wrong. This directory generalizes that discipline to the agent's own
capabilities: a correction is only useful if the thing that produced the
error also changes.
