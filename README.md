# GroundCheck

GroundCheck checks an AI answer against a supplied English policy. Each result pairs the original claim with a verdict, an explanation, and a verbatim reference excerpt when one is available.

## Run it

From the repository root, run all three supplied cases with **Python 3.11+ and Make**. The demo uses only the standard library and works offline on a fresh checkout.

```sh
make demo
```

To install the development dependencies and run the full suite on macOS or Linux:

```sh
make dev
make test
```

Setup creates a local virtual environment and installs the package and Pytest. Installation needs a package index or a populated package cache. Tests run offline, including subprocess tests of the actual CLI. On Windows use `py -3 -m venv .venv`, then `.venv\Scripts\python -m pip install -e ".[dev]"` and `.venv\Scripts\python -m pytest -q`.

Check custom text, UTF-8 files, or a single example after setup:

```sh
.venv/bin/groundcheck --reference 'The fee is $12.50.' --answer 'The fee is $15.'
.venv/bin/groundcheck --reference-file policy.txt --answer-file answer.txt
.venv/bin/groundcheck --example examples/03-mixed.json
```

The CLI prints JSON to stdout. A successful evaluation exits with status 0, including when a claim is contradicted. Invalid input or an unreadable file produces a diagnostic on stderr and exits with status 2. For direct Python use:

```python
from groundcheck.checker import check

result = check("The fee is $12.50.", "The fee is $15.")
print(result["claims"][0]["verdict"])  # CONTRADICTED
```

## How a verdict is reached

1. The checker validates each input (1–50,000 characters, including at least one nonblank statement). It extracts sentences, marked list items, and recognizable independent clauses joined by “and” or a semicolon. It keeps potentially shared qualifiers with the coordinated text. Ambiguous compounds can therefore count as one claim. The output uses slices of the original text.
2. It creates comparison copies with normalized whitespace, letter case, and common numeric formats for quantities. A narrow paraphrase rule aligns “A is required for B” with “B requires A.” Argument order elsewhere remains significant.
3. It scans every reference excerpt for each claim. **SUPPORTED** requires a whole normalized statement match. **CONTRADICTED** requires an explicit polarity reversal or an incompatible numeric value under a recognized rule. For a fee, the actor, relationship, and currency must align. For a deadline, a permission extending beyond a mandatory window must describe the same action, unit, and time anchor.
4. **UNSUPPORTED** means the checker could not establish the claim. It also covers cases where different excerpts yield conflicting verdicts. Shared terms select a nearby excerpt for inspection. When there is no overlap, evidence is `null`. For an unsupported claim, any excerpt shown is context only.
5. The groundedness score is `round(100 * supported_count / total_claims, 2)`. Each extracted claim contributes equally. A contradictory claim and an unverifiable claim both contribute zero.

The checker lives in `backend/groundcheck/checker.py`. The CLI handles argument parsing, files, and serialization in `backend/groundcheck/cli.py`. Both run locally without infrastructure. A full scan keeps evidence selection inspectable for small policies and costs roughly one comparison per claim–excerpt pair.

## Supplied examples

Each JSON fixture contains the reference, answer, expected claims, and expected summary. The CLI reads only the input fields. Tests compare its output against the supplied expectations, including the order, original claim text, decisive evidence, counts, and score.

| Fixture in `examples/` | Verdicts in answer order | Score |
| --- | --- | ---: |
| `01-supported.json` | Supported, supported | 100% |
| `02-unsupported.json` | Unsupported, unsupported | 0% |
| `03-mixed.json` | Supported, contradicted, unsupported | 33.33% |

Independent tests in `backend/tests/` exercise negation, role reversal, unrelated quantities, units and decimal currency, dropped qualifiers, compound claims, conflicting evidence, empty input, and file-based CLI use.

## Limits and next steps

- Best suited to short, declarative English policies. Sentence boundaries around abbreviations, headings, quotations, and implied subjects can be ambiguous. List blocks with a colon lead-in are retained together. A qualifier in another paragraph can still lose its scope.
- The rules recognize a small set of paraphrases. Synonyms, implicit facts, cross-sentence references, and conversions such as “one week” to “seven days” commonly yield unsupported verdicts. The checker does not assess whether the answer omitted a policy fact.
- Numeric checks cover explicit amounts, percentages, durations, and a narrow deadline construction. Ranges, approximate quantities, multi-number statements, and unit conversions need additional reasoning. Monetary formatting assumes an English decimal point and comma grouping.
- Verdicts describe textual grounding, assuming the reference itself is accurate. An unsupported result calls for human review. The score measures the fraction verified by these rules.
- A useful next evaluation would measure false support and missed support on independently labeled paraphrases and policy exceptions. Semantic retrieval could then select candidates in longer documents, with entailment tested separately before changing verdicts.
