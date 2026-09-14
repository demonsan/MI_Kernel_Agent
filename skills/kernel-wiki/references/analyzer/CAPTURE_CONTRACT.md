# CAPTURE_CONTRACT — Normalized Capture Object (analyzer v0.1)

**Status**: contract only. No engine code here.
**Scope**: vendor-neutral. No device-specific event names, block names, selectors,
capacities or tool versions appear in this document. Those live in a **rule pack**
(data, loaded at runtime) — see `ENGINE_INTERFACE.md`.

---

## 0. Why this document exists

The recurring failure this analyzer exists to prevent is: *analyse first, discover
later that the data could not support the claim.*

The normalized capture object is the **only** input to analysis. Therefore it must
be able to say, mechanically and before any metric is computed:

1. what kind of instrument produced it,
2. what identity (device, kernel, dispatch) the numbers belong to,
3. which signals were observed **simultaneously** (same pass) and which were not,
4. what time base and clock domain each number lives in,
5. what aggregation was already applied before the number reached the file,
6. **what is absent** — and absent must never be representable as `0`.

A normalizer that cannot fill a field **must emit the explicit unknown marker for
that field**. Silently defaulting is a contract violation.

---

## 1. Absence is a first-class value

Three states must be distinguishable for every scalar field in a capture:

| State | Representation | Meaning |
|---|---|---|
| **Observed** | `{"value": <number>, "status": "observed"}` | The instrument reported this number. |
| **Observed zero** | `{"value": 0, "status": "observed"}` | The instrument reported zero. **Still not automatically a negative result** — see `zero_positive_control` in §6. |
| **Absent** | `{"value": null, "status": "<absence-kind>"}` | No number exists. |

`<absence-kind>` is drawn from a **closed vocabulary**:

| Kind | Meaning |
|---|---|
| `not-collected` | The signal exists on this instrument and was simply not selected for this capture. Recoverable in the next capture. |
| `not-present-in-capture` | The artifact that would carry it is missing from the capture tree. |
| `not-emitted-by-tool` | The tool has no field for it, at this version. |
| `not-applicable` | Meaningless for this source kind (e.g. a cache-hit field on a power-telemetry record). |
| `unknown-semantics` | A value exists but its meaning, unit or scope is not established by the rule pack. **The value must not be used in arithmetic.** |
| `unknown` | None of the above can be determined. Weakest marker; must be rare and is itself reportable as a normalizer defect. |

**Hard rule**: `0` and `null` are never interchangeable. A normalizer that maps a
missing field to `0` produces an invalid capture and the engine must reject it
(exit code `3`, see `ENGINE_INTERFACE.md`).

---

## 2. Source kinds

Exactly three in v0.1. A capture object contains **one or more** `sources`, each with
exactly one `source_kind`.

| `source_kind` | What it fundamentally is | What it fundamentally is not |
|---|---|---|
| `counter-collection` | Aggregated event counts accumulated over a **collection window**, in the **counting block's** clock/unit domain, grouped into **passes**. | Not a timeline. Not wall time. Not per-wave. |
| `instruction-trace` | A timestamped record of instruction executions over a **subset** of the machine (a subset of engines / compute units / slots / waves). | Not whole-device. Not a cause. Not memory-subsystem state. |
| `power-telemetry` | A periodically sampled record of device-level electrical/thermal/frequency state, on its **own sampling clock**. | Not kernel-scoped. Not dispatch-aligned unless explicitly correlated. |

Each source kind carries a mandatory `coverage` object stating what fraction of the
machine and of the timeline it observed. `coverage.complete` is `false` for
`instruction-trace` unless the rule pack asserts otherwise.

---

## 3. Object layout

```
capture
├── capture_id                     string, stable, caller-assigned
├── schema_version                 integer, = 1
├── normalizer                     {name, version}
├── ingested_utc                   RFC-3339 string
├── target                         device/target identity  (§4)
├── sources[]                      one per instrument artifact set  (§5)
│   ├── source_id
│   ├── source_kind                counter-collection | instruction-trace | power-telemetry
│   ├── tool                       {name, version, version_status}
│   ├── config_archived            boolean  (§6, load-bearing)
│   ├── coverage                   {scope, complete, described}
│   ├── time_base                  (§7)
│   └── artifacts[]                {role, relative_path, sha256|null}
├── runs[]                         one per process execution  (§6)
│   ├── run_id
│   ├── source_id
│   ├── boot_epoch_id              string|null   — same value ⇒ same boot
│   ├── binary_id                  string|null   — same value ⇒ same binary
│   └── clock_regime_id            string|null   — same value ⇒ comparable clocks
├── groups[]                       collection groups / profiler passes  (§8)
├── dispatches[]                   kernel launch identities  (§9)
├── observations[]                 the numbers  (§10)
├── windows[]                      named analysis windows  (§11)
├── unknowns[]                     explicit register of everything absent  (§12)
└── provenance                     {rule_pack_id, rule_pack_version, notes[]}
```

