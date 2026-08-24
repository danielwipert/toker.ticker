# Decisions Log

Append-only. Every decision from Phase 0 onward gets one line with a date.
Newest at the bottom.

---

- **2026-07-22** — Repo scaffolded (Block 0.1). Directory layout, `requirements.txt`,
  `.env` template, root `conftest.py` to anchor imports, and the `test_import.py`
  smoke test in place.
- **2026-07-22** — Build plan reconciled to Spec v4 + Amendment v4.2
  (`planning/TokenTicker_Build_Plan_v2.md`). Building against v4.2: deterministic
  grading and `success_rate` at MVP (A6/A14), three MVP categories (A7), procedural
  task generation (A8), `N` set by calibration study (A9), single unified view (A1).
- **2026-07-22** — Remote set to `github.com/danielwipert/toker.ticker`.
- **2026-07-22** — Block 0.2 done. OpenRouter feed inspected (342 models, 152
  open-weight). Field paths confirmed from real data:

  **Models list** — `GET /api/v1/models`, array under `data[]`:
  | Need | Field path | Note |
  |---|---|---|
  | Input price | `pricing.prompt` | USD **per token**, as a string. ×1e6 for $/M. |
  | Output price | `pricing.completion` | same units |
  | Cache-read price | `pricing.input_cache_read` | relevant to A6 cache-disable discipline |
  | Context | `context_length` (also `top_provider.context_length`) | |
  | Max output | `top_provider.max_completion_tokens` | |
  | Alias id | `id` (e.g. `deepseek/deepseek-v3.2`) | the moving handle |
  | **Pinned id (A12)** | `canonical_slug` (e.g. `…-20251201`) | date-stamped; this is the roster key |
  | Open-weight signal | `hugging_face_id` present | 152/342 have it |
  | Modality | `architecture.modality`, `architecture.input_modalities` | |
  | Reasoning-capable | `supported_parameters` contains `reasoning`/`include_reasoning`; `reasoning{mandatory,default_enabled}` | tells us which models can emit reasoning tokens (Block 0.5) |

  **Endpoints (per host)** — `GET /api/v1/models/{id}/endpoints`, `data.endpoints[]`:
  | Need | Field path | Note |
  |---|---|---|
  | Per-host in/out price | `pricing.prompt` / `pricing.completion` | |
  | **Quantization** | `quantization` | `fp8` / `fp4` / `unknown` — "unknown" is common; the reference-spec guard (Block 1.3) must decide how to treat it |
  | Context served | `context_length` | varies per host (32K–164K on DeepSeek V3.2) |
  | Host name | `provider_name` | |
  | Pinned slug per host | `name` (e.g. `StreamLake \| deepseek/deepseek-v3.2-20251201`) | |
  | Speed (bonus) | `throughput_last_30m.p50` (tok/s), `latency_last_30m.p50` (ms) | per-host speed is in the feed — a first-pass speed source before our own battery |
  | Caching | `supports_implicit_caching`, `pricing.input_cache_read` | |

  **Flags for later blocks:**
  - Prices are per-token strings — parse as Decimal, ×1e6 for $/M display.
  - A `pricing.discount` field appears on some hosts (StreamLake 0.25) — decide
    whether blended price uses pre- or post-discount. (Open, Block 1.2.)
  - Per-host speed/uptime is available now, so Block 1.5 can source speed from
    the endpoints feed rather than waiting on battery runs.
