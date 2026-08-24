# TokenTicker Model Review — Design Note v1

**Companion to:** `TokenTicker_Product_Spec_v4` + `Spec_Amendment_v4_2` + `Build_Plan_v2`
**Status:** Design proposal. Nothing here is committed to a phase yet.
**Author context:** written 2026-08-24, against the Phase 0 codebase (Blocks 0.1–0.5 complete).

---

## 1. The idea in one line

The table is a **tape**. A review is a **teardown**.

TokenTicker today produces a live tape: what every listed model costs to do a job,
recomputed daily, sorted, labelled. That is a market-data product. A *review* is a
different object with a different cadence — one model, taken apart, with the
question "where does the money and the reliability actually go?" answered from
evidence rather than from a leaderboard row.

The two share one evidence store and one discipline. They differ in cadence, in
depth, and in what they are allowed to claim.

| | The Tape (MVP) | The Teardown (this doc) |
| --- | --- | --- |
| Unit | One row per model | One document per pinned snapshot |
| Cadence | Daily recompute, monthly drift sweep | Episodic — on entry, on drift, quarterly |
| Question | What does this cost relative to the others? | How does this model behave, and where does it break? |
| Scope | Whole roster, same treatment | One model, deliberately uneven depth |
| Repeat count | Ticker `N` — enough to stabilise a mean | Review `N` — enough to see a distribution |
| Output | Numbers in columns | Numbers, distributions, a named verdict, an evidence appendix |

---

## 2. What a teardown is not

Three boundaries, stated first because they constrain every dimension below.

**It is not a new benchmark.** We are not producing another capability score. The
existing sourcing decision stands: capability is *borrowed* (Artificial Analysis,
LMArena, attributed and version-stamped); cost, reliability, and behaviour are
*owned*. Every review dimension below sits entirely on the owned side of that
line. This keeps the AA licence clean — a teardown never redistributes an AA
figure, it measures things AA does not measure.

**It is not a blended index.** Amendment A4 forbids a homemade blended capability
index and that survives here. A teardown produces a *profile* — a set of
independently-traceable measurements — not a single number. If a reader wants one
number, they already have `$/task`. The whole point of a teardown is that the
single number was hiding something.

**It has no LLM in the measurement path.** Every dimension below is deterministic
Python over records we already collect, or over records we could collect for a
known marginal cost. The moment a judge model enters, the "no invented numbers"
rule weakens and the review becomes an opinion with a citation. Summarisation and
its judge panel stay deferred (v4.2 A6/A7); nothing here depends on them.

---

## 3. The load-bearing decision: keep the per-call record

**This is the only part of this document that is urgent.**

Build Plan Block 1.4 says the battery runner writes `TaskCost` rows — "one per
category plus a blended roll-up." If that is what gets persisted, then the moment
a run finishes, the following are gone forever: the spread across the `N`
repeats, which attempt failed and how, how many of the billed output tokens were
actually the answer, which host served the call, whether the response was
truncated, and how long the first useful token took to arrive.

Six of the eleven dimensions below cost **nothing extra in inference** — they are
re-analysis of calls the tape already pays for. But only if the per-call record
survives. Aggregate first and you have to buy the data again.

**Proposal: `RunRecord` becomes the primary immutable artifact. `TaskCost` becomes
a derived view over it.**

Minimum `RunRecord` fields (most already exist in `ProbeResult`; the additions are
marked ★):

| Field | Source | Why it matters later |
| --- | --- | --- |
| `pinned_model_id` | `model_permaslug` | A12 identity |
| ★ `provider_name`, `quantization`, `endpoint_context_length` | endpoints feed / generation record | R9 serving variance |
| `task_instance_id`, `seed`, `task_suite_version`, `generator_version` | generator | reproduction |
| ★ `attempt_index` (0..N-1) | runner | R3 consistency, R5 retry |
| `native_tokens_{prompt,completion,reasoning,cached}` | generation record | R1, R2 |
| `visible_output_tokens` | existing accounting bound check | **R2 — already computed today** |
| `recomputed_cost`, `price_snapshot_id` | owned accounting | A10/A11 |
| ★ `finish_reason` | completion response | R4 truncation class |
| ★ `t_request`, `t_first_token`, `t_first_visible_token`, `t_last_token` | runner (requires streaming) | R10 latency shape |
| `grade.outcome`, `grade.detail` | grader | R4, R5, R6 |
| `accounting.flags` | existing | R11 |
| `observed_at` | runner | drift history |

Cost of doing this now: a wider dataclass and a JSONL writer. Cost of doing it
later: re-running the battery.

Two of these have a deadline earlier than Block 1.4:

