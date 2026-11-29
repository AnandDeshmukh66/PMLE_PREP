"""Builds the import-ready PDE bank (data/pde/processed/pde_bank.json) for scripts/import-cert.ts.

Combines the official guide, the audited questions (overrides applied), the reviewed objective mappings, the theory
concepts and the intra-PDF duplicate candidates. Every one of the 469 source questions becomes its own source
occurrence; duplicate candidates stay `pending`, so no question is merged or hidden. The bank is validated before it
is written and the build fails on any violation. Local processing only.

    ../.venv/bin/python scripts/pde/build_bank.py
"""

import re
import sys
from collections import Counter
from datetime import datetime, timezone

from common import (
    ASSETS,
    AUDIT_JSON,
    BANK_JSON,
    BANK_PDF,
    BANK_PDF_ORIGINAL_NAME,
    CONCEPTS_JSON,
    DUPLICATES_JSON,
    EXPECTED_QUESTIONS,
    GUIDE_JSON,
    LEGACY_JSON,
    MAPPINGS_JSONL,
    OVERRIDES_JSON,
    QUESTIONS_JSONL,
    REPORTS,
    REVIEW_JSON,
    content_hash,
    read_json,
    read_jsonl,
    stem_hash,
    write_json,
)

CERTIFICATION = {
    "slug": "pde",
    "code": "PDE",
    "name": "Professional Data Engineer",
    "provider": "Google Cloud",
    "description": "Design, build, operationalize, secure, and monitor data processing systems and data platforms on Google Cloud.",
}
VERSION = {"id": "ver_pde_2026", "label": "2026", "guide_title": "Official Professional Data Engineer Certification Exam Guide"}
SOURCE_ID = "pdf"
SOURCE_NAME = "CertyIQ PDE Question Bank PDF (Third-Party)"
KEY_KINDS = {"pdf_key"}
DISSENT_KINDS = {"explanation_key", "duplicate_key", "audit_flag"}
CHOOSE_RE = re.compile(r"\(?choose\s+(two|three|four|2|3|4)\.?\)?", re.I)
IMG_RE = re.compile(r"\[\[img:(\d+)\]\]")
PROVENANCE = {"ai_semantic_review", "ai_targeted_review"}
EXPECTED_EXHIBITS = 17
EXPECTED_CORRECTIONS = 20
EXPECTED_LOW_CONFIDENCE = 24


def expected_verification(s):
    kinds = {c["kind"] for c in s["claims"]}
    return "contested" if any(c.get("incomplete") for c in s["claims"]) or kinds & DISSENT_KINDS else "source_key"