---

## 4. `target` — device / target identity

| Field | Type | Rule |
|---|---|---|
| `target_id` | string \| unknown-marker | Opaque identity of the compute target. |
| `architecture` | string \| unknown-marker | As reported by the tool, verbatim. Never inferred from a product name. |
| `stepping` | string \| unknown-marker | **Default `unknown`.** Never assume a stepping. |
| `device_instance` | string \| unknown-marker | Which physical device in the node. |
| `topology` | object | Instance counts per hardware level, each an `unknown`-capable scalar. **All fields default to the absence marker.** |
| `topology_source` | enum | `tool-reported` \| `rule-pack` \| `assumed` \| `unknown`. `assumed` blocks every per-instance conversion (see `UNIT_CONVERSION_RULES.md` C3). |

> **Instance counts are a conversion precondition, not decoration.** If
> `topology_source != tool-reported`, per-instance ↔ per-device conversion is refused.

---

## 5. `sources[].tool`

| Field | Rule |
|---|---|
| `name`, `version` | Verbatim from the artifact. Never inferred. |
| `version_status` | `reported` \| `inferred-from-path` \| `unknown`. Only `reported` may be cited in a claim. |

## 6. `runs[]` and the three identity keys that gate comparison

A **run** is one process execution of the workload. Two observations are in the
**same run** only if they carry the same `run_id`.

| Key | Purpose | Consequence when values differ or are `null` |
|---|---|---|
| `run_id` | Simultaneity of execution | Differing ⇒ **cross-run**. Quantitative arithmetic across runs is refused (guardrail `cross_run_division`). |
| `boot_epoch_id` | Machine state continuity | Differing or `null` ⇒ cross-boot; run-to-run comparison is qualitative only. |
| `binary_id` | Binary identity | Differing or `null` ⇒ "same work" claims are refused. |
| `clock_regime_id` | Frequency/DVFS regime | Differing or `null` ⇒ cycles↔time conversions and cross-source time comparisons are refused. |

`config_archived` (on `sources[]`) records whether the instrument's own runtime
configuration was archived with the capture.

> **`config_archived = false` forces `programming_verified = false` on every
> observation from that source.** Without the configuration, neither selector
> programming nor counter-slot adjacency can be verified after the fact. This is
> not a warning; it is a precondition failure for several conversions and metrics.

---

## 7. `time_base` — time base and clock domain

Every source declares its own time base. Every timestamped or cycle-valued
observation inherits it unless it overrides it.

