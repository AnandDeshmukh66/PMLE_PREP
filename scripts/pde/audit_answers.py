"""Answer and anomaly audit of the extracted PDE questions (local only).

    ../.venv/bin/python scripts/pde/audit_answers.py

Inputs : data/pde/normalized/pde_questions.jsonl (extraction, never modified)
         data/pde/normalized/pde_manual_overrides.json (reviewed corrections and answer decisions)
         data/pde/normalized/pde_legacy_rules.json
Outputs: data/pde/normalized/pde_answer_audit.json            per-question final options, claims, issues, legacy
         data/pde/reports/pde_answer_verification_report.md

Every printed key is kept as the source's claim ("pdf_key"). The audit only adds evidence:
  * explanation_key - the option(s) the source's own explanation argues for, when it contradicts the key;
  * audit_flag      - the reviewed key cannot be relied on (self-contradictory or outdated premise);
  * incomplete      - the key lists fewer letters than the stem's "(Choose N)";
  * duplicate_key   - one per conflicting duplicate copy: the partner's printed key re-lettered into this question's
                      option order (`labels`), with the partner's printed letters kept in `partner_printed_labels`.
The app turns any of these into verification "contested" (provisional feedback, not graded).
Reviewed explanation claims (`explanation_claim_reviews`) only fill in what the detector missed; they are metadata
and never add a key. Presentation corrections change displayed text only and keep the original explanation.
Fails when an override no longer matches the source, an automatically detected contradiction has no review, or the
contested set differs from the approved answer decisions.
"""

import copy
import re
import sys
from collections import Counter

from common import AUDIT_JSON, DUPLICATES_JSON, LEGACY_JSON, OVERRIDES_JSON, QUESTIONS_JSONL, REPORTS, nfkc, read_json, read_jsonl, write_json
from dedupe_pde import find_pairs
from explanation_key import explanation_claim

RESOLVED_BY = {
    "options_restored_from_explanation": {"missing_options", "incomplete_options_in_stem", "answer_not_in_options"},
    "option_label_corrected": {"non_sequential_option_labels"},
    "source_typo_corrected": set(),
    "pdf_text_corrected": set(),
    "explanation_marker_corrected": set(),
}
EVIDENCE_BASIS = {"same_question", "sibling_copy", "bank_convention", "product_naming"}
DISSENT = ("explanation_key", "duplicate_key", "audit_flag")


def is_contested(rec):
    return any(c["kind"] in DISSENT or c.get("incomplete") for c in rec["claims"])


def provisional(rec):
    """What the app shows as provisional feedback (lib/verification.ts): the explanation's labels when the key is incomplete, else the printed key."""
    key = next(c for c in rec["claims"] if c["kind"] == "pdf_key")
    if key.get("incomplete"):
        return next((c["labels"] for c in rec["claims"] if c["kind"] == "explanation_key" and set(key["labels"]) <= set(c["labels"])), key["labels"])
    return key["labels"]


def correction_detail(c):
    d = {k: c[k] for k in ("id", "issue", "field", "evidence_basis") if k in c}
    for k in ("original", "corrected", "replacements", "label", "sibling_qnums", "independently_verified"):
        if k in c:
            d[k] = c[k]
    return d


