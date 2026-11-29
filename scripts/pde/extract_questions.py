"""Extract the 469 questions of the third-party (CertyIQ) PDE question bank PDF, locally with PyMuPDF.

    ../.venv/bin/python scripts/pde/extract_questions.py

Reads data/raw/pdf/professional-data-engineer.pdf and writes
  data/pde/raw/pde_questions_raw.jsonl          verbatim text of every question region (provenance)
  data/pde/normalized/pde_questions.jsonl       parsed stem / options / printed answer / explanation / exhibits
  public/question-assets/pde/*.png              the 17 genuine exhibit images
  data/pde/reports/extraction_validation.json   completeness and anomaly checks

Layout facts this relies on (verified against the PDF):
  * text streams are not in reading order: "Question: N" headers are emitted last on a page, so blocks are sorted
    by their position (y0, x0);
  * Q1-Q205 print options as "A. text", Q206-Q469 as "A.text";
  * every page carries full-width decorative card backgrounds (intrinsic width 557 or 535 px spanning the card)
    and tiny glyph images; only the remaining 17 images are exhibits;
  * extraction is a text layer, never OCR, so confidence is 1.0 unless a structural check fails.
Nothing is repaired here: anomalies are recorded as issues and handled by scripts/pde/audit_answers.py through the
auditable data/pde/normalized/pde_manual_overrides.json.
"""

import re
import sys

import pymupdf

from common import ASSETS, BANK_PDF, BANK_PDF_ORIGINAL_NAME, EXPECTED_QUESTIONS, NORM, QUESTIONS_JSONL, RAW, REPORTS, nfkc, sha256_file, write_json, write_jsonl

HEADER_RE = re.compile(r"^Question:\s*(\d+)\s*$")
OPTION_RE = re.compile(r"^([A-H])\.\s*(.*)$", re.S)
ANSWER_RE = re.compile(r"^Answer:\s*(.*)$")
EXPL_RE = re.compile(r"^Explanation:\s*(.*)$", re.S)
EXPECTED_EXHIBITS = 17
FIRST_QUESTION_PAGE = 4


def is_decorative(info) -> bool:
    w, h = info["width"], info["height"]
    x0, _, x1, _ = info["bbox"]
    # glyph-sized decorations (2-9 px); a thin exhibit such as Q53's one-line query (294x28) is kept
    if max(w, h) < 30:
        return True
    # card backgrounds: fixed intrinsic widths, drawn across the whole card
    return w in (557, 535) and (x1 - x0) >= 530


CODE_RE = re.compile(r"[={}]|;\s*$|^\s*(def|import|return|gcloud|bq|gsutil) |^\s*(SELECT|WITH|FROM|WHERE|GROUP BY|ORDER BY)\b")


def is_continuation(prev: str, nxt: str) -> bool:
    """A prose line that ends mid-sentence followed by one starting in lowercase is a soft wrap (code excluded)."""
    if CODE_RE.search(prev) or CODE_RE.search(nxt):
        return False
    return bool(re.search(r"[A-Za-z0-9,'\"]$", prev.rstrip())) and bool(re.match(r"^[a-z(]", nxt))


def block_text(block, right_edge: float) -> str:
    """Joins a text block's lines: wrapped lines with a space (or nothing after '-' / '/'), short lines keep their break."""
    lines = []
    for ln in block["lines"]:
        t = nfkc("".join(sp["text"] for sp in ln["spans"])).rstrip()
        if t.strip():
            x0, x1 = ln["bbox"][0], ln["bbox"][2]
            lines.append((t, x1, (x1 - x0) / max(1, len(t))))
    out = ""
    for i, (t, x1, cw) in enumerate(lines):
        if i == 0:
            out = t.strip()
            continue
        prev, prev_x1, prev_cw = lines[i - 1]
        # the line was wrapped if the next line's first word would not have fitted after it
        first_word = len(t.strip().split(" ")[0]) + 1
        starts_item = re.match(r"^([-•●○]|\d+\.\s|[A-H]\.)", t.strip())
        fits = prev_x1 + first_word * prev_cw >= right_edge - 8
        wrapped = not starts_item and (fits or (is_continuation(prev, t.strip())))
        if wrapped and (prev.endswith("-") or prev.endswith("/")) and not prev.endswith(" -"):
            out += t.strip()
        elif wrapped:
            out += " " + t.strip()
        else:
            out += "\n" + t.strip()
    return out


