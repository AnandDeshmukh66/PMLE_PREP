"""Intra-PDF duplicate candidates for the PDE bank (local, deterministic).

    ../.venv/bin/python scripts/pde/dedupe_pde.py

Reads data/pde/normalized/pde_answer_audit.json and writes data/pde/normalized/pde_duplicate_candidates.json.

Every candidate is recorded with decision "pending", never "auto_confirmed": lib/canonicalize.ts merges only
confirmed or approved pairs, so all 469 numbered questions stay separate learner-facing questions while reviewers
can inspect the pairs in Exam Coverage & Quality. Case-study questions (Flowlogistic, MJTelco) share a ~4,000
character preamble; lines shared within a case study are removed before comparison so the preamble never pairs
distinct questions.
"""

import re
import sys
from collections import Counter, defaultdict

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from common import AUDIT_JSON, DUPLICATES_JSON, norm_text, read_json, write_json

CASE_RE = re.compile(r"^(\w+) Case Study\b")
STEM_MIN = 88
OPTION_MIN = 80
COSINE_MIN = 0.85


def case_study(stem):
    m = CASE_RE.match(stem)
    return m.group(1) if m else None


def question_cores(questions):
    """Stem text used for comparison: the full stem, or for case studies the lines not shared with the group."""
    groups = defaultdict(list)
    for q in questions:
        cs = case_study(q["stem"])
        if cs:
            groups[cs].append(q)
    shared = {}
    for cs, qs in groups.items():
        counts = Counter(line.strip() for q in qs for line in set(q["stem"].split("\n")) if line.strip())
        shared[cs] = {line for line, n in counts.items() if n >= 2}
    cores = {}
    for q in questions:
        cs = case_study(q["stem"])
        if cs:
            cores[q["qnum"]] = "\n".join(line for line in q["stem"].split("\n") if line.strip() and line.strip() not in shared[cs])
        else:
            cores[q["qnum"]] = q["stem"]
    return cores, {cs: sorted(q["qnum"] for q in qs) for cs, qs in groups.items()}


def question_asks(questions):
    """The question itself: for case studies, the text after the preamble's closing 'CFO Statement -' paragraph."""
    asks = {}
    for q in questions:
        lines = q["stem"].split("\n")
        idx = [i for i, line in enumerate(lines) if line.strip().startswith("CFO Statement")] if case_study(q["stem"]) else []
        asks[q["qnum"]] = "\n".join(lines[idx[-1] + 2:]).strip() if idx and len(lines) > idx[-1] + 2 else q["stem"]
    return asks


def option_similarity(a, b):
    if not a or not b:
        return 0.0
    def best(xs, ys):
        return sum(max(fuzz.token_sort_ratio(norm_text(x["text"]), norm_text(y["text"])) for y in ys) for x in xs) / len(xs)
    return min(best(a, b), best(b, a))


def numbers(s):
    return set(re.findall(r"\d+(?:\.\d+)?", norm_text(s)))


SAME_OPTION = 85


def map_key(src, dst):
    """src's keyed options expressed as dst's letters (matched by option text), or None if any cannot be matched."""
    out = []
    for o in src["options"]:
        if o["label"] not in src["answer_labels"]:
            continue
        compact = re.sub(r"\s+", "", norm_text(o["text"]))
        exact = [d["label"] for d in dst["options"] if re.sub(r"\s+", "", norm_text(d["text"])) == compact]
        if len(exact) == 1:
            out.append(exact[0])
            continue
        scored = sorted(((fuzz.ratio(norm_text(o["text"]), norm_text(d["text"])), d["label"]) for d in dst["options"]), reverse=True)
        if not scored or scored[0][0] < SAME_OPTION or (len(scored) > 1 and scored[0][0] - scored[1][0] < 3):
            return None
        out.append(scored[0][1])
    return sorted(set(out))


def find_pairs(questions):
    cores, case_groups = question_cores(questions)
    texts = [norm_text(cores[q["qnum"]] + " " + " ".join(o["text"] for o in q["options"])) for q in questions]
    tfidf = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True).fit_transform(texts)
    cos = cosine_similarity(tfidf)

    pairs = []
    for i, a in enumerate(questions):
        for j in range(i + 1, len(questions)):
            b = questions[j]
            c = float(cos[i, j])
            if c < 0.6:
                continue
            sa, sb = norm_text(cores[a["qnum"]]), norm_text(cores[b["qnum"]])
            stem_ratio = fuzz.token_sort_ratio(sa, sb)
            opt = option_similarity(a["options"], b["options"])
            if not ((stem_ratio >= STEM_MIN and opt >= OPTION_MIN) or (c >= COSINE_MIN and opt >= OPTION_MIN)):
                continue
            exact = sa == sb and opt >= 99.5
            mismatch = sorted(numbers(cores[a["qnum"]]) ^ numbers(cores[b["qnum"]]))
            a_in_b = map_key(a, b)
            agree = a_in_b is not None and a_in_b == sorted(b["answer_labels"])
            reason = "Identical normalized stem and option set" if exact else f"Similar stem ({stem_ratio:.0f}) and options ({opt:.0f}), cosine {c:.2f}"
            if mismatch:
                reason += f"; numbers differ: {', '.join(mismatch[:6])}"
            if not agree:
                reason += "; keyed answers differ"
            pairs.append(
                {
                    "a": f"pdf:{a['qnum']}",
                    "b": f"pdf:{b['qnum']}",
                    "stage": "exact" if exact else "fuzzy",
                    "score": round((stem_ratio + opt) / 2, 1),
                    "stem_ratio": round(stem_ratio, 1),
                    "option_sim": round(opt, 1),
                    "cosine": round(c, 3),
                    "number_mismatch": mismatch,
                    "answers_agree": agree,
                    "a_key_as_b": a_in_b,
                    "b_key_as_a": map_key(b, a),
                    "decision": "pending",
                    "reason": reason + ". Kept as separate questions pending review.",
                    "case_study": case_study(a["stem"]) if case_study(a["stem"]) == case_study(b["stem"]) else None,
                }
            )
    pairs.sort(key=lambda p: (int(p["a"].split(":")[1]), int(p["b"].split(":")[1])))
    in_pairs = sorted({int(k.split(":")[1]) for p in pairs for k in (p["a"], p["b"])})
    return {
        "generated_by": "scripts/pde/dedupe_pde.py",
        "policy": "All candidate pairs are pending; no question is merged or hidden.",
        "thresholds": {"stem_ratio": STEM_MIN, "option_similarity": OPTION_MIN, "cosine": COSINE_MIN},
        "case_study_groups": case_groups,
        "pairs": pairs,
        "stats": {
            "pairs": len(pairs),
            "exact": sum(1 for p in pairs if p["stage"] == "exact"),
            "fuzzy": sum(1 for p in pairs if p["stage"] == "fuzzy"),
            "answers_differ": sum(1 for p in pairs if not p["answers_agree"]),
            "questions_in_pairs": len(in_pairs),
            "case_study_pairs": sum(1 for p in pairs if p["case_study"]),
        },
    }


def main():
    out = find_pairs(read_json(AUDIT_JSON)["questions"])
    write_json(DUPLICATES_JSON, out)
    print(f"duplicates: {out['stats']}")
    for p in out["pairs"]:
        print(f"  {p['a']} ~ {p['b']} [{p['stage']}] stem {p['stem_ratio']} opt {p['option_sim']} cos {p['cosine']} agree={p['answers_agree']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