def apply_corrections(rec, corrections, problems):
    rec = copy.deepcopy(rec)
    applied = []
    for c in corrections:
        if c["field"] == "options":
            if rec["options"] != c["original"]:
                problems.append(f"{c['id']}: extracted options no longer match the override's original")
                continue
            rec["options"] = c["corrected"]
        elif c["field"] == "option_label":
            frm, to = c["corrected"]["from"], c["corrected"]["to"]
            if [o["label"] for o in rec["options"]] != c["original"]["options"] or rec["answer_labels"] != c["original"]["answer"]:
                problems.append(f"{c['id']}: extracted labels no longer match the override's original")
                continue
            rec["options"] = [{**o, "label": to if o["label"] == frm else o["label"]} for o in rec["options"]]
            rec["answer_labels"] = [to if a == frm else a for a in rec["answer_labels"]]
            pattern = re.compile(rf"\b((?:answer|option)\s+(?:is\s+)?){frm}\b", re.I)
            new_expl, n = pattern.subn(rf"\g<1>{to}", rec["explanation"] or "")
            if n != c.get("explanation_replacements", 0):
                problems.append(f"{c['id']}: expected {c.get('explanation_replacements', 0)} explanation references to {frm}, found {n}")
                continue
            rec["explanation"] = new_expl
        elif c["field"] == "option_text":
            opt = next((o for o in rec["options"] if o["label"] == c["label"]), None)
            if not opt or c["original"] not in opt["text"]:
                problems.append(f"{c['id']}: option {c['label']} no longer contains the override's original text")
                continue
            opt["text"] = opt["text"].replace(c["original"], c["corrected"], 1)
        elif c["field"] == "text":
            ok = True
            for r in c["replacements"]:
                target = rec if r["in"] == "stem" else next((o for o in rec["options"] if r["in"] == f"option:{o['label']}"), None)
                key = "stem" if r["in"] == "stem" else "text"
                if target is None or target[key].count(r["from"]) != 1:
                    problems.append(f"{c['id']}: '{r['from']}' does not occur exactly once in {r['in']}")
                    ok = False
                    continue
                target[key] = target[key].replace(r["from"], r["to"])
            if not ok:
                continue
        elif c["field"] == "explanation":
            expl = rec["explanation"] or ""
            if any(expl.count(r["from"]) != 1 for r in c["replacements"]):
                problems.append(f"{c['id']}: a replacement does not occur exactly once in the explanation")
                continue
            rec.setdefault("explanation_original", expl)
            for r in c["replacements"]:
                expl = expl.replace(r["from"], r["to"])
            rec["explanation"] = expl
        else:
            problems.append(f"{c['id']}: unknown field {c['field']}")
            continue
        rec["issues"] = [i for i in rec["issues"] if i not in RESOLVED_BY.get(c["issue"], set())] + [c["issue"]]
        applied.append(c["id"])
    return rec, applied


def detect_legacy(rec, rules):
    txt = nfkc(rec["stem"] + " " + " ".join(o["text"] for o in rec["options"]))
    hits = [
        {"rule": r["id"], "kind": r["kind"], "severity": r["severity"], "term": r["term"], "modern": r["modern"]}
        for r in rules
        if re.search(r["pattern"], txt, 0 if r.get("case_sensitive") else re.I)
    ]
    kinds = {(h["kind"], h["severity"]) for h in hits}
    if any(k == "deprecated" for k, _ in kinds):
        status = "deprecated_feature"
    elif any(k == "possibly_outdated" for k, _ in kinds):
        status = "possibly_outdated"
    elif any(k == "renamed" and s >= 1 for k, s in kinds):
        status = "renamed_service"
    elif hits:
        status = "renamed_terminology"
    else:
        status = "current"
    return status, hits


