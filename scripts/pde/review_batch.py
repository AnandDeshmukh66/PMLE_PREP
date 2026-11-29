"""Prints a batch of PDE questions for semantic mapping review: the question (case-study preamble removed), the
keyed answer, the other options and the Pass 1 candidate objectives.

    ../.venv/bin/python scripts/pde/review_batch.py 1 60 [--full]
    ../.venv/bin/python scripts/pde/review_batch.py --q 4,9,17 [--full]
"""

import sys

from common import AUDIT_JSON, CANDIDATES_JSONL, read_json, read_jsonl
from dedupe_pde import question_asks


def clip(s, n):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def main():
    if sys.argv[1] == "--q":
        wanted = {int(x) for x in sys.argv[2].split(",")}
    else:
        wanted = set(range(int(sys.argv[1]), int(sys.argv[2]) + 1))
    full = "--full" in sys.argv
    questions = read_json(AUDIT_JSON)["questions"]
    cores = question_asks(questions)
    cands = {r["source_qnum"]: r for r in read_jsonl(CANDIDATES_JSONL)}
    for q in questions:
        if q["qnum"] not in wanted:
            continue
        c = cands[q["qnum"]]
        ask = cores[q["qnum"]]
        print(f"Q{q['qnum']}: {clip(ask, 450 if full else 300)}")
        for o in q["options"]:
            mark = "*" if o["label"] in q["answer_labels"] else " "
            if full or mark == "*":
                print(f"  {mark}{o['label']} {clip(o["text"], 100 if full else 120)}")
        if full and q["explanation"]:
            print(f"  EXPL: {clip(q["explanation"], 200)}")
        print("  cand: " + "  ".join(f"{x['objective']}({x['score']})" for x in c["candidates"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