- **2026-07-22** — **Block 0.5 done — the thesis holds.** `battery/run_one.py`
  proves reasoning-token consumption is readable from OpenRouter's generation
  endpoint. Probed three models on one reasoning prompt (~$0.0002 total):

  | Model | Kind | `native_tokens_reasoning` | `total_cost` |
  |---|---|---|---|
  | `nvidia/nemotron-3-super-120b-a12b:free` | free reasoning | 455 | $0 |
  | `poolside/laguna-xs-2.1` | paid reasoning | 949 | $0.00014598 |
  | `qwen/qwen3-coder-30b-a3b-instruct` | non-reasoning | 0 | $0.00008867 |

  **Locked findings (feed into schemas + battery runner):**
  - **Use `native_tokens_*`, not `tokens_*`.** `native_*` are the provider's
    actually-billed counts; `tokens_*` are OpenRouter's normalized GPT-tokenizer
    counts and differ (e.g. native prompt 79 vs normalized 55). $/task must use
    native.
  - **Reasoning tokens are a subset of completion, not additive.** 949 reasoning
    of 1178 completion. So `cost = (prompt + completion) × price` already includes
    reasoning burn — do not double-count.
  - **A10 recompute reconciles exactly.** `(77·$0.06 + 1178·$0.12)/1e6 =
    $0.00014598` == reported `total_cost`, to the cent. The "recompute, never
    trust the provider cost field" check works against live data.
  - **`native_tokens_reasoning` is always present** — integer `0` on
    non-reasoning models, never null. No missing-field handling needed.
  - The generation record also carries `model_permaslug` (pinned, date-stamped)
    and per-provider detail — more A12 confirmation.
  - Set `usage:{include:true}` on the completion request to also get usage inline;
    the generation record needs a short backoff (available within a few seconds).
- **2026-07-22** — **Block 0.3 resolved — capability sourcing settled. Closes §8 / A4.**

  **Decision:**
  | Axis | Source | Access |
  |---|---|---|
  | Chat Elo | LMArena | Published openly |
  | Overall / Coding / Reasoning | **Artificial Analysis Intelligence Index** (adopted wholesale, version-stamped) | **Official API only** — never website scraping |
  | Context, modality, license | Model cards / OpenRouter metadata | — |

  AA use **is permitted with attribution** for selected, API-derived figures
  (benchmark, pricing, performance) displayed in products/charts. It is adopted
  wholesale as a pre-composed index — consistent with the "no homemade blended
  capability index" constraint (A4). So overall/coding/reasoning are now
  **confirmed-and-publishable**, not data-only.

  **Rules that come with the license (all mandatory):**
  1. **Official API, cached server-side.** No scraping AA's website — permission is
     tied to API use.
  2. **Attribution:** a visible footer/byline — *"Model benchmark, pricing, and
     performance data provided by Artificial Analysis"* — with **Artificial
     Analysis** linked to their homepage.
  3. **Precise metric identity on every figure:** index name + version + retrieval
     date, e.g. `Artificial Analysis Intelligence Index v4.1: 42 · retrieved
     2026-07-22`. AA changes benchmark composition between major versions; scores
     are only comparable within a major version (this is why CapabilityScore
     carries `index_version` + `observed_at`).
  4. **⚠ No redistribution.** Republishing the AA dataset, a competing live
     leaderboard, or bulk redistribution is **not** covered by attribution —
     requires a written redistribution agreement.

  **Design consequence (load-bearing):** TokenTicker's open CSV/JSON export is
  redistribution. Therefore the export carries **owned data only** — OpenRouter
  prices + our measured token/cost + our derived numbers — and **excludes AA-derived
  capability figures**, linking out to AA instead of rehosting the values. Displaying
  AA numbers on the site (attributed) is fine; putting them in the downloadable file
  is not. Enforced in Block 2.4.

  **Residual to confirm (procurement, not design):** display rights ≠ free API
  access. Confirm which AA API tier/subscription is needed to pull the index and its
  cost, before Block 1.5 wires the ingestion. Logged as an open item.

