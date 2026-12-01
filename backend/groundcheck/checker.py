"""An intentionally small set of sufficient rules for policy entailment."""

import re
from decimal import Decimal

MAX_LENGTH = 50_000
# Keep potentially shared qualifiers attached to the entire coordination.
QUALIFIER = re.compile(
    r"\b(if|when|unless|except|only|after|before|during|while|without|with|"
    r"for|within|until|once|provided|subject to|because|either|neither|both|on|in|"
    r"at|under|who|whose|which|that|whether|or|says?|believes?|reports?)\b",
    re.I,
)
CLAUSE = re.compile(
    r"^[\w' -]+?\s+(?:is|are|has|have|can|may|must|will|requires?|"
    r"receives?|provides?|pays?|costs?|includes?)\b", re.I
)
NUMBER = r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])"
MODAL = r"(?:can|may|must)"
UNITS = r"(?:days?|weeks?|hours?|minutes?|months?|years?)"


def extract(text: str) -> list[str]:
    """Return slices of the input, retaining original spelling and punctuation."""
    claims = []
    for paragraph in re.split(r"\n[ \t]*\n", text.strip()):
        # A lead-in can restrict every bullet. Retain the block as one unit.
        if re.search(r":\s*\n\s*[-*•] ", paragraph):
            claims.append(paragraph.strip())
        else:
            claims.extend(split_paragraph(paragraph))
    return claims


def split_paragraph(text: str) -> list[str]:
    claims = []
    # Newlines commonly wrap prose. Only a marked list starts a new item.
    items = re.split(r"(?m)^\s*[-*•]\s+", text)
    for item in items:
        for sentence in re.split(r"(?<=[.!?])\s+", item.strip()):
            sentence = sentence.strip()
            if not re.search(r"\w", sentence) or sentence.endswith("?"):
                continue
            parts = re.split(r",?\s+and\s+|;\s+", sentence, flags=re.I)
            if (len(parts) > 1 and not QUALIFIER.search(sentence)
                    and all(CLAUSE.match(part) for part in parts)):
                claims.extend(parts)
            else:
                claims.append(sentence)
    return claims


def canonical(text: str) -> str:
    value = " ".join(text.lower().rstrip(".!").split())
    # Normalize decimal spelling only for explicit quantities. Version 1.10
    # and version 1.1, for example, can identify different releases.
    number = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
    quantity = (
        rf"(?P<prefix>[$€£]\s*|\b(?:usd|inr|eur|gbp) )(?P<money>{number})(?!\w|[.,]\d)"
        rf"|(?<![\w.,])(?P<value>{number})(?=\s*(?:%|{UNITS}\b))"
    )

    def normalize_quantity(match: re.Match) -> str:
        digits = (match["money"] or match["value"]).replace(",", "")
        if "." in digits:
            digits = digits.rstrip("0").rstrip(".")
        return (match["prefix"] or "") + digits

    value = re.sub(quantity, normalize_quantity, value)
    value = re.sub(r"\bcannot\b", "can not", value)
    # Rewrite a whole relation only when both arguments are simple noun phrases.
    phrase = r"([\w-]+(?: [\w-]+){0,4})"
    passive = re.fullmatch(phrase + r" (?:is|are) (?:required|needed) for " + phrase, value)
    if passive and not QUALIFIER.search(passive[1]) and not QUALIFIER.search(passive[2]):
        value = f"{passive[2]} requires {passive[1]}"
    return value


def opposite(claim: str, evidence: str) -> bool:
    # Nested clauses and quantified subjects need additional scope reasoning.
    if QUALIFIER.search(claim) or QUALIFIER.search(evidence):
        return False
    pattern = (r"(?P<subject>[\w -]+?) (?P<verb>is|are|can|may|must)"
               r"(?P<negation> not)? (?P<action>[\w -]+)")
    stated = re.fullmatch(pattern, claim)
    source = re.fullmatch(pattern, evidence)
    if not stated or not source:
        return False
    if stated["subject"] != source["subject"] or stated["action"] != source["action"]:
        return False
    if stated["negation"] == source["negation"]:
        return False
    if re.search(r"\b(no|not|all|every|some|any|either|may|can|must|say|think)\b", stated["subject"]):
        return False
    if stated["verb"] == source["verb"]:
        return stated["verb"] in {"is", "are", "can", "must"}
    negative, positive = (stated, source) if stated["negation"] else (source, stated)
    return negative["verb"] in {"must", "can"} and positive["verb"] in {"may", "can", "must"}