def build():
    guide = read_json(GUIDE_JSON)
    audit = read_json(AUDIT_JSON)
    extracted = {q["qnum"]: q for q in read_jsonl(QUESTIONS_JSONL)}
    mappings = {m["source_qnum"]: m for m in read_jsonl(MAPPINGS_JSONL)}
    concepts = read_json(CONCEPTS_JSON)["concepts"]
    dups = read_json(DUPLICATES_JSON)
    review = read_json(REVIEW_JSON)
    validation = read_json(REPORTS / "extraction_validation.json")
    legacy_rules = read_json(LEGACY_JSON)
    answer_decisions = read_json(OVERRIDES_JSON).get("answer_decisions", {})

    taxonomy = {
        "source_url": None,
        "guide_title": guide["guide_title"],
        "guide_file": guide["original_file_name"],
        "guide_sha256": guide["sha256"],
        "guide_date": guide["effective_date"],
        "date_note": guide["date_note"],
        "weights_sum_percent": guide["weights_sum_percent"],
        "weights_note": guide["weights_note"],
        "domains": [
            {"number": d["number"], "title": d["title"], "weight_percent": d["weight_percent"], "objectives": [{"code": o["code"], "title": o["title"].rstrip("."), "considerations": o["considerations"]} for o in d["objectives"]]}
            for d in guide["domains"]
        ],
    }

    sources = []
    for q in sorted(audit["questions"], key=lambda x: x["qnum"]):
        n = q["qnum"]
        x = extracted[n]
        m = mappings[n]
        choose = CHOOSE_RE.search(q["stem"])
        mapped = m["status"] == "mapped"
        sources.append({
            "source": SOURCE_ID,
            "source_key": f"{SOURCE_ID}:{n}",
            "source_qnum": n,
            "page": x["page"],
            "page_start": x["page"],
            "page_end": x["page_end"],
            "url": None,
            "origin_url": None,
            "topic_label": None,
            "stem": q["stem"],
            "options": q["options"],
            "claims": q["claims"],
            "answer_primary": q["answer_labels"],
            "multi_select": bool(choose) or len(q["answer_labels"]) > 1,
            "explanation": q["explanation"] or None,
            "discussion": [],
            "images": x["images"],
            "raw_text": x["raw_text"],
            "raw": {
                "extraction_method": x["extraction_method"],
                "answer_raw": x["answer_raw"],
                "corrections": q["corrections"],
                "correction_details": q["correction_details"],
                "presentation_corrections": q["presentation_corrections"],
                **({"explanation_original": q["explanation_original"]} if q["explanation_original"] else {}),
                "explanation_claim": q["explanation_claim"],
                "answer_review": q["review"],
                "answer_decision": answer_decisions.get("questions", {}).get(str(n)),
                "select_instruction": "stem" if choose else "inferred_from_key" if len(q["answer_labels"]) > 1 else None,
                "mapping_provenance": m["mapping_provenance"],
                "mapping_review_decision": m["review_decision"],
            },
            "issues": q["issues"],
            "extraction_confidence": x["extraction_confidence"],
            "content_hash": content_hash(q["stem"], q["options"]),
            "stem_hash": stem_hash(q["stem"]),
            "legacy_status": q["legacy_status"],
            "legacy_hits": q["legacy_hits"],
            "classification": {
                "status": m["status"],
                "primary_objective": m["primary_objective_code"],
                "secondary_objectives": m["secondary_objective_codes"],
                "topic": m["topic"],
                "subtopic": m["subtopic"],
                "concepts": m["concepts"],
                "matched_terms": m["concept_terms"],
                "alignment": m["alignment_score"],
                "alignment_band": m["alignment_band"],
                "confidence": m["confidence"],
                "confidence_value": m["confidence_value"],
                "explanation": m["rationale"],
                "evidence": m["guide_evidence"],
                "provenance": m["mapping_provenance"],
                "review_decision": m["review_decision"],
                "needs_review": not mapped or m["confidence"] == "low",
            },
        })

    pairs = [
        {k: p[k] for k in ("a", "b", "stage", "score", "stem_ratio", "option_sim", "cosine", "number_mismatch", "answers_agree", "decision", "reason")}
        for p in dups["pairs"]
    ]

    by_ver = Counter(expected_verification(s) for s in sources)
    cls = [s["classification"] for s in sources]
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "certification": CERTIFICATION["slug"],
        "sources": {
            "pdf": {
                "name": SOURCE_NAME,
                "file": BANK_PDF.name,
                "original_file_name": BANK_PDF_ORIGINAL_NAME,
                "sha256": validation["sha256"],
                "pages": validation["pages"],
                "pdf_metadata": validation["pdf_metadata"],
                "publisher_stated": validation["publisher_stated"],
                "declared_count": validation["declared_count"],
                "extracted": len(sources),
                "failed": EXPECTED_QUESTIONS - len(sources),
                "missing_question_numbers": validation["missing_question_numbers"],
                "missing_answer": sum(1 for s in sources if not s["answer_primary"]),
                "missing_options": sum(1 for s in sources if len(s["options"]) < 2),
                "with_images": sum(1 for s in sources if s["images"]),
                "exhibits": sum(len(s["images"]) for s in sources),
                "multi_select": sum(1 for s in sources if s["multi_select"]),
                "explanations": sum(1 for s in sources if s["explanation"]),
            },
            "guide": {
                "file": guide["original_file_name"],
                "title": guide["guide_title"],
                "effective_date": guide["effective_date"],
                "date_note": guide["date_note"],
                "domains": len(guide["domains"]),
                "objectives": sum(len(d["objectives"]) for d in guide["domains"]),
                "considerations": sum(len(o["considerations"]) for d in guide["domains"] for o in d["objectives"]),
                "weights": {str(d["number"]): d["weight_percent"] for d in guide["domains"]},
                "weights_sum": guide["weights_sum_percent"],
            },
        },
        "answers": {
            "expected_verification": dict(by_ver),
            "corrections": sum(1 for s in sources if s["raw"]["corrections"]),
            "sibling_copy_corrections": sorted(s["source_qnum"] for s in sources for c in s["raw"]["correction_details"] if c.get("evidence_basis") == "sibling_copy"),
            "presentation_corrections": sorted(s["source_qnum"] for s in sources if s["raw"]["presentation_corrections"]),
            "contested_questions": sorted(s["source_qnum"] for s in sources if expected_verification(s) == "contested"),
            "select_instruction_inferred": sorted(s["source_qnum"] for s in sources if s["raw"]["select_instruction"] == "inferred_from_key"),
            "explanation_agreement": dict(Counter(s["raw"]["explanation_claim"]["agreement"] for s in sources)),
        },
        "dedup": {
            "pairs_total": len(pairs),
            "pending_review_pairs": sum(1 for p in pairs if p["decision"] == "pending"),
            "auto_confirmed_pairs": 0,
            "by_stage": dict(Counter(p["stage"] for p in pairs)),
            "answers_differ": sum(1 for p in pairs if not p["answers_agree"]),
            "questions_in_pairs": len({k for p in pairs for k in (p["a"], p["b"])}),
            "note": "All candidate pairs are pending review; every source question stays a separate learner-facing question.",
        },
        "classification": {
            "mapped": sum(1 for c in cls if c["status"] == "mapped"),
            "unmapped": sum(1 for c in cls if c["status"] != "mapped"),
            "low_confidence": sum(1 for c in cls if c["confidence"] == "low"),
            "by_objective": dict(sorted(Counter(c["primary_objective"] or "unmapped" for c in cls).items())),
            "by_domain": dict(sorted(Counter(str(c["primary_objective"]).split(".")[0] for c in cls).items())),
            "alignment_bands": dict(Counter(c["alignment_band"] for c in cls)),
            "provenance": dict(Counter(c["provenance"] for c in cls)),
            "review_decisions": {str(s["source_qnum"]): s["classification"]["review_decision"] for s in sources if s["classification"]["review_decision"]},
            "reviewer": review["reviewer"],
            "concepts_without_questions": sorted({c["id"] for c in concepts} - {cid for c in cls for cid in c["concepts"]}),
        },
        "legacy": dict(Counter(s["legacy_status"] for s in sources)),
    }

    bank = {
        "generated_at": report["generated_at"],
        "certification": CERTIFICATION,
        "version": VERSION,
        "sources_meta": [{"id": SOURCE_ID, "name": SOURCE_NAME, "kind": "pdf", "file_name": BANK_PDF.name, "declared_count": validation["declared_count"], "extracted_count": len(sources)}],
        "taxonomy": taxonomy,
        "concepts": [{k: c[k] for k in ("id", "domain", "objective", "category", "name", "description", "priority", "guideStatus", "keywords")} | {"secondaryObjectives": []} for c in concepts],
        "legacy_rules": legacy_rules,
        "sources": sources,
        "duplicate_pairs": pairs,
        "report": report,
    }
    return bank


