#!/usr/bin/env python3
"""Render a provider-neutral, already-written creative brief. No provider imports."""

import argparse
import json
import sys
from pathlib import Path

FIELDS = ("subject", "action", "environment", "composition", "lighting", "style", "detail")
SCALARS = ("aspect", "background")
LISTS = ("exact_text", "avoid", "variants")


def render(brief, language="zh"):
    if not isinstance(brief, dict):
        raise ValueError("creative brief must be a JSON object")
    unknown = sorted(set(brief) - set(FIELDS + SCALARS + LISTS))
    if unknown:
        raise ValueError("unsupported creative field(s): " + ", ".join(unknown))
    if not isinstance(brief.get("subject"), str) or not brief["subject"].strip():
        raise ValueError("subject is required")
    for k in FIELDS + SCALARS:
        if k in brief and (not isinstance(brief[k], str) or not brief[k].strip()):
            raise ValueError(k + " must be a non-empty string")
    for k in LISTS:
        if k in brief and (not isinstance(brief[k], list) or not all(
            isinstance(v, str) and v.strip() for v in brief[k]
        )):
            raise ValueError(k + " must be a list of non-empty strings")
    content = "\n".join(brief[k].strip() for k in FIELDS if k in brief)
    requirements = {k: brief[k] for k in SCALARS + ("exact_text", "avoid") if k in brief}
    labels = {"zh": ("画幅", "背景", "画面文字（逐字）", "避免"),
              "en": ("Aspect ratio", "Background", "Exact visible text", "Avoid")}
    if language not in labels:
        raise ValueError("language must be zh or en")
    suffix = []
    for k, label in zip(SCALARS + ("exact_text", "avoid"), labels[language]):
        value = requirements.get(k)
        if value:
            text = json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value
            suffix.append(f"{label}: {text}")
    prompts = ["\n".join([content, *([v.strip()] if v else []), *suffix])
               for v in (brief.get("variants") or [""])]
    return {"stage": "prompt_only", "prompts": prompts, "constraints": requirements}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", help="JSON file or - for stdin")
    parser.add_argument("--language", choices=("zh", "en"), default="zh")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.brief == "-" else Path(args.brief).read_text(encoding="utf-8")
        print(json.dumps(render(json.loads(text), args.language), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
