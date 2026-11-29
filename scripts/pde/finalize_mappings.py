"""Passes 3 and 4 of the PDE mapping, the approved human-review decisions, and the final mapping file.

Inputs (Passes 2-4 reviewed locally in Cursor, AI-assisted; no external services):
  data/pde/mapped/pde_semantic_review.tsv   Pass 2 decision for every question
  data/pde/mapped/pde_mapping_pass3.tsv     Pass 3 verdict for every targeted question (confirm | change | unresolved)
  data/pde/mapped/pde_mapping_audit.tsv     Pass 4 verdict for every sampled high-confidence question (agree | disagree)
  data/pde/mapped/pde_mapping_decisions.tsv approved human-review decision for every low-confidence question (keep | change)

Provenance describes who reviewed the mapping, and none of these is human verification:
  ai_semantic_review  Pass 2 only (Cursor)
  ai_targeted_review  re-read by Cursor in Pass 3 or the Pass 4 audit
  unresolved          Pass 3 could not settle it
The human-review decisions do not change provenance; they are recorded in `review_decision`.

Pass 3 targets: low or medium confidence, a primary objective outside the Pass 1 top three, a Pass 1 top choice in a
different domain with a small margin, legacy content (retired products, outdated features) and case-study questions.
Pass 4 sample: a seeded random 12% of the remaining high-confidence questions in each domain.

    ../.venv/bin/python scripts/pde/finalize_mappings.py            # writes the mappings, or lists missing verdicts
    ../.venv/bin/python scripts/pde/finalize_mappings.py --targets  # prints the Pass 3 targets and the audit sample
"""

import random
import sys
from collections import Counter, defaultdict

from common import AUDIT_JSON, CANDIDATES_JSONL, CONCEPTS_JSON, GUIDE_JSON, MAPPED, MAPPINGS_JSONL, REPORTS, REVIEW_JSON, read_json, read_jsonl, write_json, write_jsonl
from dedupe_pde import case_study

REVIEW_TSV = MAPPED / "pde_semantic_review.tsv"
PASS3_TSV = MAPPED / "pde_mapping_pass3.tsv"
AUDIT_TSV = MAPPED / "pde_mapping_audit.tsv"
DECISIONS_TSV = MAPPED / "pde_mapping_decisions.tsv"
DECISIONS_APPROVED_AT = "2026-11-28"
DECISION_SCOPES = {"direct", "fallback", "retired", "dated"}
AUDIT_SHARE = 0.12
AUDIT_SEED = 20261126
CONFIDENCE_VALUE = {"high": 0.9, "medium": 0.7, "low": 0.45}
BAND = {"high": "strong", "medium": "moderate", "low": "weak"}
LEGACY_REVIEW = {"renamed_service", "deprecated_feature", "possibly_outdated", "retired_service"}


def rows(path, ncols):
    out = {}
    if not path.exists():
        return out
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) != ncols:
            raise ValueError(f"{path.name}:{n}: expected {ncols} columns, got {len(parts)}")
        q = int(parts[0])
        if q in out:
            raise ValueError(f"{path.name}:{n}: Q{q} appears twice")
        out[q] = [p.strip() for p in parts[1:]]
    return out


def parse_target(value, objectives, label):
    code, _, idx = value.rpartition(".")
    if code not in objectives or not idx.isdigit() or not 1 <= int(idx) <= len(objectives[code][1]["considerations"]):
        raise ValueError(f"{label}: '{value}' is not an objective.consideration of the guide")
    return code, int(idx)


def apply_change(r, target, objectives, label):
    """`obj.k` keeps the remaining secondaries; `obj.k+sec,sec` replaces them."""
    primary, plus, secs = target.partition("+")
    code, idx = parse_target(primary, objectives, label)
    secondary = [s for s in secs.split(",") if s] if plus else r["secondary"]
    for s in secondary:
        if s not in objectives:
            raise ValueError(f"{label}: secondary '{s}' is not an objective of the guide")
    r.update(objective=code, consideration=idx, secondary=[s for s in secondary if s != code])


