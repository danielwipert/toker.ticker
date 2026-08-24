# TokenTicker

The authoritative cost-and-performance tracker for AI models — what each model
actually costs to do the job, measured (not borrowed).

*Chorus AI Systems · Daniel Wipert*

## Two rules that constrain everything

1. **Price comes from OpenRouter and nowhere else.** No other source touches a price field.
2. **No invented numbers.** A missing measurement shows as "awaiting measurement,"
   never a default or estimate.

## Layout

| Dir | Purpose |
| --- | --- |
| `schemas/` | Pydantic entities — the contract between modules |
| `ingestion/` | Price / capability / speed ingestion |
| `battery/` | The owned cost battery (tokens + cost via OpenRouter) |
| `generator/` | Procedural, seeded task generation |
| `grading/` | Deterministic graders + sandbox |
| `derive/` | Deterministic value, labels, snapshots (no LLM) |
| `site/` | Static site generation |
| `data/` | Immutable dated JSON snapshots |
| `docs/` | `DECISIONS.md` and methodology notes |
| `planning/` | Product spec, amendment, build plan |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then add your OPENROUTER_API_KEY
pytest
```

## Current status

**Phase 0 — validation in progress.**

- Complete: Blocks 0.1 (scaffolding), 0.2 (OpenRouter feed inspection), 0.4
  (seeded task generation and initial deterministic graders), and 0.5
  (live three-model accounting and grading probe)
- Partial: Block 0.3 (capability policy chosen; access and procurement details remain)
- Next: close Block 0.3's access and procurement items, then begin the Block 0.6
  Phase 0 spreadsheet

Phase 1 must not begin until the Phase 0 stop-and-assess gate passes. See
`planning/TokenTicker_Build_Plan_v2.md` for the evidence-backed block status.

**In design (not scheduled):** the model review layer — a per-model *teardown*
beside the daily tape. See `planning/TokenTicker_Model_Review_Design_v1.md`. Most
of it is Phase 3, but four data-retention decisions in it are cheap now and
unrecoverable later; one has a deadline before Block 0.6.