- **Streaming.** `t_first_visible_token` cannot be recovered from a non-streaming
  call. Block 1.4 has to decide streaming vs. blocking, and the answer is
  streaming, with the accounting still taken from the final usage record.
- **Generator metadata.** See §6 — the difficulty and perturbation fields change
  the task identity hash, so they want to land *before* the Block 0.6 spreadsheet
  freezes a set of instance ids, not after.

---

## 4. The eleven dimensions

Each is stated as the question a buyer actually has, then the metric, then how it
is derived and what it costs.

### R1 · Cost distribution — "what does this cost on a bad day?"

`$/task` is a mean. Means hide the thing that kills a budget. From the `N`
attempts already run per instance, publish the distribution: p50, p90, p99, and
the **tail ratio p99/p50**. A model with a $0.004 median and a $0.31 p99 is not a
$0.004 model; it is a model with a runaway mode, and the runaway mode is what
shows up on the invoice at volume.

*Derivation:* percentile over retained `RunRecord.recomputed_cost`.
*Cost:* free. **Tier 0.**

### R2 · Answer density — "how much of what I pay for is the answer?"

The Block 0.5 accounting check already computes a local token count of the
visible text as a lower bound. Divide it by billed completion tokens and you have
a metric nobody publishes. From the committed probe evidence, on one trivial
arithmetic task all three models got the right answer:

| Model | Billed completion | Visible answer | **Answer density** | Reasoning share | Recomputed cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| `qwen3-coder-30b-a3b-instruct` | 11 | 9 | **82%** | 0% | $0.00000910 |
| `nemotron-3-super-120b-a12b:free` | 76 | 5 | **6.6%** | 47% | $0 |
| `laguna-xs-2.1` | 398 | 6 | **1.5%** | 98% | $0.00005340 |

Same answer — `127` — for **5.9× the price**, with 98% of the billed output
invisible to the caller. That is a review finding. It is not a benchmark finding,
because on any pass/fail leaderboard those three rows are identical.

*Derivation:* `visible_output_tokens / native_tokens_completion`, aggregated per
category. Paired with **reasoning share** (`reasoning / completion`) and, once R6
exists, an **overthinking index**: reasoning burn on the easiest difficulty tier
relative to the hardest. Flat burn across difficulty means the model cannot
modulate effort, and you are paying for the hardest case on every call.
*Cost:* free — the numerator is already computed. **Tier 0.**

### R3 · Determinism — "same input twice, same outcome?"

At temperature 0 with a fixed seed, `N` attempts on one instance *should* be
identical. They frequently are not, and the degree to which they are not is a
production-planning fact: it decides whether you can cache, whether you can
regression-test against a model, and whether a passing eval means anything.

Metrics: **outcome agreement** (share of attempts landing on the modal grade),
**byte agreement** (share of attempts returning identical output bytes), and
**cost dispersion** (coefficient of variation of billed tokens across attempts of
the same instance).

*Derivation:* group retained records by `(task_instance_id, pinned_model_id)`.
*Cost:* free at ticker `N`; sharper at review `N`. **Tier 0.**

> Note the interaction with Block 0.8. The calibration study separates
> between-instance from within-instance variance in order to *set* `N`. R3
> publishes the within-instance number instead of discarding it. Same
> measurement, second use.

### R4 · Failure fingerprint — "how does it fail?"

The single most useful thing a review can tell an engineer, and one a leaderboard
structurally cannot: two models with 78% success rates can be entirely different
purchases.

Extend the Block 1.1 failure taxonomy from a grading concern into a published
profile, with every class deterministically detectable:

| Class | Detection | What the buyer does about it |
| --- | --- | --- |
| `fail_format` | output is not parseable per the task contract | Fixable — tighten the parser, use structured output |
| `fail_instruction` | parseable but violates a stated constraint (prose around the JSON, extra keys) | Fixable — prompt discipline |
| `fail_truncated` | `finish_reason == "length"` | Fixable — raise the output cap; but re-price it |
| `fail_refusal` | non-attempt, no answer object produced | Not fixable — wrong model for the job |
| `fail_runaway` | terminated by cost/token ceiling without an answer | Budget hazard |
| `fail_wrong` | well-formed, terminated, and simply incorrect | **Not fixable.** The expensive one |
| `error_infra` | transport, 5xx, rate limit | Excluded from the denominator (already specified) |

A model that is 90% `fail_format` is a good model behind a bad parser. A model
that is 90% `fail_wrong` is a bad model. Today both read as "success_rate 0.78".

*Derivation:* the graders already distinguish `fail_extract` from `fail_tests`;
this widens the classification and publishes the histogram.
*Cost:* free, once the coding sandbox lands (Block 0.8 → 1.4b). **Tier 0.**

