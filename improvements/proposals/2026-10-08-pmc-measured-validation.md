# Proposal: PMC measured validation / bounded semantic corrections (D165)

**Status: evaluated draft / independent review pending; not self-admitted.** Internal-only. Human requested CPU-only consolidation/wiki correction, not corpus/GPU work; no commit/push. Actual handoff resumed at14:20CST after original11:30/12:30targets, reported late truthfully.

## Motivation and frozen baseline

[Status](<../../../stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md>), [audit](<../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_AUDIT.md>), [33 claim records](<../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_FINDINGS.json>) distinguish errors, overstated inferences, outdated no-runtime claims, and source-consistent now-measured relations. [Pre-edit snapshot](<../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_BEFORE/SNAPSHOT.json>) preserves exact **current uncommitted** content, not HEAD. Existing [corrections ledger](<../../skills/kernel-wiki/wiki/mi400/mi400-corrections-ledger.md>), [occupancy](<../../skills/kernel-wiki/wiki/mi400/mi400-occupancy-resources.md>), [PMC records](<../../skills/kernel-wiki/wiki/mi400/mi400-pmc-records.md>), [topology](<../../skills/kernel-wiki/wiki/mi400/mi400-soc-topology.md>) were already modified; edits must layer on top. Occupancy/topology remain byte-identical to snapshot.

Key contradictions: raw SQ level does not automatically integrate; no-suffix TCP selectors are not universally a row sum; an opcode/stepping throughput difference is not a demonstrated counting weight; 0 is not proof that an async path failed or that a limit was harmless; broad name-based process termination violates tenant isolation. 251.55cycle fit/equal counter values do not establish physical instance count/same wire. D93 spec comparison supplies missing width/row/block evidence but its naming-weight hypotheses must not themselves be promoted to measured units.

## Changes

- ONE [new measured-validation wiki page](<../../skills/kernel-wiki/wiki/mi400/mi450-pmc-measured-validation.md>), JSON frontmatter, archmi400/private/measured for specified quantitative claims; per-claim scope/sourcehashes, not whole hardware confidence.
- Targeted corrections in the affected existing pages plus append-only [wiki ledger](<../../skills/kernel-wiki/wiki/mi400/mi400-corrections-ledger.md>); no canonical config/event encoding, captured record, frozen baseline, or resource-capacityfact changes.
- Generated MI450 pages: correct [source data](<../../skills/kernel-wiki/data/mi450_bottleneck_pmc.json>) and narrowly update [renderer](<../../skills/kernel-wiki/scripts/bottleneck_pmc.py>); rerender **MI450 only** so future renders cannot restore wrong notes. Preserve every unchanged data key/metric formula and all source raw descriptions. No new binding of 74 conceptual catalog IDs.
- Add pageID to [manifest](<../../skills/kernel-wiki/data/manifest.json>) and rebuild [search index](<../../skills/kernel-wiki/data/search_index.json>). Not installing or publishing.

## Expected effect and invalidated conclusions

Retrieval should expose actual245/246selectedtargets + separate WMMA/LEVEL calibration, not “none has run.” It must retain production optimization/corpus and general units/instancebinding unverified. ValidatedWMMAweights128/2048/4096 are exact in measurednative16×16×K/FP32acc/wave32/R16,64,256; memoryEAWRREQ≈128Blogical/request is empirical, NOT absoluteHBMbytes. DerivedLEVEL+1singlewave integration is not arbitrarymultiwaveoccupancycertificate.

Invalidates downstream claims assigning physical rows from workgroup-wave parity, interpreting any no-suffix counter as total, automaticrawSQlevel latency, absoluteHBMbandwidth from×32alone, “0good/no-effect,” fixed5%2σportable noise threshold, universal/256utilization from historical fit, or mandatory broadpkill. Existing SPG capacities, safecluster/mask correctness, independentATTsingleopcode8cycletrace, and MI350sourcepack remain unaffected.

## Evaluation criteria selected before edits

1. Motivation cases: 33 audit records exactpre-editquotes; targeted wrong/overstated strings removed or explicitly scoped; rawcounter descriptions/encodings and accepted evidence untouched.
2. Numeric check: independent actualR6 audits and exactE13formulas, 8successfamilies1876case/114CK/1762PMC/440AA, excludedoldAPPEND19targetmissing never0; cite fullpath+SHA, per-code/SO/CO/shape/host/epoch/protocol.
3. Unaffected cases: occupancy/topology equal snapshot; all priorledger paragraphs preserved as prefix; original74catalogbindings/config and MI350generatedoutputs unchanged. Re-renderMI450only; no policy/AGENTedits.
4. Structural checks: `python scripts/validate.py`, `python scripts/build_indices.py`, MI450renderercheck; newpagevalidJSONfrontmatter and measuredperformance_claims required fields.
5. **Independent evaluation:** implementer2 reads actualD165delta (not entireHEADdiff), verifies measuredfacts/scope/sha and unchangedpre-existingwork. Author does not admit its own implementation.

## Admission

Until independent review returns, candidate changes are applied/evaluated, **not independently admitted**. Record outcome in [improvement ledger](<../ledger.md>) and wiki corrections ledger; failures/deferrals appended, not erased. No GPUquery/workload, corpus, commit/push, SDKswap, counter forcing, foreign cleanup.
