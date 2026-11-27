"""Checks a draft tip translation against the checked English tips: same count/order, every figure, £ amount, date,
year, section number, Act name and URL preserved. Usage: python check_translation.py fr_draft.json"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
NUM = re.compile(r"£\s?[\d,.]+(?:\s?(?:million|k))?|\d+(?:[.,]\d+)?")
NAMES = re.compile(r"\b(?:[A-Z][A-Za-z'’]+\s)+(?:Act|Regulations|Order)\s\d{4}\b|\b[a-z0-9.-]+\.(?:gov\.uk|org\.uk)\b|"
                   r"\[\d{4}\] UKSC \d+|\bs\.\s?\d+[A-Z]?\b|Section \d+[A-Z]?\b")


def _nums(t):
    return sorted(re.sub(r"[\s,]", "", n).replace(".", "") for n in NUM.findall(t))


def check(path):
    src = json.load(open(HERE / "source_en.json"))
    draft = json.load(open(path))
    items, problems = draft["items"], []
    if len(items) != len(src):
        problems.append(f"count {len(items)} != {len(src)}")
    for i, (s, t) in enumerate(zip(src, items)):
        en = s["en"]
        if _nums(en) != _nums(t):
            problems.append(f"#{i} figures differ: {_nums(en)} vs {_nums(t)}")
        for name in NAMES.findall(en):
            if name.replace("Section", "").strip() not in t:
                problems.append(f"#{i} missing reference: {name}")
    return problems


if __name__ == "__main__":
    probs = check(sys.argv[1])
    print("\n".join(probs) or "OK — all figures and references preserved")
    sys.exit(1 if probs else 0)
