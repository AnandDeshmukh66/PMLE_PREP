"""Pass 1 of the PDE mapping: local candidate generation (no external services).

Scores every question (stem, keyed answer, other options, explanation) against the 19 objectives of the official
guide with weighted concept keywords plus TF-IDF similarity to each objective's rubric, and writes the top three
candidates per question to data/pde/mapped/pde_mapping_candidates.jsonl with mapping_provenance
"algorithmically_suggested". These are suggestions for the semantic review, never final mappings.

    ../.venv/bin/python scripts/pde/map_domains.py
"""

import re
import sys
from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from common import AUDIT_JSON, CANDIDATES_JSONL, CONCEPTS_JSON, GUIDE_JSON, nfkc, read_json, write_json, write_jsonl
from concepts_def import build_concepts
from dedupe_pde import question_asks

FIELD_WEIGHTS = {"ask": 1.0, "key": 0.8, "options": 0.3, "explanation": 0.4}
TFIDF_WEIGHT = 12.0


def compile_keywords(concepts):
    out = {}
    for c in concepts:
        pats = []
        for kw in c["keywords"]:
            term, _, w = kw.rpartition(":")
            body = re.escape(term.lower())
            tail = r"\b" if len(term) <= 4 and term[-1].isalnum() else ""
            head = r"\b" if term[0].isalnum() else ""
            pats.append((term, float(w), re.compile(head + body + tail)))
        out[c["id"]] = pats
    return out


def fields(q, core):
    keyed = [o["text"] for o in q["options"] if o["label"] in q["answer_labels"]]
    other = [o["text"] for o in q["options"] if o["label"] not in q["answer_labels"]]
    return {
        "ask": nfkc(core).lower(),
        "key": nfkc(" ".join(keyed)).lower(),
        "options": nfkc(" ".join(other)).lower(),
        "explanation": nfkc((q["explanation"] or "")[:900]).lower(),
    }


def main():
    guide = read_json(GUIDE_JSON)
    concepts = build_concepts(guide)
    write_json(CONCEPTS_JSON, {"generated_by": "scripts/pde/concepts_def.py", "source": guide["guide_title"], "concepts": concepts})
    objectives = [(d, o) for d in guide["domains"] for o in d["objectives"]]
    patterns = compile_keywords(concepts)
    by_objective = defaultdict(list)
    for c in concepts:
        by_objective[c["objective"]].append(c)

    questions = read_json(AUDIT_JSON)["questions"]
    cores = question_asks(questions)

    rubric = [" ".join([o["title"], *o["considerations"], *(c["name"] + " " + c["description"] + " " + " ".join(k.rpartition(":")[0] for k in c["keywords"]) for c in by_objective[o["code"]])]) for _, o in objectives]
    docs = [" ".join(fields(q, cores[q["qnum"]]).values()) for q in questions]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True, min_df=1).fit(rubric + docs)
    sims = cosine_similarity(vec.transform(docs), vec.transform(rubric))

    rows = []
    for qi, q in enumerate(questions):
        f = fields(q, cores[q["qnum"]])
        concept_scores, matched = {}, {}
        for c in concepts:
            score, terms = 0.0, []
            for term, w, pat in patterns[c["id"]]:
                hit = sum(FIELD_WEIGHTS[name] for name, text in f.items() if pat.search(text))
                if hit:
                    score += w * hit
                    terms.append(term)
            if score:
                concept_scores[c["id"]] = round(score, 2)
                matched[c["id"]] = terms
        scored = []
        for oi, (d, o) in enumerate(objectives):
            cs = sorted((concept_scores.get(c["id"], 0.0), c["id"]) for c in by_objective[o["code"]])
            kw = cs[-1][0] + 0.35 * sum(s for s, _ in cs[:-1])
            total = kw + TFIDF_WEIGHT * float(sims[qi, oi])
            scored.append({
                "objective": o["code"],
                "domain": d["number"],
                "score": round(total, 2),
                "keyword_score": round(kw, 2),
                "tfidf": round(float(sims[qi, oi]), 3),
                "top_concept": cs[-1][1] if cs[-1][0] else None,
                "matched_terms": sorted({t for c in by_objective[o["code"]] for t in matched.get(c["id"], [])}),
            })
        scored.sort(key=lambda s: -s["score"])
        top, second = scored[0]["score"], scored[1]["score"]
        rows.append({
            "source_qnum": q["qnum"],
            "source_key": f"pdf:{q['qnum']}",
            "candidates": scored[:3],
            "margin": round(top - second, 2),
            "alignment_score": round(top / (top + second), 3) if top + second else 0.0,
            "concept_scores": dict(sorted(concept_scores.items(), key=lambda kv: -kv[1])),
            "concept_terms": matched,
            "mapping_provenance": "algorithmically_suggested",
        })
    write_jsonl(CANDIDATES_JSONL, rows)
    dist = defaultdict(int)
    for r in rows:
        dist[r["candidates"][0]["domain"]] += 1
    print(f"candidates: {len(rows)} questions, {len(concepts)} concepts; top-1 domain counts {dict(sorted(dist.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