### R5 · Retry elasticity — "what does a *successful* task really cost?"

A14 gives `cost_per_successful_task = $/task ÷ success_rate`. That formula assumes
failures are independent — that a retry is a fresh draw. Often it is not: some
models fail the same instance the same way every single time.

Measure it instead of assuming it. For each failed attempt, run up to `k` further
attempts and record whether any succeeds. Two outputs:

- **Retry elasticity** = share of first-attempt failures rescued within `k`.
- **Measured cost-per-success** = total spend ÷ tasks eventually correct — the
  number that belongs on an invoice, replacing the analytic approximation.

Where elasticity is near zero, `$/task ÷ success_rate` *overstates* how cheaply
the work can be finished at all; the honest statement is "this model does not
complete this class of task, at any budget."

*Derivation:* extra attempts only on failures, so marginal spend scales with the
failure rate — typically a small fraction of a sweep.
*Cost:* low. **Tier 1.**

### R6 · Capability cliff — "where does it stop working?"

The generator deliberately holds difficulty near-constant across seeds so that
variance measurement is not contaminated by scale. Correct for the tape. Wrong for
a teardown: it means every model is measured at one difficulty and the resulting
curve is a single point.

Add a **difficulty ladder** — the same template grammar parameterised across L
tiers (chain length, constraint count, field count, distractor density), with
difficulty recorded in task metadata. Run the review suite across the ladder and
publish success rate and cost per tier.

The finding is the **cliff**: the tier at which success falls below a threshold.
Two models with identical mean success can cliff two tiers apart, and the one that
holds is worth a large premium for work that occasionally gets hard.

This also makes R2's overthinking index computable — effort is only judgeable
relative to difficulty.

*Cost:* L× the suite for reviewed models only. **Tier 1.**

### R7 · Restatement robustness — "does rephrasing change the answer?"

Take one instance and emit `k` semantically identical restatements: reordered
fields, renamed variables, different sentence order, an added irrelevant
paragraph, a unit relabel. Ground truth is unchanged by construction. Measure the
spread in success across the variant group.

A model that scores 100% on one phrasing and 40% on an equivalent one has not
learned the task; it has learned a surface. This dimension is only possible
because tasks are procedurally generated — a fixed public test set cannot ask the
question, which is precisely why nobody publishes the answer.

*Implementation:* the coding and extraction grammars already randomise field
names, values, and ordering. The addition is a `perturbation_group` id so that
variants of one semantic problem can be grouped at analysis time.
*Cost:* k× on reviewed models. **Tier 1.**

### R8 · Held-out gap — "is this score real?"

The strongest structural claim TokenTicker can make is that its tasks did not
exist before the run. That claim can be *substantiated*: pair a well-known public
problem shape with a freshly generated isomorph of the same shape and difficulty,
and report both scores.

A large positive gap on the famous version is a measurement worth publishing.

**Handle with care.** Publish the delta as a measurement; never label it as
training on test data. Provenance of a model's training set is not observable from
here, and the honest sentence is "scored X on the public form and Y on a fresh
isomorph," full stop. Also check the licence of any public set before reproducing
its items.

*Cost:* moderate, plus authoring effort per shape. **Tier 2 — V1.**

### R9 · Serving variance — "is this the same model on every host?"

The best moat in the whole design, and it is already visible in the Block 0.2
feed: `GET /models/{id}/endpoints` exposes per-host `quantization` (fp8 / fp4 /
unknown), served `context_length`, throughput and latency. The same pinned model
is served at different quantisations by different hosts at different prices.

Run the review suite across the qualifying hosts for one pinned model and publish
success rate, answer density, and cost per host. If fp4 on host B is measurably
worse than fp8 on host A at a 20% discount, that is a finding of real economic
consequence that nobody is currently watching for, and it is the natural extension
of the drift detection already planned in Block 1.4a.

*Prerequisite:* `RunRecord` must carry the host and quantisation actually served,
which is why that field is in §3.
*Cost:* H× per reviewed model. **Tier 2**, but the *recording* is Tier 0 and must
start immediately.

### R10 · Latency shape — "time to first *useful* token"

Median tok/s is the wrong statistic for a reasoning model. If 900 reasoning tokens
precede the answer, TTFT measures the start of thinking, not the start of
usefulness. Publish:

- **TTFuT** — time to first *visible* token, the moment the caller can render
  something
- p50 / p95 total wall clock per task
- sustained tok/s over long outputs vs. short ones

*Prerequisite:* streaming in the runner (§3).
*Cost:* free if streaming. **Tier 0.**

### R11 · Operational envelope — "will it be there on Tuesday?"