def validate(bank):
    errs = []
    dom = bank["taxonomy"]["domains"]
    objectives = {o["code"]: d["number"] for d in dom for o in d["objectives"]}
    concept_ids = {c["id"] for c in bank["concepts"]}
    if [d["number"] for d in dom] != [1, 2, 3, 4, 5]:
        errs.append("guide must have sections 1-5")
    if [d["weight_percent"] for d in dom] != [22, 25, 20, 15, 18] or sum(d["weight_percent"] for d in dom) != 100:
        errs.append("guide weights must be 22/25/20/15/18")
    if len(objectives) != 19:
        errs.append(f"expected 19 objectives, got {len(objectives)}")
    for c in bank["concepts"]:
        if c["objective"] not in objectives or objectives[c["objective"]] != c["domain"]:
            errs.append(f"concept {c['id']}: objective {c['objective']} not in domain {c['domain']}")
        if not c["keywords"]:
            errs.append(f"concept {c['id']}: no keywords")
    if len(concept_ids) != len(bank["concepts"]):
        errs.append("duplicate concept ids")

    src = bank["sources"]
    if [s["source_qnum"] for s in src] != list(range(1, EXPECTED_QUESTIONS + 1)):
        errs.append("source questions must be exactly 1..469")
    if len({s["source_key"] for s in src}) != len(src):
        errs.append("source keys must be unique")
    for s in src:
        q = f"Q{s['source_qnum']}"
        labels = [o["label"] for o in s["options"]]
        if len(s["options"]) < 2 or len(set(labels)) != len(labels) or any(not o["text"].strip() for o in s["options"]):
            errs.append(f"{q}: options must be at least two, uniquely labelled and non-empty")
        if not s["stem"].strip():
            errs.append(f"{q}: empty stem")
        if not s["answer_primary"] or not set(s["answer_primary"]) <= set(labels):
            errs.append(f"{q}: answer {s['answer_primary']} not among options {labels}")
        keys = [c for c in s["claims"] if c["kind"] in KEY_KINDS]
        if len(keys) != 1 or keys[0]["labels"] != s["answer_primary"]:
            errs.append(f"{q}: exactly one pdf_key claim matching the printed answer is required")
        for c in s["claims"]:
            if c["kind"] not in KEY_KINDS | DISSENT_KINDS or not set(c["labels"]) <= set(labels):
                errs.append(f"{q}: claim {c['kind']} {c['labels']} is invalid")
        n_img = len(s["images"])
        texts = [s["stem"], s["explanation"] or "", *[o["text"] for o in s["options"]]]
        used = sorted({int(i) for t in texts for i in IMG_RE.findall(t)})
        if used != list(range(n_img)):
            errs.append(f"{q}: image placeholders {used} do not match {n_img} image(s)")
        for img in s["images"]:
            if not img["local"].startswith("/question-assets/pde/") or not (ASSETS / img["local"].rsplit("/", 1)[1]).is_file():
                errs.append(f"{q}: image {img['local']} missing")
        c = s["classification"]
        if c["status"] != "mapped" or c["primary_objective"] not in objectives:
            errs.append(f"{q}: not mapped to a guide objective")
        if any(o not in objectives or o == c["primary_objective"] for o in c["secondary_objectives"]):
            errs.append(f"{q}: invalid secondary objectives {c['secondary_objectives']}")
        if not c["concepts"] or any(cid not in concept_ids for cid in c["concepts"]):
            errs.append(f"{q}: concepts {c['concepts']} invalid")
        if not c["explanation"] or not c["evidence"]:
            errs.append(f"{q}: mapping rationale and guide evidence are required")
        if s["discussion"]:
            errs.append(f"{q}: PDE has no community discussion")
    keys = {s["source_key"] for s in src}
    for p in bank["duplicate_pairs"]:
        if p["a"] not in keys or p["b"] not in keys or p["a"] == p["b"]:
            errs.append(f"duplicate pair {p['a']}|{p['b']}: unknown keys")
        if p["decision"] != "pending":
            errs.append(f"duplicate pair {p['a']}|{p['b']}: must stay pending")
    if len({(p["a"], p["b"]) for p in bank["duplicate_pairs"]}) != len(bank["duplicate_pairs"]):
        errs.append("duplicate pairs repeat")
    errs += validate_review_decisions(bank)
    return errs


