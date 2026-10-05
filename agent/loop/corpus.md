# Standalone Phase-1 corpus — DRAFT

At intake, the human may select a verified prototype, a private kernel
training corpus, or both as independently judged Phase-1 outcomes. Phase 1
can finish without production integration. Phase 2 is optional and needs
separate authorization of an exact accepted prototype and its destination.
A negative or inconclusive experiment may contribute to an honest corpus
without being represented as a successful performance result.

## Corpus Collector: two different duties

1. **Lossless capture** at a named checkpoint: invoke an approved session-log
   collector in whole-team mode, including inactive and replaced members.
   Preserve original bytes and a manifest. Mark live captures incomplete;
   recollect after members settle when complete trajectories are required.
   Do not let a model paraphrase logs and label the result as original data.
2. **Derived curation**, only from frozen task artifacts and copied logs:
   create *new*, explicitly labelled examples with paths/hashes to sources,
   code/build identity, inputs, independent correctness, unprofiled timing,
   diagnostic limits, Lead decision and arch/workload applicability. Keep
   `verified-positive`, `verified-negative`, `inconclusive` and invalid
   attempts separate. The Collector proposes labels; it cannot independently
   certify its own conclusions.

Raw logs, binaries and captures stay in approved private storage, not in
this public design repository. Index their hash, classification, location,
retention and backup owner in private task records. Freeze data-selection
rules and exclude held-out evaluation examples from training material.

## Distinguish a corpus from a reusable primitive

A trace is one run, not an optimization rule. A conditional optimization
primitive references a concrete A-without/B-with code transformation, target
arch and semantic/workload scope, predicted compiled effect and measurement
signal, independent correctness, valid A/A–A/B timing, negative controls,
contraindications and invalidation conditions. Its source and evidence remain
versioned privately. No claimed benefit is automatically transferable to a
different kernel, architecture or toolchain; combinations require a fresh
correctness and performance experiment.

Corpus admission is **separate** from prototype acceptance and subsequent
integration approval. An independent evaluator samples source hashes,
labels, omitted examples and held-out separation; a human authorizes the
exact private corpus revision and downstream use. A copied log directory
alone is not an admitted dataset, and an admitted dataset is not permission
to edit production code or publish internal material.
