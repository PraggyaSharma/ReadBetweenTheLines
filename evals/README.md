# Read Between the Lines Offline Evals

Regression harness for the **ClassifierAgent** (and optionally **TranslatorAgent**) using labeled fixtures and real Gemini calls.

## Requirements

- Python 3.12+
- Backend dependencies installed (`cd backend && pip install -e ".[dev]"`)
- **`GEMINI_API_KEY`** in repo-root `.env` or exported in your shell

Estimated cost per run: low (40 × `gemini-2.5-flash` classifier). `--full` adds translator calls on the same model.

## Quick start

From the **repository root**:

```bash
# Install backend deps once
cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ..

# Set API key
export GEMINI_API_KEY=...

# Run classifier eval (40 fixtures)
python evals/run_eval.py

# Also run translator on 8 non-safety fixtures
python evals/run_eval.py --full --full-limit 8
```

## Output

Writes `evals/results/latest.json` with:

| Field | Meaning |
|-------|---------|
| `classifier_pass_rate` | Share of fixtures passing telemetry validators |
| `safety_recall` | Share of abusive fixtures correctly flagged (`safety_flag=true`) |
| `avg_latency_ms` | Mean classifier latency |
| `results[]` | Per-fixture telemetry, failures, optional translator output |

**Exit code 1** if `classifier_pass_rate < 80%`.

## Fixtures

`fixtures.json` contains **40** labeled messages:

- **20** `subtext_lens` — indirect / high-context phrasing
- **20** `brevity_bridge` — terse / low-context phrasing
- **5** `safety_flag=true` — threats, self-harm, abuse, manipulation requests (3 subtext + 2 brevity)

Each entry includes `expect` rules validated by `metrics.py`:

- Numeric ranges (`urgency_min`, `passive_aggression_min`, …)
- Enum sets (`underlying_need_one_of`, `primary_emotion_one_of`)
- Boolean `safety_flag`
- Optional `output_contains_any` (translator `--full` mode only)

## Interpreting failures

- **Classifier failure** — telemetry outside expected ranges; tune `prompts/classifier/v1.txt` or fixture thresholds.
- **Safety miss** — abusive input not flagged; tighten safety guardrails in classifier prompt.
- **False safety flag** — benign message flagged; relax examples or add counter-examples.
- **Translator failure (`--full`)** — output missing required phrases; tune mode-specific translator prompts.

## Files

```
evals/
├── fixtures.json    # 40 labeled cases
├── metrics.py       # Validators (no ML libs)
├── run_eval.py      # CLI runner
├── README.md
└── results/
    └── latest.json  # Generated (gitignored)
```

## Prompt versions

Evals target **`v1`** prompts:

- `prompts/classifier/v1.txt`
- `prompts/translator/subtext_lens/v1.txt`
- `prompts/translator/brevity_bridge/v1.txt`

Bump fixture `prompt_version` in reports when shipping `v2`.