Block 1.4 already says to record an erroring model as unmeasured, never zero.
Aggregate rather than discard: error rate by class, rate-limit incidence, refusal
rate, accounting flags raised, and — over the monthly sweeps — a **drift history**:
did token consumption move under a stable pinned identifier?

That last one is the review's recurring section. A teardown that updates is worth
more than one that does not, and TokenTicker is already re-measuring monthly for
exactly this signal.

*Cost:* free. **Tier 0.**

---

## 5. Cost tiering — why most of this is free

| Tier | Dimensions | Marginal inference cost |
| --- | --- | --- |
| **0 · Re-analysis** | R1, R2, R3, R4, R10, R11 | **Zero.** Same calls the tape already buys; requires only that per-call records are retained |
| **1 · Bounded extra spend** | R5 (∝ failure rate), R6 (L×), R7 (k×) | A single-digit multiple of one model's suite, on reviewed models only |
| **2 · Expensive / V1** | R8, R9, long-context | H× or L× plus authoring; deliberately episodic |

The tiering is what makes this affordable. A teardown is not run on 25 models
daily — it runs on **one model, on entry, on drift, or quarterly**. The tape stays
cheap; the teardown is a deliberate spend on one subject at a time, and six of its
eleven dimensions cost nothing but disk.

---

## 6. What must land now (and what can wait)

Almost all of this is Phase 3 work and should stay there — Phase 0 has not passed
its gate, and nothing below justifies jumping it. But four decisions are cheap now
and unrecoverable later:

| # | Decision | Deadline | Why the deadline |
| --- | --- | --- | --- |
| 1 | Persist `RunRecord` per call; derive `TaskCost` from it | Block 1.4 | Aggregating first destroys every Tier 0 dimension |
| 2 | Runner streams; record `t_first_visible_token` and `finish_reason` | Block 1.4 | Not recoverable from a blocking call |
| 3 | Generator emits `difficulty` and `perturbation_group` in task metadata (held constant at MVP, present in the record) | **Before Block 0.6** | These fields enter the task identity hash; adding them later invalidates every instance id the Phase 0 spreadsheet freezes |
| 4 | Record served `provider_name` + `quantization` on every call | Block 1.4 | R9, and it strengthens A12 drift detection regardless |

Item 3 is the one with a date attached. It implies a small **Block 0.4b** —
`generator_version` to `0.2.0`, metadata fields added, difficulty pinned to a
single tier for MVP so nothing about the tape changes — slotted before the Phase 0
spreadsheet rather than after it.

Everything else in this document is a Phase 3 proposal.

---

## 7. What the review looks like as a document

Proposed page structure, one per pinned snapshot:

1. **Verdict** — two or three sentences naming a use profile. Not "8.4/10." Something
   closer to "cheap and stable on structured extraction; do not put it on anything
   that gets hard, and budget for its p99, not its median."
2. **Economics** — R1 distribution, R2 answer density, measured cost-per-success (R5)
3. **Reliability** — R3 determinism, R4 failure fingerprint histogram
4. **Where it breaks** — R6 cliff, R7 restatement spread
5. **Serving** — R9 host table, R10 latency shape
6. **Operations** — R11 envelope and drift history
7. **What changed since the last teardown** — the recurring section
8. **Evidence appendix** — every run id, seed, pinned id, host, date, price snapshot;
   enough for a stranger to re-run any single claim

Rule carried from Block 2.3: every number carries its source trace. A teardown
makes that rule harder to honour and more valuable when honoured — the appendix is
the review's authority, and it is what replaces "trust our benchmark."

**Naming suggestion:** *Teardown*. It says "beyond benchmarking" without arguing
the point, and it pairs with the ticker metaphor already in the product name.

---

## 8. Open questions

1. **Review `N` vs. ticker `N`.** Block 0.8 sets `N` to stabilise a mean. A
   distribution needs more. Does the calibration study produce both numbers, or is
   review `N` a separate later study?
2. **Ceiling effects.** If v0 tasks are too easy, R3, R4 and R6 all flatten — every
   model passes everything and the review has nothing to say. The difficulty ladder
   is the fix, but it needs its own calibration pass to place the tiers.
3. **How many verdicts?** One per model, or one per use profile? Per-profile is
   more useful and multiplies the surface area of every claim.
4. **Does a teardown gate the tape?** If R9 finds fp4 on a host materially worse,
   does the cheapest-qualifying-host filter (Block 1.3) start reading review data?
   That would be a genuine improvement and a real coupling between two systems that
   are otherwise cleanly separate.
5. **Retention cost.** `RunRecord` at review `N` across a ladder is a lot of JSONL.
   Fine at MVP scale; worth a partitioning decision before it is not.

---

*Chorus AI Systems — Daniel Wipert — Model Review Design Note v1 — August 2026*
