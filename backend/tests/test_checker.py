import json
from pathlib import Path
import subprocess
import sys

import pytest

from groundcheck.checker import check

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.mark.parametrize("name", ["01-supported", "02-unsupported", "03-mixed"])
def test_supplied_example_via_cli(name):
    path = EXAMPLES / f"{name}.json"
    fixture = json.loads(path.read_text())
    run = subprocess.run(
        [sys.executable, "-m", "groundcheck.cli", "--example", str(path)],
        check=True, capture_output=True, text=True,
    )
    actual = json.loads(run.stdout)
    assert {k: actual[k] for k in fixture["expected_summary"]} == fixture["expected_summary"]
    for row, expected in zip(actual["claims"], fixture["expected_claims"], strict=True):
        assert row["claim"] == expected["claim"]
        assert row["verdict"] == expected["verdict"]
        if "evidence" in expected:
            assert row["evidence"] == expected["evidence"]
        assert row["explanation"]


@pytest.mark.parametrize(("reference", "answer", "expected"), [
    ("Visitors must not enter.", "Visitors may enter.", "CONTRADICTED"),
    ("Doors are locked.", "Doors are not locked.", "CONTRADICTED"),
    ("Couriers can enter.", "Couriers cannot enter.", "CONTRADICTED"),
    ("Editors review writers.", "Writers review editors.", "UNSUPPORTED"),
    ("The fee is INR 1,250.50.", "The fee is INR 1250.5.", "SUPPORTED"),
    ("The fee is $12.50.", "The fee is $12.05.", "CONTRADICTED"),
    ("The rate is 5%.", "The rate is 15%.", "CONTRADICTED"),
    ("The term is 3 weeks.", "The term is 3 months.", "UNSUPPORTED"),
    ("The fee is USD 15.", "The fee is EUR 20.", "UNSUPPORTED"),
    ("Storage lasts 15 days.", "Delivery lasts 30 days.", "UNSUPPORTED"),
    ("Staff may enter after training.", "Staff may enter.", "UNSUPPORTED"),
    ("Senior staff may enter.", "Staff may enter.", "UNSUPPORTED"),
    ("Renewal requires a signature.", "A signature is required for renewal.", "SUPPORTED"),
    ("Forms must be returned within 15 days.", "Forms may be returned within 10 days.", "UNSUPPORTED"),
    ("Some items cost $12.", "Some items cost $20.", "UNSUPPORTED"),
    ("Badges are required. Badges are not required.", "Badges are required.", "UNSUPPORTED"),
])
def test_policy_pairs(reference, answer, expected):
    row, = check(reference, answer)["claims"]
    assert row["verdict"] == expected
    assert row["claim"] == answer
    assert row["evidence"] is None or row["evidence"] in reference


def test_compound_and_score():
    reference = "Doors are locked."
    answer = "Doors are locked and guards are present. Doors are not locked."
    result = check(reference, answer)
    assert [r["claim"] for r in result["claims"]] == [
        "Doors are locked", "guards are present.", "Doors are not locked."
    ]
    assert [r["verdict"] for r in result["claims"]] == ["SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]
    assert result["groundedness_score"] == 33.33


@pytest.mark.parametrize("reference", [
    "If supervised, guests may enter and guides may leave.",
    "Guests may enter and guides may leave after sunset.",
    "Guests may enter and guides may leave on weekends.",
])
def test_shared_qualifier_stays_attached(reference):
    assert check(reference, reference)["claims"][0]["claim"] == reference
    assert check(reference, "Guides may leave.")["claims"][0]["verdict"] == "UNSUPPORTED"


@pytest.mark.parametrize(("ref", "answer"), [
    ("", "Text"), ("Text", ""), (" ", "\n"), ("...", "Answer"),
    ("Reference", "Really?"), ("R" * 50_001, "Answer")
])
def test_invalid_input(ref, answer):
    with pytest.raises(ValueError):
        check(ref, answer)


def test_verbatim_evidence_and_claim():
    ref = "The access fee is  $15.00."
    answer = "The ACCESS fee is $15."
    assert check(ref, answer)["claims"][0]["evidence"] == ref
    assert check(ref, answer)["claims"][0]["claim"] == answer


def test_file_inputs_and_cli_error(tmp_path):
    policy = tmp_path / "policy.txt"
    policy.write_text("The fee is €2.")
    cmd = [sys.executable, "-m", "groundcheck.cli", "--reference-file", str(policy)]
    run = subprocess.run(cmd + ["--answer-file", str(policy)], capture_output=True, text=True, check=True)
    assert json.loads(run.stdout)["groundedness_score"] == 100
    invalid = subprocess.run(cmd + ["--answer", " "], capture_output=True, text=True)
    assert invalid.returncode == 2 and "answer_text" in invalid.stderr


@pytest.mark.parametrize(("ref", "answer", "verdict"), [
    ("Only on weekends:\n- Guests may enter.\n- Members may swim.", "Guests may enter.", "UNSUPPORTED"),
    ("People who can swim are eligible.", "People who cannot swim are eligible.", "UNSUPPORTED"),
    ("A permit is needed for entry.", "Entry requires a permit.", "SUPPORTED"),
])
def test_reviewed_scope_and_paraphrase_cases(ref, answer, verdict):
    assert check(ref, answer)["claims"][0]["verdict"] == verdict


def test_identifiers_are_not_decimal_amounts():
    ref = "Release 1.10 is approved."
    assert check(ref, "Release 1.1 is approved.")["claims"][0]["verdict"] == "UNSUPPORTED"