def numeric_conflict(claim: str, evidence: str) -> str | None:
    if re.search(r"\b(some|either|or|not|no|sometimes|possibly|may vary)\b", claim + " " + evidence):
        return None
    claim_values = re.findall(NUMBER, claim)
    source_values = re.findall(NUMBER, evidence)
    if len(claim_values) != 1 or len(source_values) != 1:
        return None
    stated, documented = claim_values[0], source_values[0]
    if Decimal(stated) == Decimal(documented):
        return None
    left, right = (re.sub(NUMBER, "#", text) for text in (claim, evidence))
    # A permission extending beyond a mandatory deadline conflicts with it.
    deadline = rf"([\w -]+?) ({MODAL}) (be [\w-]+ within # {UNITS}(?: [\w -]+)?)"
    a, b = re.fullmatch(deadline, left), re.fullmatch(deadline, right)
    if (a and b and a[1] == b[1] and a[3] == b[3] and b[2] == "must"
            and a[2] in {"can", "may"} and Decimal(stated) > Decimal(documented)):
        return f"The permitted window of {stated} exceeds the reference deadline of {documented}."
    # Exact amounts, durations, percentages, and explicitly named limits.
    amount = rf"(?:[$€£]\s*#|(?:usd|eur|gbp|inr) #|#\s*%|# {UNITS}|# (?:dollars|euros|rupees))"
    scalar = rf"[\w -]+? (?:is|are|costs?|lasts?) {amount}(?: per [\w-]+)?"
    if left == right and re.fullmatch(scalar, left) and not QUALIFIER.search(left):
        return f"The same quantity is stated as {stated} in the claim and {documented} in the reference."
    return None


def terms(text: str) -> set[str]:
    return set(re.findall(r"\w+", text)) - {
        "a", "an", "the", "is", "are", "of", "to", "be", "can", "must", "may", "and"
    }


def verify(claim: str, chunks: list[tuple[str, str]]) -> dict:
    normalized = canonical(claim)
    words = terms(normalized)
    matches = {}
    closest = None
    best = 0
    for original, form in chunks:
        overlap = len(words & terms(form))
        if overlap > best:
            closest, best = original, overlap
        if form == normalized:
            matches.setdefault("SUPPORTED", (original, "The reference states the same proposition."))
        elif opposite(normalized, form):
            matches.setdefault("CONTRADICTED", (original, "The reference gives the opposite polarity for the same proposition."))
        elif reason := numeric_conflict(normalized, form):
            matches.setdefault("CONTRADICTED", (original, reason))
    if len(matches) == 1:
        verdict, (excerpt, reason) = next(iter(matches.items()))
    else:
        verdict = "UNSUPPORTED"
        excerpt = closest
        if matches:
            reason = "The reference contains conflicting statements about this claim."
        elif closest:
            missing = sorted(words - terms(canonical(closest)))
            if missing:
                reason = "Closest excerpt shown. It does not establish these claim terms: " + ", ".join(missing) + "."
            else:
                reason = "Closest excerpt shown. Verify the relationship, conditions and scope of the shared terms."
        else:
            reason = "The reference provides no matching statement. Supply a policy excerpt addressing this claim."
    return {"claim": claim, "verdict": verdict, "evidence": excerpt, "explanation": reason}


def check(reference_text: str, answer_text: str) -> dict:
    for name, value in (("reference_text", reference_text), ("answer_text", answer_text)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty text")
        if len(value) > MAX_LENGTH:
            raise ValueError(f"{name} exceeds {MAX_LENGTH} characters")
    chunks = [(part, canonical(part)) for part in extract(reference_text)]
    claims = extract(answer_text)
    if not chunks or not claims:
        raise ValueError("Both inputs must contain at least one declarative statement")
    results = [verify(claim, chunks) for claim in claims]
    counts = {f"{label.lower()}_count": sum(row["verdict"] == label for row in results)
              for label in ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED")}
    return {"total_claims": len(results), **counts,
            "groundedness_score": round(100 * counts["supported_count"] / len(results), 2),
            "claims": results}