| Field | Type | Rule |
|---|---|---|
| `domain_id` | string | Opaque name of the clock domain (e.g. the counting block's domain, a device-fixed-frequency domain, a host domain). Two values are the same domain **only if the strings are equal**. |
| `domain_kind` | enum | `cycle-counter` \| `fixed-frequency` \| `host-wall` \| `sample-index` \| `unknown`. |
| `tick_unit` | enum | `cycles` \| `nanoseconds` \| `samples` \| `unknown`. |
| `frequency` | scalar \| absence | Ticks per second for this domain. |
| `frequency_status` | enum | `measured-in-window` \| `reported-constant` \| `derived-from-correlation` \| `assumed` \| `unknown`. |
| `frequency_window_ref` | window id \| absence | The window over which `frequency` is valid. |
| `correlated_domains[]` | list | Explicit pairs proving a mapping between two domains existed in the capture, each with its own evidence status. |
| `window_is_larger_than_dispatch` | boolean \| unknown | `true` when the counting window is known to extend beyond the dispatch. Forces every derived fraction to be labelled a **diluted lower bound**. |

> **`frequency_status ∈ {assumed, unknown}` refuses every cycles→time conversion**
> (`UNIT_CONVERSION_RULES.md` C2). A frequency measured in a *different* window than
> the one being converted is `derived-from-correlation` at best and must name both
> windows.

---

## 8. `groups[]` — per-group membership and same-pass semantics

A **group** is a set of signals the instrument was configured to observe
**simultaneously** in one pass.

| Field | Rule |
|---|---|
| `group_id` | Identifier as emitted by the tool. |
| `run_id` | The run that executed this group. |
| `signal_refs[]` | Signal ids belonging to this group. |
| `slot_index` map | `signal_id → integer \| absence`. Required for any signal the rule pack marks as requiring **slot adjacency**. |
| `slot_order_verified` | boolean. `false` whenever `config_archived = false`. |
| `positive_control_refs[]` | Signals in this group, same block, expected non-zero. May be empty — and emptiness is itself a finding. |
| `label_is_not_a_run` | Constant `true`. Documentation of the rule below. |

> **A matching group label is not a matching run.** Two captures carrying the same
> group label were separate executions, processes and time windows. Same-pass status
> is decided by `(run_id, group_id)` equality, **never** by label equality alone.

**Same-pass predicate** (the engine implements exactly this):

```
same_pass(a, b)  :=  a.run_id == b.run_id
                 AND a.group_id == b.group_id
                 AND a.run_id is not null
                 AND a.group_id is not null
```

Anything else is `cross-pass` (same run, different group) or `cross-run`
(different run). Both must be labelled on every derived value.

---

## 9. `dispatches[]` — kernel + dispatch identity

| Field | Rule |
|---|---|
| `dispatch_id` | Tool-reported dispatch identity. |
| `run_id`, `group_id` | Owning run and group. |
| `kernel_symbol` | Verbatim. |
| `kernel_id`, `correlation_id`, `queue_id`, `process_id` | Verbatim or absence. |
| `launch_config` | `grid_size`, `workgroup_size`, and the per-workgroup resource allocations the tool reports (scratch, local-memory block size, register counts). Each an `unknown`-capable scalar. |
| `window_ref` | The collection window this dispatch occupied (§11). |
| `counting_windowed` | `true` \| `false` \| `unknown` — whether per-wave counter masking / windowing was active. **`unknown` is the default**; a low count is then ambiguous between "did not happen" and "was not counted". |

> **A counter value without its dispatch configuration is not reusable.** The engine
> refuses to compare two dispatches whose `launch_config` fields differ where the
> question assumes them equal.

---

## 10. `observations[]` — the numbers

One record per (signal, dispatch-or-sample, group).

| Field | Type | Rule |
|---|---|---|
| `observation_id` | string | Unique. |
| `signal_id` | string | Key into the rule pack's `signals.json`. **Never a metric name.** |
| `signal_name_verbatim` | string | Exactly as the tool emitted it. |
| `signal_name_kind` | enum | `instrument-event-name` \| `catalog-id` \| `tool-column` \| `unknown`. A **catalog id is not an instrument event name**; the engine must never emit a catalog id into an executable configuration. |
| `source_id`, `run_id`, `group_id`, `dispatch_id` | refs | Absence allowed only where the source kind makes it meaningless. |
| `value` | scalar \| absence | Per §1. |
| `raw_unit` | enum \| `unknown-semantics` | The unit **as stated by the instrument's own definition**, never assumed. |
| `unit_status` | enum | `confirmed-by-definition` \| `stated-by-tool` \| `inferred` \| `unknown`. Only the first two may fund a unit-dependent conversion. |
| `aggregation_applied` | enum | `none` \| `sum-over-instances` \| `max-over-instances` \| `mean-over-instances` \| `tool-defined` \| `unknown`. |
| `aggregation_scope` | enum \| absence | The hardware scope the number covers (`per-instance`, `per-block`, `per-engine`, `per-device`, `per-wave`, …). Absence is common and blocks per-instance conversions. |
| `instance_count` | scalar \| absence | Number of instances folded into `aggregation_applied`. Absence blocks C3. |
| `time_base_ref` | ref | Overrides the source default when needed. |
| `window_ref` | ref | Which window the accumulation covers. |
| `saturation_status` | enum | `not-saturated` \| `saturated` \| `suspected-saturated` \| `unknown`. A saturated value **must not be divided**. |
| `pairing` | object \| absence | `{requires: [signal_id], satisfied_by: [observation_id]|null, adjacency_verified: bool}` for signals the rule pack marks as requiring a companion. |
| `programming_verified` | boolean | `false` whenever `config_archived = false`. |
| `dispersion` | object \| absence | `{n, min, max, median, p10, p90, cv}` across repeats. **Required whenever the observation is used in a reported metric** (see the distribution-reporting requirement in `metrics`). |
| `determinism_tag` | string \| `unknown-semantics` | Verbatim tag from the instrument definition. If the rule pack does not define its meaning, it is recorded, **not interpreted**. |
| `constraint_tags[]` | strings | Verbatim. Unknown markers stay unknown. |
| `disclosure_marking` | string \| absence | Propagates to every derived value under the **strictest-marking-wins** rule. |
| `validation_status` | enum | `validated` \| `not-validated` \| `unknown`. Propagates as the **weakest** status to derived values. |

### 10.1 Instruction-trace observations

Trace observations use the same record with these additional conventions:

| Field | Rule |
|---|---|
| `aggregation_scope` | `per-wave` / `per-slot` / `per-instruction-address`. Never `per-device`. |
| `trace_field_role` | `latency-inclusive-of-stall` \| `stall` \| `execution-count` \| `idle` \| `timestamp` \| `state` \| `unknown-semantics`. |
| `coverage_ref` | Must point at a `coverage` object with `complete = false` unless the rule pack states otherwise. |

> **A trace field whose role the rule pack marks `unknown-semantics` (for example an
> "idle"-like field with no established definition) may appear in a capture but may
> never enter a primary metric.** It is supplementary evidence only.

### 10.2 Power-telemetry observations

| Field | Rule |
|---|---|
| `sample_index`, `sample_timestamp` | On the telemetry sampling clock, which is **its own domain**. |
| `field_family` | `frequency` \| `limiter` \| `power` \| `thermal` \| `activity` \| `bandwidth` \| `unknown`. |
| `limiter_field_set_complete` | boolean. A limiter argmin over an **incomplete** field set is invalid; `false` refuses the limiter verdict. |
| `result_field_excluded` | boolean. The aggregate/result column must be excluded from the limiter competition. |

---

## 11. `windows[]` — collection and analysis windows

| Field | Rule |
|---|---|
| `window_id` | Unique. |
| `kind` | `kernel-window` \| `mainloop-steady` \| `per-iteration` \| `per-wave` \| `per-block-busy` \| `collection-window` \| `telemetry-window`. |
| `run_id`, `time_base_ref` | Owning run and clock domain. |
| `start`, `end` | Scalars in `time_base.tick_unit`, or absence. |
| `derivation` | `tool-reported` \| `caller-annotated` \| `derived-from-trace` \| `unknown`. |
| `iteration_count` | scalar \| absence. Absence blocks per-iteration conversion (C4). |
| `boundary_evidence` | free text \| absence. **A `mainloop-steady` window whose `derivation` is `unknown` and whose `boundary_evidence` is absent is not a usable denominator** — the engine emits `not-computable`, never a whole-kernel substitute. |
| `contains_non_loop_work` | `true` \| `false` \| `unknown`. `true` or `unknown` forbids using this window as a mainloop denominator. |

---

## 12. `unknowns[]` — the explicit absence register

Every absence marker generated during normalization is also appended here, so that
"what this capture cannot support" is answerable **without** running any metric.

```json
{
  "ref": "observations[17].value",
  "kind": "not-collected",
  "subject": "<signal id or field path>",
  "why": "<one sentence, factual>",
  "would_close_it": "<concrete artifact, signal, or experiment>",
  "blocks": ["metric:...", "question:...", "conversion:..."]
}
```

`would_close_it` is **mandatory** for kinds `not-collected` and
`not-present-in-capture`, because those are recoverable in the next capture and the
whole point of v0.1 is to turn a dead end into a capture-design action item.

---

## 13. Validation rules the engine enforces on load

A capture is **rejected** (exit `3`) if any of the following hold:

1. A scalar field carries `status: "observed"` with `value: null`, or `status` ≠
   `observed` with a non-null `value`.
2. Any `signal_id` is absent from the loaded rule pack.
3. An observation has `value: 0` and the normalizer recorded no
   `zero_interpretation` object (see §14).
4. `same_pass` is asserted anywhere by the normalizer (the engine derives it; the
   normalizer must not).
5. A `mainloop-steady` window exists with `contains_non_loop_work != false`.
6. An observation carries `aggregation_applied: sum-over-instances` with
   `instance_count` absent **and** is referenced by a conversion requiring C3.
7. `groups[].slot_order_verified = true` while `sources[].config_archived = false`.
8. Any `raw_unit` is a value the rule pack does not define.

## 14. `zero_interpretation`

Every observed zero carries:

```json
{
  "positive_control_present": true|false,
  "positive_control_refs": ["observation_id", "..."],
  "alternative_explanations": ["...", "..."],
  "usable_as_negative_result": true|false
}
```

`usable_as_negative_result` is `true` **only if** a same-block, same-group,
same-pass positive control read non-zero. Otherwise the zero is an
insufficient-evidence input, not a negative finding.

---

## 15. Companion schema

The machine-checkable shape is `capture.schema.json` in this directory. It is a
JSON-Schema-shaped description using only `type`, `properties`, `required`,
`additionalProperties`, `items`, `enum`, `const` and `oneOf`, so a stdlib validator
can be written against it without a schema library.