def main():
    questions = read_jsonl(QUESTIONS_JSONL)
    overrides = read_json(OVERRIDES_JSON)
    rules = read_json(LEGACY_JSON)["rules"]
    by_q = {}
    problems = []
    if not (overrides.get("approval") or {}).get("approved_by"):
        problems.append("overrides: the corrections have no recorded approval")
    for c in overrides["corrections"]:
        by_q.setdefault(c["qnum"], []).append(c)
        if c.get("evidence_basis") not in EVIDENCE_BASIS:
            problems.append(f"{c['id']}: evidence_basis must be one of {sorted(EVIDENCE_BASIS)}")
        if c.get("evidence_basis") == "sibling_copy" and (not c.get("sibling_qnums") or c.get("independently_verified") is not False):
            problems.append(f"{c['id']}: a sibling-copy correction needs sibling_qnums and independently_verified: false")
    presentation = {}
    for c in overrides.get("presentation_corrections", []):
        presentation.setdefault(c["qnum"], []).append(c)
    reviews = {r["qnum"]: r for r in overrides["answer_reviews"]}
    claim_reviews = {r["qnum"]: r for r in overrides.get("explanation_claim_reviews", [])}
    known = {r["qnum"] for r in questions}
    problems += [f"override for unknown question {q}" for q in list(by_q) + list(reviews) + list(presentation) + list(claim_reviews) if q not in known]

    out, detected, claim_reviewed = [], [], []
    stats = Counter()
    for src in questions:
        rec, applied = apply_corrections(src, by_q.get(src["qnum"], []), problems)
        rec, shown = apply_corrections(rec, presentation.get(src["qnum"], []), problems)
        labels = [o["label"] for o in rec["options"]]
        multi = len(rec["answer_labels"]) > 1 or "choose_count_mismatch" in rec["issues"]
        ex_labels, ex_evidence = explanation_claim(rec["explanation"], labels, multi=multi)
        method = "automated"
        cr = claim_reviews.get(rec["qnum"])
        if cr:
            if ex_labels is not None:
                problems.append(f"Q{rec['qnum']}: explanation claim review is redundant; the detector already finds {ex_labels}")
            elif cr["quote"] not in (rec["explanation"] or ""):
                problems.append(f"Q{rec['qnum']}: explanation claim review quote not found in the explanation")
            else:
                ex_labels, ex_evidence, method = sorted(cr["labels"]), cr["quote"], "review"
                claim_reviewed.append(rec["qnum"])
        agreement = "no_explicit_claim" if ex_labels is None else "agrees" if ex_labels == sorted(rec["answer_labels"]) else "differs"
        stats[agreement] += 1
        if agreement == "differs":
            detected.append(rec["qnum"])
        review = reviews.get(rec["qnum"])
        if method == "review" and agreement == "differs" and not review:
            problems.append(f"Q{rec['qnum']}: a reviewed explanation claim may not introduce a new contradiction without an answer review")
        if agreement == "differs" and not review:
            problems.append(f"Q{rec['qnum']}: explanation supports {ex_labels} but key is {rec['answer_labels']}; add an answer_reviews decision")

        claim = {"kind": "pdf_key", "labels": rec["answer_labels"], "weight": 1.0}
        claims = [claim]
        issues = list(rec["issues"])
        if any(a not in labels for a in rec["answer_labels"]):
            problems.append(f"Q{rec['qnum']}: key {rec['answer_labels']} not among options {labels} after corrections")
        if review and review["decision"] == "contested":
            if review.get("key_incomplete"):
                claim["incomplete"] = True
            if review.get("explanation_labels"):
                claims.append({"kind": "explanation_key", "labels": review["explanation_labels"], "weight": 0.5})
                issues.append("explanation_contradicts_key")
            if review.get("audit_flag"):
                claims.append({"kind": "audit_flag", "labels": rec["answer_labels"], "weight": 0.0})
                issues.append("answer_audit_flag")
        elif review and review["decision"] != "consistent":
            problems.append(f"Q{rec['qnum']}: unknown review decision {review['decision']}")
        if "choose_count_mismatch" in issues and not claim.get("incomplete"):
            problems.append(f"Q{rec['qnum']}: '(Choose N)' does not match the key and no review marks it incomplete")

        legacy_status, legacy_hits = detect_legacy(rec, rules)
        stats[f"legacy:{legacy_status}"] += 1
        out.append(
            {
                "qnum": rec["qnum"],
                "page": rec["page"],
                "stem": rec["stem"],
                "options": rec["options"],
                "answer_labels": rec["answer_labels"],
                "explanation": rec["explanation"],
                "claims": claims,
                "issues": sorted(set(issues)),
                "corrections": applied,
                "correction_details": [correction_detail(c) for c in by_q.get(rec["qnum"], []) if c["id"] in applied],
                "presentation_corrections": [correction_detail(c) for c in presentation.get(rec["qnum"], []) if c["id"] in shown],
                "explanation_original": rec.get("explanation_original"),
                "explanation_claim": {"labels": ex_labels, "agreement": agreement, "evidence": ex_evidence, "method": method},
                "review": review,
                "legacy_status": legacy_status,
                "legacy_hits": legacy_hits,
            }
        )

    for q, r in reviews.items():
        if r["decision"] == "contested" and not (r.get("explanation_labels") or r.get("audit_flag") or r.get("key_incomplete")):
            problems.append(f"Q{q}: contested review without evidence")

    # The same question keyed differently elsewhere in the source: each copy gets the other's key as evidence.
    dups = find_pairs(out)
    write_json(DUPLICATES_JSON, dups)
    by_num = {r["qnum"]: r for r in out}
    inconsistent = []
    for p in dups["pairs"]:
        if p["answers_agree"]:
            continue
        a, b = by_num[int(p["a"][4:])], by_num[int(p["b"][4:])]
        inconsistent.append((a["qnum"], b["qnum"]))
        for rec, other, mapped in ((a, b, p["b_key_as_a"]), (b, a, p["a_key_as_b"])):
            if not mapped:
                problems.append(f"Q{rec['qnum']}: key of its duplicate Q{other['qnum']} cannot be matched to its options; review manually")
                continue
            if any(c["kind"] == "duplicate_key" and c.get("duplicate_of") == other["qnum"] for c in rec["claims"]):
                continue
            # `labels` is the partner's printed key re-lettered into this question's option order, not the partner's printed letters.
            rec["claims"].append({"kind": "duplicate_key", "labels": mapped, "weight": 0.5, "duplicate_of": other["qnum"], "partner_printed_labels": other["answer_labels"]})
            rec["issues"] = sorted(set(rec["issues"]) | {"inconsistent_duplicate_key"})
    stats["inconsistent_duplicate_pairs"] = len(inconsistent)
    stats["contested"] = sum(1 for r in out if is_contested(r))
    stats["explanation_claims_reviewed"] = len(claim_reviewed)

    decisions = overrides.get("answer_decisions") or {}
    approved = {int(q) for q in decisions.get("questions", {})}
    contested_now = {r["qnum"] for r in out if is_contested(r)}
    if approved != contested_now:
        problems.append(f"contested questions {sorted(contested_now)} differ from the approved answer decisions {sorted(approved)}")

    write_json(AUDIT_JSON, {"generated_by": "scripts/pde/audit_answers.py", "questions": out, "stats": dict(stats), "problems": problems})
    write_report(out, stats, overrides, detected, problems, dups, inconsistent, claim_reviewed)
    print(f"audit: {len(out)} questions; explanation agrees {stats['agrees']}, no explicit claim {stats['no_explicit_claim']}, differs {stats['differs']}; contested {stats['contested']}; corrections {sum(len(v) for v in by_q.values())}")
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    return 0