def raw_block_text(block) -> str:
    return "\n".join(nfkc("".join(sp["text"] for sp in ln["spans"])) for ln in block["lines"])


def page_items(doc):
    """Text blocks and exhibit images of all question pages, in reading order."""
    for page in doc:
        pno = page.number + 1
        if pno < FIRST_QUESTION_PAGE or pno == doc.page_count:
            continue
        d = page.get_text("dict")
        blocks = [b for b in d["blocks"] if b["type"] == 0 and any(sp["text"].strip() for ln in b["lines"] for sp in ln["spans"])]
        right = max((ln["bbox"][2] for b in blocks for ln in b["lines"]), default=560)
        items = [{"kind": "text", "page": pno, "y": b["bbox"][1], "x": b["bbox"][0], "text": block_text(b, right), "raw": raw_block_text(b), "ends_full": b["lines"][-1]["bbox"][2] >= right - 25} for b in blocks]
        for info in page.get_image_info(xrefs=True):
            if is_decorative(info):
                continue
            items.append({"kind": "image", "page": pno, "y": info["bbox"][1], "x": info["bbox"][0], "xref": info["xref"], "bbox": [round(v, 1) for v in info["bbox"]], "width": info["width"], "height": info["height"]})
        items.sort(key=lambda it: (round(it["y"], 1), it["x"]))
        yield from items


def split_questions(items):
    current = None
    for it in items:
        if it["kind"] == "text":
            first, _, rest = it["text"].partition("\n")
            m = HEADER_RE.match(first.strip())
            if m:
                if current:
                    yield current
                current = {"qnum": int(m.group(1)), "page": it["page"], "items": []}
                rest_lines = [ln for ln in rest.split("\n") if ln.strip() and ln.strip() != "CertyIQ"]
                if rest_lines:
                    current["items"].append({**it, "text": "\n".join(rest_lines)})
                continue
        if current is None:
            continue
        current["items"].append(it)
    if current:
        yield current


def save_exhibit(doc, qnum, region, index, it):
    pix = pymupdf.Pixmap(doc, it["xref"])
    if pix.alpha or (pix.colorspace and pix.colorspace.n != 3):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    name = f"pde-q{qnum:03d}-{index}.png"
    ASSETS.mkdir(parents=True, exist_ok=True)
    pix.save(str(ASSETS / name))
    return {
        "remote": f"pdf:{BANK_PDF.name}#page={it['page']}",
        "local": f"/question-assets/pde/{name}",
        "page": it["page"],
        "bbox": it["bbox"],
        "width": it["width"],
        "height": it["height"],
        "region": region,
        "sha256": sha256_file(ASSETS / name),
    }


def join_parts(parts):
    """Blocks become lines; a block followed by a lowercase continuation (a sentence wrapped onto the next page or
    into a separate block) is joined with a space instead. Exhibit placeholders always stand on their own line."""
    out = ""
    for text, joinable in parts:
        if not out:
            out = text
        elif joinable is not None and "[[img:" not in out[-12:] and is_continuation(out.split("\n")[-1], text):
            out += " " + text
        else:
            out += "\n" + text
    return out.strip()