def main():
    guide = read_json(GUIDE_JSON)
    objectives = {o["code"]: (d, o) for d in guide["domains"] for o in d["objectives"]}
    concepts = {c["id"]: c for c in read_json(CONCEPTS_JSON)["concepts"]}
    questions = {q["qnum"]: q for q in read_json(AUDIT_JSON)["questions"]}
    cands = {r["source_qnum"]: r for r in read_jsonl(CANDIDATES_JSONL)}

    review = {}
    for q, (target, secondary, conf, subtopic) in rows(REVIEW_TSV, 5).items():
        code, idx = parse_target(target, objectives, f"review Q{q}")
        if conf not in CONFIDENCE_VALUE:
            raise ValueError(f"review Q{q}: confidence '{conf}'")
        secs = [s for s in secondary.split(",") if s and s != code]
        for s in secs:
            if s not in objectives:
                raise ValueError(f"review Q{q}: secondary '{s}' is not an objective")
        if not subtopic:
            raise ValueError(f"review Q{q}: subtopic missing")
        review[q] = {"objective": code, "consideration": idx, "secondary": secs, "confidence": conf, "subtopic": subtopic}
    missing = sorted(set(questions) - set(review))
    if missing:
        raise ValueError(f"no semantic review for {len(missing)} questions: {missing[:20]}")

    targets = {}
    for q, r in review.items():
        c = cands[q]
        top = [x["objective"] for x in c["candidates"]]
        reasons = []
        if r["confidence"] != "high":
            reasons.append(f"{r['confidence']} confidence")
        if r["objective"] not in top:
            reasons.append(f"outside Pass 1 top three ({', '.join(top)})")
        elif top[0].split(".")[0] != r["objective"].split(".")[0] and c["margin"] < 2.0:
            reasons.append(f"Pass 1 preferred {top[0]} by a small margin")
        if questions[q]["legacy_status"] in LEGACY_REVIEW:
            reasons.append(f"legacy ({questions[q]['legacy_status']})")
        if case_study(questions[q]["stem"]):
            reasons.append("case study")
        if reasons:
            targets[q] = reasons

    rng = random.Random(AUDIT_SEED)
    by_domain = defaultdict(list)
    for q, r in sorted(review.items()):
        if q not in targets:
            by_domain[int(r["objective"].split(".")[0])].append(q)
    sample = {}
    for dom, qs in sorted(by_domain.items()):
        k = max(3, round(len(qs) * AUDIT_SHARE))
        for q in sorted(rng.sample(qs, min(k, len(qs)))):
            sample[q] = dom

    if "--targets" in sys.argv:
        print(f"Pass 3 targets: {len(targets)}")
        for q, why in targets.items():
            r = review[q]
            print(f"  Q{q} {r['objective']}.{r['consideration']} [{r['confidence']}] {r['subtopic']} | {'; '.join(why)}")
        print(f"Pass 4 audit sample: {len(sample)} " + str(dict(Counter(sample.values()))))
        print("  " + " ".join(f"Q{q}" for q in sample))
        return 0

    pass3 = rows(PASS3_TSV, 5)
    audit = rows(AUDIT_TSV, 5)
    missing3 = sorted(set(targets) - set(pass3))
    missing4 = sorted(set(sample) - set(audit))
    if missing3 or missing4:
        print(f"missing Pass 3 verdicts: {missing3}\nmissing Pass 4 verdicts: {missing4}")
        return 1
    extra = sorted(set(pass3) - set(targets))
    if extra:
        raise ValueError(f"Pass 3 verdicts for questions that are not targets: {extra}")

    decisions = rows(DECISIONS_TSV, 5)
    out, changes, audit_rows, decided = [], [], [], []
    for q in sorted(review):
        r = dict(review[q])
        provenance, note = "ai_semantic_review", ""
        if q in pass3:
            verdict, target, conf, note = pass3[q]
            if verdict not in ("confirm", "change", "unresolved"):
                raise ValueError(f"Pass 3 Q{q}: verdict '{verdict}'")
            if not note:
                raise ValueError(f"Pass 3 Q{q}: a note is required")
            if verdict == "change":
                changes.append({"qnum": q, "from": f"{r['objective']}.{r['consideration']}", "to": target, "note": note})
                apply_change(r, target, objectives, f"Pass 3 Q{q}")
            if conf:
                if conf not in CONFIDENCE_VALUE:
                    raise ValueError(f"Pass 3 Q{q}: confidence '{conf}'")
                r["confidence"] = conf
            provenance = "unresolved" if verdict == "unresolved" else "ai_targeted_review"
        if q in audit:
            verdict, target, _, anote = audit[q]
            if verdict not in ("agree", "disagree"):
                raise ValueError(f"Pass 4 Q{q}: verdict '{verdict}'")
            audit_rows.append({"qnum": q, "domain": sample[q], "verdict": verdict, "note": anote})
            if verdict == "disagree":
                changes.append({"qnum": q, "from": f"{r['objective']}.{r['consideration']}", "to": target, "note": anote})
                apply_change(r, target, objectives, f"Pass 4 Q{q}")
            note = anote
            provenance = "ai_targeted_review"

        decision = None
        if q in decisions:
            verdict, target, scope, text = decisions[q]
            if verdict not in ("keep", "change") or scope not in DECISION_SCOPES or not text:
                raise ValueError(f"decision Q{q}: needs keep|change, a scope in {sorted(DECISION_SCOPES)} and a rationale")
            if r["confidence"] != "low":
                raise ValueError(f"decision Q{q}: decisions cover low-confidence mappings only, not {r['confidence']}")
            current = f"{r['objective']}.{r['consideration']}"
            if verdict == "keep":
                primary, _, secs = target.partition("+")
                if primary != current or sorted(s for s in secs.split(",") if s) != sorted(r["secondary"]):
                    raise ValueError(f"decision Q{q}: keep {target} does not match the reviewed mapping {current}+{','.join(r['secondary'])}")
            else:
                if target.partition("+")[0] == current:
                    raise ValueError(f"decision Q{q}: change to the current mapping {current}")
                apply_change(r, target, objectives, f"decision Q{q}")
            decision = {
                "decision": verdict,
                "previous": current,
                "final": f"{r['objective']}.{r['consideration']}",
                "scope": scope,
                "rationale": text,
                "approved_by": "human reviewer",
                "approved_at": DECISIONS_APPROVED_AT,
                "source": DECISIONS_TSV.name,
            }
            decided.append({"qnum": q, **decision})

        d, o = objectives[r["objective"]]
        concept = concepts[f"pde-{r['objective']}-{r['consideration']}"]
        c = cands[q]
        consideration = o["considerations"][r["consideration"] - 1]
        scope = {r["objective"], *r["secondary"]}
        extra_concepts = [cid for cid, s in c["concept_scores"].items() if cid != concept["id"] and concepts[cid]["objective"] in scope and s >= 3][:2]
        pass1_top = c["candidates"][0]["objective"]
        rationale = f"{r['subtopic']}. Tests \"{consideration}\" ({r['objective']} {o['title'].rstrip('.')})."
        if r["secondary"]:
            rationale += " Also touches " + ", ".join(f"{s} {objectives[s][1]['title'].rstrip('.')}" for s in r["secondary"]) + "."
        if decision:
            how = "kept" if decision["decision"] == "keep" else f"changed from {decision['previous'].rsplit('.', 1)[0]}"
            rationale += f" Approved review decision ({how}): {decision['rationale']}"
        elif note:
            rationale += f" Review note: {note}"
        unresolved = provenance == "unresolved"
        out.append({
            "source_qnum": q,
            "source_key": f"pdf:{q}",
            "primary_domain_number": None if unresolved else d["number"],
            "primary_domain_title": None if unresolved else d["title"],
            "primary_objective_code": None if unresolved else r["objective"],
            "primary_consideration": None if unresolved else consideration,
            "secondary_objective_codes": [] if unresolved else r["secondary"],
            "topic": concept["name"],
            "subtopic": r["subtopic"],
            "concepts": [] if unresolved else [concept["id"], *extra_concepts],
            "concept_terms": {cid: c["concept_terms"].get(cid, []) for cid in [concept["id"], *extra_concepts]},
            "alignment_score": CONFIDENCE_VALUE[r["confidence"]],
            "alignment_band": BAND[r["confidence"]],
            "confidence": r["confidence"],
            "confidence_value": CONFIDENCE_VALUE[r["confidence"]],
            "mapping_provenance": provenance,
            "rationale": rationale,
            "ai_review_note": note or None,
            "review_decision": decision,
            "guide_evidence": f"Section {d['number']}: {d['title']} > {r['objective']} {o['title'].rstrip('.')} > {consideration}",
            "status": "unmapped" if unresolved else "mapped",
            "pass1_top_objective": pass1_top,
            "pass1_agrees": pass1_top == r["objective"],
            "pass3_reasons": targets.get(q, []),
            "legacy_status": questions[q]["legacy_status"],
            "legacy_hits": questions[q]["legacy_hits"],
        })

    low = {m["source_qnum"] for m in out if m["confidence"] == "low"}
    if set(decisions) != low:
        raise ValueError(f"decisions must cover exactly the low-confidence mappings; missing {sorted(low - set(decisions))}, extra {sorted(set(decisions) - low)}")
    for m in out:
        if m["status"] == "mapped" and str(m["primary_domain_number"]) != m["primary_objective_code"].split(".")[0]:
            raise ValueError(f"Q{m['source_qnum']}: domain {m['primary_domain_number']} does not derive from objective {m['primary_objective_code']}")

    write_jsonl(MAPPINGS_JSONL, out)
    write_json(REVIEW_JSON, {
        "generated_by": "scripts/pde/finalize_mappings.py",
        "reviewer": "Passes 2-4: local review in Cursor (AI-assisted, no external services), not human verification. Low-confidence decisions: approved by the human reviewer.",
        "passes": {
            "pass1": "scripts/pde/map_domains.py (algorithmically_suggested candidates)",
            "pass2": REVIEW_TSV.name,
            "pass3": PASS3_TSV.name,
            "pass4": AUDIT_TSV.name,
            "human_decisions": DECISIONS_TSV.name,
        },
        "pass3_targets": {str(q): why for q, why in targets.items()},
        "audit_seed": AUDIT_SEED,
        "audit_sample": audit_rows,
        "changes": changes,
        "decisions": decided,
    })
    write_report(out, guide, targets, audit_rows, changes, decided)
    return 0


