# GroundCheck

GroundCheck evaluates an AI-generated answer against a short English policy. It returns the original claims, a verdict for each, a reference excerpt when available, and a groundedness score. The offline CLI and optional web dashboard use the same deterministic Python checker.

## Quick start

From the repository root, run the three assessment examples with Python 3.11+ and Make. This command works offline and requires no installation.

```sh
make demo
```

If your system `python3` is older than 3.11, select a supported interpreter for Make, for example with `export PYTHON=python3.12`. Use that interpreter for direct CLI calls as well.

| Example | Verdicts in answer order | Score |
| --- | --- | ---: |
| Remote work | Supported, supported | 100% |
| Technical support | Unsupported, unsupported | 0% |
| Cancellation and refunds | Supported, contradicted, unsupported | 33.33% |

Each file in `examples/` contains the reference, answer, and expected results. The CLI evaluates only the two input fields.

## Check your own answer

```sh
PYTHONPATH=backend python3 -m groundcheck.cli \
  --reference 'Doors are locked.' --answer 'Doors are not locked.'
```

The result includes this claim and an overall score of 0:

```json
{
  "claim": "Doors are not locked.",
  "verdict": "CONTRADICTED",
  "evidence": "Doors are locked.",
  "explanation": "The reference gives the opposite polarity for the same proposition."
}
```

For UTF-8 files, use `--reference-file policy.txt --answer-file answer.txt`. To run a single example, use `--example examples/03-mixed.json`. The CLI writes JSON to stdout. Invalid input exits with status 2 and a diagnostic on stderr.

## Optional web application

On macOS or Linux, install Python 3.11+, Make, Node.js 22.13+ and npm. Dependency installation requires internet access or populated package caches. From the repository root:

```sh
make install
make start
```

Open the [dashboard](http://localhost:3000). Select an example or paste both texts, then choose **Analyze Answer**. Filter the claims or export the complete evaluation as JSON. Ctrl-C stops both servers. To run them in separate terminals, use `make backend` and `make frontend`.

The dashboard defaults to port 3000 and the API to 8000. Use `make start API_PORT=8011` for a different API port. Set `NEXT_PUBLIC_API_BASE_URL` to override the browser’s API address. Set `GROUNDCHECK_CORS_ORIGINS` if the dashboard origin changes. The API accepts up to 50,000 characters per input. Lower this with `GROUNDCHECK_MAX_CHARS`. For all settings, see `.env.example` and export any overrides in your shell before starting the application.

## Tests

```sh
make dev      # Core package and Pytest only
make test     # Offline core and CLI tests, including all three example fixtures
```

After `make install`, the full-stack checks are:

```sh
make test-api
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

## Architecture and verdicts

The CLI and FastAPI call `groundcheck.checker.check(reference_text, answer_text)`. FastAPI validates requests and adds a UUID and UTC timestamp to each result. The Next.js dashboard fetches examples and displays the API response. Endpoints are `GET /health`, `GET /api/v1/examples`, and `POST /api/v1/check`. The POST accepts the same two text fields as the Python function. Interactive schemas and examples are available in [Swagger UI](http://127.0.0.1:8000/docs).

The checker splits statements and recognizable independent clauses, retaining potentially shared conditions. It preserves original text for display and compares normalized copies. Each claim is compared with every reference excerpt.

| Verdict | Rule |
| --- | --- |
| **SUPPORTED** | A complete statement matches after normalization or a recognized paraphrase, such as “A is required for B” and “B requires A.” |
| **CONTRADICTED** | A rule finds opposite polarity or incompatible quantities for the same fact. For example, permitting a 30-day refund window conflicts with a mandatory 14-day deadline for the same request. |
| **UNSUPPORTED** | The rules find insufficient or conflicting evidence. Keyword overlap can select a nearby excerpt for inspection. An excerpt shown here does not establish the claim. |

**Groundedness score** = 100 × supported claims ÷ total evaluated claims, rounded to two decimal places. Blank inputs and inputs with no extracted statements produce a validation error.

## Scope and limitations

The assessment calls for a small, reproducible checker whose decisions a reviewer can explain. We intentionally excluded persistence and external AI models. Evaluation runs locally and the dashboard keeps results only in page memory.

Unfamiliar paraphrases can go unrecognized. Complex conditions and ambiguous conjunctions can affect claim boundaries and scope. Unit conversions such as one week to seven days, and evidence distributed across multiple sentences, commonly produce unsupported verdicts. Scores reflect what these rules could verify against the supplied policy.

A useful next improvement would be a held-out set of human-labeled policy exceptions and paraphrases to measure false support and missed support separately.
