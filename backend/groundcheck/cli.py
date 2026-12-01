"""Command-line entry point for text, UTF-8 files, or a JSON example."""

import argparse
import json
from pathlib import Path

from .checker import check


def main() -> None:
    parser = argparse.ArgumentParser(description="Check an answer against a reference policy.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", type=Path, help="JSON fixture with reference_text and answer_text")
    source.add_argument("--reference", help="Reference policy as text")
    source.add_argument("--reference-file", type=Path)
    answer = parser.add_mutually_exclusive_group()
    answer.add_argument("--answer", help="AI answer as text")
    answer.add_argument("--answer-file", type=Path)
    args = parser.parse_args()
    try:
        if args.example:
            if args.answer is not None or args.answer_file:
                parser.error("--example supplies both inputs")
            case = json.loads(args.example.read_text(encoding="utf-8"))
            result = check(case["reference_text"], case["answer_text"])
        else:
            if args.answer is None and args.answer_file is None:
                parser.error("supply --answer or --answer-file")
            reference = args.reference_file.read_text(encoding="utf-8") if args.reference_file else args.reference
            response = args.answer_file.read_text(encoding="utf-8") if args.answer_file else args.answer
            result = check(reference, response)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