def validate_review_decisions(bank):
    """The approved human-review state (pde_human_review_packet.md) must survive every regeneration."""
    errs = []
    src = {s["source_qnum"]: s for s in bank["sources"]}
    by_key = {s["source_key"]: s for s in bank["sources"]}
    objectives = {o["code"]: d["number"] for d in bank["taxonomy"]["domains"] for o in d["objectives"]}

    contested = {q for q, s in src.items() if expected_verification(s) == "contested"}
    approved = {q for q, s in src.items() if s["raw"]["answer_decision"]}
    if contested != approved or len(contested) != 17:
        errs.append(f"contested {sorted(contested)} must equal the 17 approved contested decisions {sorted(approved)}")
    for q in contested:
        if src[q]["claims"][0]["kind"] != "pdf_key":
            errs.append(f"Q{q}: the printed key claim must stay first and unchanged")
    q231 = src[231]
    if q231["answer_primary"] != ["C"] or not q231["claims"][0].get("incomplete") or not any(c["kind"] == "explanation_key" and c["labels"] == ["C", "D"] for c in q231["claims"]):
        errs.append("Q231: printed key C (incomplete) and the explanation's C, D must both be kept")
    q224 = src[224]
    if q224["raw"]["answer_raw"] != "G" or q224["answer_primary"] != ["C"]:
        errs.append("Q224: printed key G must stay in raw.answer_raw and the normalised key must be C")

    for q, partner in ((340, 454), (454, 340), (342, 455), (455, 342), (340, 442), (342, 453)):
        if not any(c["kind"] == "duplicate_key" and c.get("duplicate_of") == partner for c in src[q]["claims"]):
            errs.append(f"Q{q}: missing duplicate_key claim from Q{partner}")
    for s in bank["sources"]:
        for c in s["claims"]:
            if c["kind"] == "duplicate_key" and c.get("partner_printed_labels") != src[c["duplicate_of"]]["answer_primary"]:
                errs.append(f"Q{s['source_qnum']}: duplicate_key from Q{c['duplicate_of']} must record the partner's printed key")
    for p in bank["duplicate_pairs"]:
        if not p["answers_agree"] and expected_verification(by_key[p["a"]]) != "contested":
            errs.append(f"{p['a']}: conflicting duplicate must stay contested")

    details = [c for s in bank["sources"] for c in s["raw"]["correction_details"]]
    if len(details) != EXPECTED_CORRECTIONS or any(not (("original" in c and "corrected" in c) or c.get("replacements")) for c in details):
        errs.append(f"expected {EXPECTED_CORRECTIONS} corrections, each with original and corrected text")
    sib = sorted(s["source_qnum"] for s in bank["sources"] for c in s["raw"]["correction_details"] if c.get("evidence_basis") == "sibling_copy")
    if sib != [340, 428, 430, 439, 453, 454, 455, 464]:
        errs.append(f"sibling-copy corrections are {sib}, expected Q340, Q428, Q430, Q439, Q453, Q454, Q455, Q464")
    if any(c.get("independently_verified") is not False for c in details if c.get("evidence_basis") == "sibling_copy"):
        errs.append("sibling-copy corrections must not be marked independently verified")
    q444 = src[444]
    if not q444["raw"].get("explanation_original") or "❌Option A" not in q444["raw"]["explanation_original"] or "✅Option A" not in q444["explanation"]:
        errs.append("Q444: the marker correction must keep the original explanation in raw.explanation_original")
    for s in bank["sources"]:
        if s["raw"].get("explanation_original") and not s["raw"]["presentation_corrections"]:
            errs.append(f"Q{s['source_qnum']}: explanation changed without a presentation correction")
    if sum(len(s["images"]) for s in bank["sources"]) != EXPECTED_EXHIBITS:
        errs.append(f"expected {EXPECTED_EXHIBITS} exhibits")
    if sum(1 for s in bank["sources"] if s["explanation"]) != len(bank["sources"]):
        errs.append("every question must keep its source explanation")

    for s in bank["sources"]:
        c = s["classification"]
        q = s["source_qnum"]
        if c["provenance"] not in PROVENANCE:
            errs.append(f"Q{q}: provenance '{c['provenance']}' is not one of {sorted(PROVENANCE)}")
        decision = c["review_decision"]
        if c["confidence"] == "low":
            if not decision or not c["needs_review"]:
                errs.append(f"Q{q}: a low-confidence mapping needs an approved review decision and must stay flagged")
            elif decision["final"].rsplit(".", 1)[0] != c["primary_objective"]:
                errs.append(f"Q{q}: review decision {decision['final']} not applied")
        elif decision:
            errs.append(f"Q{q}: review decision on a {c['confidence']}-confidence mapping")
        if s["raw"]["mapping_provenance"] != c["provenance"]:
            errs.append(f"Q{q}: raw and classification provenance differ")
        if c["primary_objective"] not in objectives:
            errs.append(f"Q{q}: primary objective {c['primary_objective']} unknown")
    if sum(1 for s in bank["sources"] if s["classification"]["confidence"] == "low") != EXPECTED_LOW_CONFIDENCE:
        errs.append(f"expected {EXPECTED_LOW_CONFIDENCE} low-confidence mappings")
    return errs


def main():
    bank = build()
    errs = validate(bank)
    if errs:
        print("pde_bank.json NOT written; validation failed:", *errs, sep="\n  ", file=sys.stderr)
        return 1
    write_json(BANK_JSON, bank, indent=None)
    r = bank["report"]
    print(
        f"pde_bank.json: {len(bank['sources'])} questions, {len(bank['concepts'])} concepts, {len(bank['duplicate_pairs'])} pending duplicate pairs; "
        f"verification {r['answers']['expected_verification']}; domains {r['classification']['by_domain']}; "
        f"concepts without questions {len(r['classification']['concepts_without_questions'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