def parse_question(doc, q):
    stem_parts, options, answer_raw, expl_parts, images, raw_parts = [], [], None, [], [], []
    state = "stem"
    pages = set()
    prev_full = None
    for it in q["items"]:
        full = prev_full
        prev_full = True if it["kind"] == "text" else None
        pages.add(it["page"])
        if it["kind"] == "image":
            region = {"stem": "stem", "options": "option", "explanation": "explanation"}.get(state, state)
            if state == "answer":
                region = "explanation"
                state = "explanation"
            img = save_exhibit(doc, q["qnum"], region, len(images), it)
            if region == "option" and options:
                img["option"] = options[-1]["label"]
            images.append(img)
            ph = f"[[img:{len(images) - 1}]]"
            raw_parts.append(f"[image page {it['page']} bbox {it['bbox']}]")
            if state == "stem":
                stem_parts.append((ph, None))
            elif state == "options":
                options[-1]["parts"].append((ph, None))
            else:
                expl_parts.append((ph, None))
            continue
        text = it["text"].strip()
        raw_parts.append(it["raw"])
        if state in ("stem", "options"):
            m = ANSWER_RE.match(text)
            if m:
                answer_raw = m.group(1).strip()
                state = "answer"
                continue
            m = OPTION_RE.match(text)
            if m:
                options.append({"label": m.group(1), "parts": [(m.group(2).strip(), None)]})
                state = "options"
                continue
            if state == "stem":
                stem_parts.append((text, full))
            else:
                options[-1]["parts"].append((text, full))
            continue
        m = EXPL_RE.match(text)
        if state == "answer" and m:
            state = "explanation"
            if m.group(1).strip():
                expl_parts.append((m.group(1).strip(), None))
            continue
        if state == "answer":
            # text between the answer and an explanation label
            state = "explanation"
        expl_parts.append((text, full))

    stem = join_parts(stem_parts)
    explanation = join_parts(expl_parts) or None
    options = [{"label": o["label"], "text": join_parts(o["parts"])} for o in options]
    answer_letters = re.sub(r"[^A-Z]", "", (answer_raw or "").upper())
    return {
        "qnum": q["qnum"],
        "page": q["page"],
        "page_end": max(pages) if pages else q["page"],
        "stem": stem,
        "options": options,
        "answer_raw": answer_raw,
        "answer_labels": list(answer_letters),
        "explanation": explanation,
        "images": images,
        "raw_text": "\n".join(raw_parts),
        "extraction_method": "pdf_text",
        "extraction_confidence": 1.0,
    }


CHOOSE_RE = re.compile(r"\(?choose\s+(two|three|four|2|3|4)\.?\)?", re.I)
CHOOSE_N = {"two": 2, "2": 2, "three": 3, "3": 3, "four": 4, "4": 4}
# Phrases that point the reader at a visual ("exhibit" as a verb, or image data as a subject, do not count).
VISUAL_REF_RE = re.compile(r"\b(shown (below|above|in the (graphic|diagram|figure|exhibit|image|table))|(following|this|the) (diagram|graphic|figure|exhibit|screenshot|chart)\b|(see|refer to) the (diagram|graphic|figure|exhibit|table|image)|table below|graphic below|diagram below)", re.I)


def detect_issues(rec):
    issues = []
    labels = [o["label"] for o in rec["options"]]
    expected = [chr(65 + i) for i in range(len(labels))]
    if len(labels) < 2:
        issues.append("missing_options")
    elif len(labels) < 4:
        issues.append("incomplete_options_in_stem")
    if labels and labels != expected:
        issues.append("non_sequential_option_labels")
    if not rec["answer_labels"]:
        issues.append("missing_answer")
    elif any(a not in labels for a in rec["answer_labels"]):
        issues.append("answer_not_in_options")
    if not rec["explanation"]:
        issues.append("empty_explanation")
    elif not re.sub(r"\[\[img:\d+\]\]", "", rec["explanation"]).strip():
        issues.append("explanation_image_only")
    m = CHOOSE_RE.search(rec["stem"])
    if m and len(rec["answer_labels"]) != CHOOSE_N[m.group(1).lower()]:
        issues.append("choose_count_mismatch")
    if len(rec["stem"]) < 40:
        issues.append("short_stem")
    if VISUAL_REF_RE.search(rec["stem"]) and not any(i["region"] == "stem" for i in rec["images"]):
        issues.append("references_visual_without_exhibit")
    return issues