def bda(counts, weights):
    """Blueprint Distribution Alignment, as in lib/blueprint.ts: 100 * (1 - 0.5 * sum |share - weight|)."""
    total = sum(counts.values()) or 1
    return round(100 * (1 - 0.5 * sum(abs(counts.get(n, 0) / total - w / 100) for n, w in weights.items())), 1)


def write_report(out, guide, targets, audit_rows, changes, decided):
    weights = {d["number"]: d["weight_percent"] for d in guide["domains"]}
    mapped = [m for m in out if m["status"] == "mapped"]
    dom = Counter(m["primary_domain_number"] for m in mapped)
    obj = Counter(m["primary_objective_code"] for m in mapped)
    prov = Counter(m["mapping_provenance"] for m in out)
    conf = Counter(m["confidence"] for m in out)
    agree_pass1 = sum(1 for m in mapped if m["pass1_agrees"])
    per_dom_audit = defaultdict(lambda: [0, 0])
    for a in audit_rows:
        per_dom_audit[a["domain"]][0] += 1
        per_dom_audit[a["domain"]][1] += a["verdict"] == "agree"
    stats = {
        "questions": len(out),
        "mapped": len(mapped),
        "unresolved": len(out) - len(mapped),
        "provenance": dict(prov),
        "confidence": dict(conf),
        "domains": {str(n): dom.get(n, 0) for n in weights},
        "objectives": dict(sorted(obj.items(), key=lambda kv: [int(x) for x in kv[0].split(".")])),
        "pass1_top1_agreement": round(agree_pass1 / max(1, len(mapped)), 3),
        "pass3_targets": len(targets),
        "pass3_changes": sum(1 for c in changes if c["qnum"] in targets),
        "audit": {str(k): {"sampled": v[0], "agree": v[1]} for k, v in sorted(per_dom_audit.items())},
        "bda": bda(dom, weights),
        "human_decisions": {"total": len(decided), "keep": sum(d["decision"] == "keep" for d in decided), "change": sum(d["decision"] == "change" for d in decided), "by_scope": dict(Counter(d["scope"] for d in decided))},
    }
    write_json(REPORTS / "pde_mapping_report.json", stats)
    total = len(mapped) or 1
    lines = [
        "# PDE domain and objective mapping report",
        "",
        "All 469 source questions were mapped to the official PDE exam guide (5 sections, 19 objectives, 67 considerations) with local processing only. No external LLM or document service was used.",
        "",
        "## Method",
        "",
        "1. **Pass 1, candidates (`algorithmically_suggested`):** `scripts/pde/map_domains.py` scores each question (stem, keyed answer, other options, explanation) against every objective using weighted concept keywords and TF-IDF similarity to the objective's rubric, and keeps the top three. These scores are suggestions only and are never used as the mapping.",
        "2. **Pass 2, AI semantic review (`ai_semantic_review`):** every question was read in local batches by the Cursor agent (`scripts/pde/review_batch.py`), with its keyed answer and the Pass 1 candidates. Each got a primary objective and consideration, optional secondary objectives, a confidence, and a one-line statement of what it tests (`data/pde/mapped/pde_semantic_review.tsv`).",
        "3. **Pass 3, AI targeted review (`ai_targeted_review` or `unresolved`):** every question with low or medium confidence, a primary objective outside the Pass 1 top three, a close cross-domain Pass 1 alternative, legacy content, or case-study context was re-read in full by the Cursor agent, explanation included, and confirmed, changed or left unresolved (`pde_mapping_pass3.tsv`).",
        f"4. **Pass 4, AI stratified audit (`ai_targeted_review`):** a seeded random {int(AUDIT_SHARE * 100)}% (at least 3) of the remaining high-confidence questions in each domain was re-read in full by the Cursor agent in a separate pass (`pde_mapping_audit.tsv`).",
        f"5. **Approved human-review decisions:** the {len(decided)} low-confidence mappings were decided by the human reviewer from `pde_human_review_packet.md` ({sum(d['decision'] == 'keep' for d in decided)} kept, {sum(d['decision'] == 'change' for d in decided)} changed; `pde_mapping_decisions.tsv`). They stay low confidence and flagged for review; provenance is unchanged.",
        "",
        "Passes 2 to 4 were performed by the Cursor agent (AI-assisted, local). They are not human verification: apart from the decisions in step 5, no mapping has been verified by a human.",
        "",
        "## Provenance",
        "",
        "| Provenance | Meaning | Questions |",
        "|---|---|---|",
        *[f"| `{k}` | {meaning} | {prov.get(k, 0)} |" for k, meaning in (("algorithmically_suggested", "Pass 1 score only"), ("ai_semantic_review", "Pass 2 by the Cursor agent only"), ("ai_targeted_review", "re-read by the Cursor agent in Pass 3 or Pass 4; not human verification"), ("unresolved", "Pass 3 could not settle it"))],
        "",
        "## Confidence (semantic, independent of the Pass 1 score)",
        "",
        "| Confidence | Questions | Share |",
        "|---|---|---|",
        *[f"| {k} | {conf.get(k, 0)} | {conf.get(k, 0) / len(out):.1%} |" for k in ("high", "medium", "low")],
        "",
        f"The Pass 1 top candidate equals the final objective for {agree_pass1} of {len(mapped)} mapped questions ({stats['pass1_top1_agreement']:.1%}).",
        "",
        "## Domain distribution versus official weights",
        "",
        "Assignments were never adjusted to match the weights.",
        "",
        "| Section | Questions | Bank share | Official weight |",
        "|---|---|---|---|",
        *[f"| {d['number']}. {d['title']} | {dom.get(d['number'], 0)} | {dom.get(d['number'], 0) / total:.1%} | {d['weight_percent']}% |" for d in guide["domains"]],
        "",
        f"Blueprint Distribution Alignment (formula of `lib/blueprint.ts`): **{stats['bda']}**.",
        "",
        "## Objectives",
        "",
        "| Objective | Questions |",
        "|---|---|",
        *[f"| {code} {o['title'].rstrip('.')} | {obj.get(code, 0)} |" for d in guide["domains"] for o in d["objectives"] for code in [o["code"]]],
        "",
        "## Pass 3 targeted review",
        "",
        f"- Targets: **{len(targets)}**; mappings changed: **{stats['pass3_changes']}**; unresolved: **{stats['unresolved']}**.",
        "",
        "## Pass 4 stratified audit",
        "",
        "| Section | Sampled | Agreed | Agreement |",
        "|---|---|---|---|",
        *[f"| {k} | {v[0]} | {v[1]} | {v[1] / v[0]:.0%} |" for k, v in sorted(per_dom_audit.items())],
        "",
        "## Changes made during Passes 3 and 4 (Cursor agent)",
        "",
        *([f"- Q{c['qnum']}: {c['from']} -> {c['to']}. {c['note']}" for c in changes] or ["- None."]),
        "",
        "## Approved human-review decisions (low-confidence mappings)",
        "",
        "Scope: `direct` is within the guide; `fallback` is outside the current guide's direct scope, so the objective is the nearest fallback; `retired` is a retired product detail; `dated` is outdated context. Every one of these mappings stays low confidence and flagged for review.",
        "",
        "| Question | Decision | Before | After | Scope | Rationale |",
        "|---|---|---|---|---|---|",
        *[f"| Q{d['qnum']} | {d['decision']} | {d['previous']} | {d['final']} | {d['scope']} | {d['rationale']} |" for d in decided],
        "",
    ]
    (REPORTS / "pde_mapping_report.md").write_text("\n".join(lines))
    print(f"mappings: {len(out)}; provenance {dict(prov)}; confidence {dict(conf)}; domains {stats['domains']}; BDA {stats['bda']}")


if __name__ == "__main__":
    sys.exit(main())