- **2026-08-13** — **Project-status reconciliation.** Status is now determined by
  committed evidence and each block's full **Done when** criterion, not by commit
  titles alone.

  - **Block 0.1 is complete.** The scaffold, package layout, requirements, secret
    template, decision log, and import smoke test are committed in
    `danielwipert/toker.ticker`.
  - **Block 0.2 is complete.** Real OpenRouter model and endpoint snapshots are on
    disk, and the required field paths and pinned identifiers are documented above.
  - **Block 0.3 is partial.** The capability-source policy is decided, but the
    LMArena access path, required AA API tier/cost, and source refresh-cadence notes
    remain open. The 2026-07-22 entry's sourcing decision stands; its claim that the
    whole block was closed is superseded by this status correction.
  - **Block 0.5 is partial.** The three-model probe conclusively established that
    provider-native reasoning tokens are readable. The findings above remain valid.
    However, `battery/run_one.py` does not yet automate independent cost
    recomputation, the visible-output token lower-bound check, or deterministic
    grading. The 2026-07-22 entry's technical conclusion stands; its claim that the
    whole block was done is superseded by this status correction.
  - **Blocks 0.4, 0.6, 0.7, and 0.8 have not started.** Block 0.4 is the next
    substantive build.

  **Phase gate:** Phase 0 remains open. Of its seven stop-and-assess questions,
  reasoning-token readability is confirmed; the other six are unresolved or
  incomplete. Do not begin Phase 1.

- **2026-08-13** — **Block 0.4 complete — the v0 generated task contract is in
  place.** The suite now emits one seeded, JSON-serializable task for each MVP
  category in canonical order: coding, extraction, and reasoning.

  **Locked implementation decisions:**
  - `task_suite_version = "v0"`; `generator_version = "0.1.0"`.
  - Every task carries a content-derived stable identifier, published seed,
    template identity, prompt, private ground truth, and explicit offline-only
    metadata.
  - Coding v0 uses a bounded inventory-transformation grammar with randomized
    field names, values, ordering, thresholds, and edge cases. It emits a trusted
    reference solution and structured unit-test cases.
  - Extraction v0 uses synthetic purchase-order documents with planted fields and
    exact JSON ground truth.
  - Reasoning v0 rotates among arithmetic-chain, scheduling, and
    constraint-satisfaction templates with generator-computed answers.
  - Extraction and reasoning grading are strict, deterministic Python. Malformed
    output is `fail_extract`; a valid but incorrect answer is `fail_tests`.
  - Block 0.4 executes only generator-owned reference code to prove its emitted
    coding tests. It does **not** execute model-produced code. The hardened sandbox
    remains a Block 0.8 deliverable.

  **Evidence:** 13 standard-library acceptance tests pass. They verify identical
  bytes for identical seeds, different identities across seeds, all three category
  contracts, coding references against emitted tests across 20 seeds, narrow
  reference-size variance, bounded offline-only prompts across 30 seeds, task
  admission, and deterministic grader outcomes.

  **Next:** finish Block 0.5 by applying the generated tasks and graders to the
  three-model probe and automating both A10 accounting checks.

- **2026-08-13** — **Block 0.5 automation implemented; live acceptance remains.**
  `battery/run_one.py` now runs a single seeded v0 reasoning instance across the
  original three-model roster and emits one structured JSON record per model.

  **Locked implementation decisions:**
  - Current published OpenRouter prices are fetched before inference and parsed as
    `Decimal`; provider-returned `cost` and `total_cost` fields never enter the
    result contract. The July table above preserves the original provider value
    only as historical probe evidence; it is not a production output contract.
  - Cost is recomputed from provider-native prompt and completion counts. Native
    reasoning remains diagnostic metadata because it is a subset of completion,
    not an additional charge.
  - Cached prompt tokens use `pricing.input_cache_read`; a cached count without a
    published cache-read price fails closed.
  - The local `o200k_base` tokenizer is used only as a visible-output lower-bound
    check. Provider-native counts remain the billable source of truth; a bound
    violation flags the record.
  - The generated response is graded immediately by the Block 0.4 deterministic
    reasoning grader. The answer, accounting status, flags, and pass/fail are
    serialized together with the task and generation identifiers.
  - Inline response usage is the fallback when the delayed generation record lacks
    native counts. The current API no longer requires the old `usage.include`
    request option, so the probe omits it.

  **Evidence:** 29 standard-library tests pass in total. Ten are specific to Block
  0.5, including an exact replay of the recorded Poolside arithmetic:
  `(77 × $0.00000006) + (1178 × $0.00000012) = $0.00014598`, with 949 reasoning
  tokens deliberately not added again.

  **Open acceptance item:** this workspace has no `OPENROUTER_API_KEY`, so no new
  paid or free model calls were attempted. Run
  `python -m battery.run_one --three-models --out probe.json` in an
  OpenRouter-enabled environment, review all accounting flags and grades, then
  append the three measured rows here. Until that evidence exists, Block 0.5
  remains partial and Phase 0 remains open.