def main():
    doc = pymupdf.open(BANK_PDF)
    meta = doc.metadata or {}
    declared = None
    for pno in range(min(4, doc.page_count)):
        m = re.search(r"Total:\s*(\d+)\s*Questions", doc[pno].get_text())
        if m:
            declared = int(m.group(1))
    for f in ASSETS.glob("pde-q*.png"):
        f.unlink()
    questions = [parse_question(doc, q) for q in split_questions(page_items(doc))]
    for r in questions:
        r["issues"] = detect_issues(r)

    nums = [r["qnum"] for r in questions]
    missing = sorted(set(range(1, EXPECTED_QUESTIONS + 1)) - set(nums))
    dupes = sorted({n for n in nums if nums.count(n) > 1})
    out_of_order = [b for a, b in zip(nums, nums[1:]) if b != a + 1]
    n_images = sum(len(r["images"]) for r in questions)
    option_counts = {}
    for r in questions:
        option_counts[len(r["options"])] = option_counts.get(len(r["options"]), 0) + 1
    issue_counts = {}
    for r in questions:
        for i in r["issues"]:
            issue_counts.setdefault(i, []).append(r["qnum"])

    write_jsonl(RAW / "pde_questions_raw.jsonl", [{"qnum": r["qnum"], "page": r["page"], "page_end": r["page_end"], "raw_text": r["raw_text"]} for r in questions])
    write_jsonl(QUESTIONS_JSONL, questions)

    gates = {
        "declared_count_is_469": declared == EXPECTED_QUESTIONS,
        "extracted_count_is_469": len(questions) == EXPECTED_QUESTIONS,
        "no_missing_numbers": not missing,
        "no_duplicate_numbers": not dupes,
        "sequential_order": not out_of_order,
        "exhibits_is_17": n_images == EXPECTED_EXHIBITS,
        "every_question_has_stem": all(r["stem"] for r in questions),
        "every_question_has_printed_answer": all(r["answer_labels"] for r in questions),
    }
    report = {
        "file": BANK_PDF.name,
        "original_file_name": BANK_PDF_ORIGINAL_NAME,
        "sha256": sha256_file(BANK_PDF),
        "pages": doc.page_count,
        "pdf_metadata": {"creator": meta.get("creator"), "producer": meta.get("producer"), "creation_date": meta.get("creationDate"), "mod_date": meta.get("modDate")},
        "publisher_stated": "CertyIQ (third-party; not affiliated with or endorsed by Google)",
        "declared_count": declared,
        "extracted": len(questions),
        "missing_question_numbers": missing,
        "duplicate_question_numbers": dupes,
        "out_of_order_after": out_of_order,
        "option_count_distribution": dict(sorted(option_counts.items())),
        "multi_select": sum(1 for r in questions if len(r["answer_labels"]) > 1),
        "with_images": sum(1 for r in questions if r["images"]),
        "exhibits": n_images,
        "exhibits_by_region": {k: sum(1 for r in questions for i in r["images"] if i["region"] == k) for k in ("stem", "option", "explanation")},
        "exhibit_questions": [{"qnum": r["qnum"], "regions": [i["region"] + (f":{i['option']}" if i.get("option") else "") for i in r["images"]]} for r in questions if r["images"]],
        "explanations": sum(1 for r in questions if r["explanation"]),
        "issues": {k: v for k, v in sorted(issue_counts.items())},
        "extraction_method": "PyMuPDF text layer (no OCR), blocks sorted by position",
        "gates": gates,
        "passed": all(gates.values()),
    }
    write_json(REPORTS / "extraction_validation.json", report)
    print(f"extracted {len(questions)}/{declared} questions, {n_images} exhibits, options {report['option_count_distribution']}, issues { {k: len(v) for k, v in issue_counts.items()} }")
    if not report["passed"]:
        print("FAILED gates:", [k for k, v in gates.items() if not v], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    NORM.mkdir(parents=True, exist_ok=True)
    sys.exit(main())