def fmt(labels):
    return ", ".join(labels) if labels else "-"


def write_report(out, stats, overrides, detected, problems, dups, inconsistent, claim_reviewed):
    legacy = [r for r in out if r["legacy_status"] not in ("current", "renamed_terminology")]
    contested = [r for r in out if is_contested(r)]
    by_num = {r["qnum"]: r for r in out}
    decisions = (overrides.get("answer_decisions") or {}).get("questions", {})
    lines = [
        "# PDE answer verification report",
        "",
        "Source: CertyIQ \"Professional Data Engineer\" question bank PDF (third-party, not affiliated with or endorsed by Google). Every answer key and explanation is the source's claim. Nothing in this bank is Google-verified, and no answer was changed to an AI-generated one.",
        "",
        "This report separates three kinds of statement: **source facts** (printed keys, explanations and duplicate copies in the PDF), **review conclusions** (judgements from the local AI-assisted review in Cursor, which are not source facts and not human verification) and **approved decisions** (recorded in `pde_manual_overrides.json`, approved by the human reviewer on "
        f"{(overrides.get('approval') or {}).get('approved_at', '-')}).",
        "",
        "## How answers are represented",
        "",
        f"- **Source key (unverified), {len(out) - len(contested)} questions:** the printed key is the only key. Learners can practise and are graded against it, and the UI labels it as an unverified third-party key.",
        f"- **Contested, {len(contested)} questions:** the source contradicts itself or its key cannot be relied on. Learners still practise, but get provisional feedback only. These answers count towards accuracy only if the learner turns on contested grading. The printed key is always kept as the source's claim; provisional feedback is shown separately.",
        "",
        "## Explanation versus key",
        "",
        f"- The explanation explicitly states the keyed option(s): **{stats['agrees']}**, of which {len(claim_reviewed)} were found by review because the automated detector missed the wording ({', '.join(f'Q{q}' for q in claim_reviewed) or 'none'}; listed in `explanation_claim_reviews`). These reviewed claims are metadata only and never become answer keys.",
        f"- The explanation makes no explicit letter claim: **{stats['no_explicit_claim']}**. A pattern scan found none that names a letter different from its key; Q418 contradicts its key by naming the option's text, not its letter.",
        f"- An explicit statement differs from the key (automated detection): **{stats['differs']}** ({', '.join(f'Q{q}' for q in detected) or 'none'}). Each one has a review decision.",
        "",
        "## Contested questions",
        "",
        "For duplicate copies, *printed* is the partner's key as printed on its own page, and *here* is the same option re-lettered into this question's option order. The two differ whenever the copies list their options in a different order.",
        "",
        "| Question | Printed key (source) | Provisional feedback | Source facts | Review conclusion (AI-assisted) | Approved decision |",
        "|---|---|---|---|---|---|",
    ]
    for r in contested:
        ev, count_diff = [], []
        for c in r["claims"]:
            if c.get("incomplete"):
                ev.append("the stem's '(Choose N)' asks for more answers than the printed key lists")
            if c["kind"] == "explanation_key":
                ev.append(f"the explanation argues for {fmt(c['labels'])}")
            if c["kind"] == "audit_flag":
                ev.append("the explanation's statements about the options conflict with the key")
            if c["kind"] == "duplicate_key":
                o = c["duplicate_of"]
                ev.append(f"Q{o} (p. {by_num[o].get('page', '?')}) prints the same question with key {fmt(c['partner_printed_labels'])} (printed), which is {fmt(c['labels'])} here")
                if len(c["labels"]) != len(r["answer_labels"]):
                    count_diff.append((o, c["labels"]))
        if r["review"]:
            why = r["review"]["rationale"]
        elif count_diff:
            why = " ".join(
                f"The copies disagree on the number of answers ({len(r['answer_labels'])} here versus {len(labels)} in Q{o}), not on a different single answer: "
                + (f"Q{o}'s single key is option {fmt(labels)} here, one of this copy's keys." if len(labels) < len(r["answer_labels"]) else f"this copy's single key {fmt(r['answer_labels'])} is one of Q{o}'s keys ({fmt(labels)} here).")
                for o, labels in count_diff
            )
        else:
            why = "The source prints the same question elsewhere with a different key; neither copy is graded authoritatively."
        lines.append(f"| Q{r['qnum']} | {fmt(r['answer_labels'])} | {fmt(provisional(r))} | {'; '.join(ev)} | {why} | {decisions.get(str(r['qnum']), '-')} |")
    lines += [
        "",
        "Review conclusions about Q413 and Q418 that refer to current Bigtable behaviour come from the reviewer's general knowledge, not from the source, and were not used to choose an answer.",
    ]
    for r in overrides["answer_reviews"]:
        if r.get("approved_decision"):
            lines.append(f"- Q{r['qnum']} approved decision: {r['approved_decision']}")
    st = dups["stats"]
    lines += [
        "",
        "## Duplicate candidates (all kept as separate questions)",
        "",
        f"- Candidate pairs: **{st['pairs']}** ({st['exact']} identical, {st['fuzzy']} near-identical), covering {st['questions_in_pairs']} questions. Every pair is stored as `pending`, so all 469 questions stay available to learners; reviewers see the pairs in Exam Coverage & Quality.",
        f"- Case-study questions: {', '.join(f'{k} {v}' for k, v in dups['case_study_groups'].items())}. The shared case-study text is removed before comparison, and no case-study pair was produced ({st['case_study_pairs']}).",
        f"- Pairs whose copies are keyed differently: **{len(inconsistent)}** ({', '.join(f'Q{a}/Q{b}' for a, b in inconsistent)}). Both copies of each are contested, and each copy records every conflicting partner as a separate `duplicate_key` claim.",
        "",
        "| Pair | First's printed key | Second's printed key | Second's key in the first's option order | First's key in the second's option order |",
        "|---|---|---|---|---|",
    ]
    for a, b in inconsistent:
        ca = next(c for c in by_num[a]["claims"] if c["kind"] == "duplicate_key" and c["duplicate_of"] == b)
        cb = next(c for c in by_num[b]["claims"] if c["kind"] == "duplicate_key" and c["duplicate_of"] == a)
        lines.append(f"| Q{a} / Q{b} | {fmt(by_num[a]['answer_labels'])} | {fmt(by_num[b]['answer_labels'])} | {fmt(ca['labels'])} | {fmt(cb['labels'])} |")
    lines += [
        "",
        "## Source anomalies and corrections",
        "",
        "Every correction is listed in `data/pde/normalized/pde_manual_overrides.json` with its original text, which the extraction keeps unchanged; the bank carries both the original and the corrected text in each corrected question's raw record (`raw.correction_details`, plus the untouched `raw_text`). "
        f"All {len(overrides['corrections'])} corrections were approved by the human reviewer on {(overrides.get('approval') or {}).get('approved_at', '-')} as editorial normalisation. "
        "Every page of the PDF has an embedded text layer, so \"text extraction error\" means an error in that embedded text, not output from a local OCR step.",
        "",
    ]
    basis_text = {"same_question": "evidence in the same question", "sibling_copy": "relies on a duplicate copy in the same source; not independently verified", "bank_convention": "spelling used throughout the source", "product_naming": "documented product name"}
    for c in overrides["corrections"]:
        basis = basis_text[c["evidence_basis"]]
        if c["evidence_basis"] == "sibling_copy":
            basis = f"relies on sibling copy {', '.join(f'Q{q}' for q in c['sibling_qnums'])}; not independently verified"
        lines.append(f"- **Q{c['qnum']} ({c['issue'].replace('_', ' ')}; {basis}):** {c['rationale']}")
    sib = [c for c in overrides["corrections"] if c["evidence_basis"] == "sibling_copy"]
    sib_list = ", ".join("Q" + str(c["qnum"]) for c in sib)
    lines += ["", f"The {len(sib)} sibling-copy corrections ({sib_list}) take their wording from another copy of the same question in the same PDF. They are approved as normalisation but are not independent source confirmation of the original wording.", ""]
    if overrides.get("presentation_corrections"):
        lines += ["### Presentation corrections", ""]
        for c in overrides["presentation_corrections"]:
            changes = "; ".join(f"'{r['from']}' -> '{r['to']}'" for r in c["replacements"])
            lines.append(f"- **Q{c['qnum']} ({c['issue'].replace('_', ' ')}):** {c['rationale']} Change: {changes}.")
    lines += ["", "## Exhibit review", ""]
    for e in overrides["exhibit_reviews"]:
        lines.append(f"- **Q{e['qnum']}:** {e['finding']}")
    lines += [
        "",
        "## Legacy and outdated services",
        "",
        "Rules: `data/pde/normalized/pde_legacy_rules.json`. These tags are informational: the question keeps its key, and the badge tells learners that a product name or recommendation may have changed.",
        "",
        f"- Status counts: {', '.join(f'{k[7:]} {v}' for k, v in sorted(stats.items()) if k.startswith('legacy:'))}",
        "",
        "| Question | Status | Terms |",
        "|---|---|---|",
    ]
    for r in legacy:
        lines.append(f"| Q{r['qnum']} | {r['legacy_status'].replace('_', ' ')} | {', '.join(sorted({h['term'] for h in r['legacy_hits'] if h['severity'] >= 1}))} |")
    lines += ["", "## Gate", "", "PASS: no open audit problems." if not problems else "FAIL:\n" + "\n".join(f"- {p}" for p in problems), ""]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "pde_answer_verification_report.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    sys.exit(main())