- **2026-08-13** — **Block 0.5 complete — live acceptance passed.** GitHub
  Actions run `31741441840` executed generated reasoning task
  `reasoning-fca7c12de9722713` (seed 5001, expected answer 127) against the
  original three-model roster.

  | Requested model | Prompt | Completion | Reasoning | Recomputed cost | Accounting | Grade |
  | --- | ---: | ---: | ---: | ---: | --- | --- |
  | `nvidia/nemotron-3-super-120b-a12b:free` | 96 | 76 | 36 | $0 | pass, no flags | pass |
  | `poolside/laguna-xs-2.1` | 94 | 398 | 389 | $0.00005340 | pass, no flags | pass |
  | `qwen/qwen3-coder-30b-a3b-instruct` | 86 | 11 | 0 | $0.00000910 | pass, no flags | pass |

  The two reasoning-capable models returned nonzero native reasoning counts; the
  non-reasoning model returned zero. All visible-output lower bounds passed. All
  three models returned the exact computed answer, despite harmless JSON
  whitespace differences. The structured evidence is preserved at
  `data/probes/block_0_5_2026-08-13.json` rather than relying on the expiring
  workflow artifact.

  **Conclusion:** the full Block 0.5 **Done when** criterion is met. Provider-native
  reasoning consumption is measurable, independently priced, bound-checked, and
  deterministically gradable across the three-model probe. Phase 0 remains open
  for Blocks 0.3, 0.6, 0.7, and 0.8.

- **2026-08-24** — **Model review design note committed (proposal, not yet a
  decision).** `planning/TokenTicker_Model_Review_Design_v1.md` sets out what a
  deep per-model review would be: a *teardown* — episodic, one pinned snapshot at
  a time — sitting beside the daily tape, sharing one evidence store.

  Eleven proposed dimensions, all deterministic and all on the owned side of the
  A4 capability line (cost distribution, answer density, determinism, failure
  fingerprint, retry elasticity, capability cliff, restatement robustness,
  held-out gap, serving variance, latency shape, operational envelope). Six of
  them cost **zero** extra inference — they are re-analysis of calls the battery
  already pays for.

  **The catch, and the reason this is logged now rather than at Phase 3:** those
  six are only recoverable if the per-call record survives. Build Plan Block 1.4
  currently persists aggregated `TaskCost` rows. Four cheap-now,
  unrecoverable-later items follow:

  1. Persist a per-call `RunRecord`; derive `TaskCost` from it (Block 1.4).
  2. Stream in the runner; record `finish_reason` and time to first *visible*
     token (Block 1.4).
  3. Emit `difficulty` and `perturbation_group` in generator task metadata, held
     constant at MVP — **before Block 0.6**, because these fields enter the task
     identity hash and adding them later invalidates every instance id the Phase 0
     spreadsheet freezes. Implies a small Block 0.4b and `generator_version`
     `0.2.0`.
  4. Record the served `provider_name` and `quantization` on every call (Block
     1.4) — also strengthens A12 drift detection on its own merits.

  Supporting evidence already in hand: the committed Block 0.5 probe shows three
  models returning the identical correct answer (`127`) at answer densities of
  82%, 6.6%, and 1.5% of billed output, for a 5.9× cost spread. On a pass/fail
  leaderboard those three rows are indistinguishable. That gap is the argument for
  the review layer.

  **No phase gate is moved by this entry.** Phase 0 remains open; the review layer
  remains Phase 3 work. Only item 3 carries a near-term deadline. Items 1–4 await
  sign-off before any block text changes.
