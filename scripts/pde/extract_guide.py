"""Extract the official Professional Data Engineer exam guide (local PDF, PyMuPDF only).

    ../.venv/bin/python scripts/pde/extract_guide.py

Reads data/raw/guide/pde_exam_guide.pdf and writes
  data/pde/raw/pde_exam_guide.txt          verbatim page text
  data/pde/normalized/pde_exam_guide.json  5 sections, 19 objectives, considerations (nested bullets kept)

The guide states no effective date; none is invented. Exits non-zero if the structure is not the expected one.
"""

import re
import sys

import pymupdf

from common import GUIDE_JSON, GUIDE_PDF, RAW, nfkc, sha256_file, write_json

SECTION_RE = re.compile(r"^Section\s+(\d+):\s*(.+?)\s*\(~\s*(\d+)%\s*of the exam\)\s*$")
OBJECTIVE_RE = re.compile(r"^(\d+\.\d+)\s+(.+?)\.?\s*Considerations include:\s*$")
BULLET = "\u25cf"
SUB_BULLET = "\u25cb"


def page_lines(doc):
    for page in doc:
        for line in page.get_text("text").splitlines():
            yield page.number + 1, nfkc(line).rstrip()


def parse(doc):
    sections, cur_sec, cur_obj, cur_bullet = [], None, None, None
    intro = []
    for pno, raw in page_lines(doc):
        line = raw.strip()
        if not line or re.fullmatch(r"\d+", line):
            continue
        m = SECTION_RE.match(line)
        if m:
            cur_sec = {"number": int(m.group(1)), "title": m.group(2).strip(), "weight_percent": int(m.group(3)), "page": pno, "objectives": []}
            sections.append(cur_sec)
            cur_obj = cur_bullet = None
            continue
        m = OBJECTIVE_RE.match(line)
        if m:
            if cur_sec is None:
                raise SystemExit(f"Objective {m.group(1)} before any section")
            cur_obj = {"code": m.group(1), "title": m.group(2).strip().rstrip(".") + ".", "page": pno, "items": []}
            cur_sec["objectives"].append(cur_obj)
            cur_bullet = None
            continue
        if cur_obj is None:
            if cur_sec is None:
                intro.append(line)
            continue
        if line.startswith(BULLET):
            cur_bullet = {"text": line.lstrip(BULLET).strip(), "children": []}
            cur_obj["items"].append(cur_bullet)
        elif line.startswith(SUB_BULLET):
            if cur_bullet is None:
                raise SystemExit(f"Sub-bullet without a parent in {cur_obj['code']}: {line}")
            cur_bullet["children"].append(line.lstrip(SUB_BULLET).strip())
        elif cur_bullet is not None:
            # wrapped continuation of the previous bullet or sub-bullet
            if cur_bullet["children"]:
                cur_bullet["children"][-1] += " " + line
            else:
                cur_bullet["text"] += " " + line
    return intro, sections


def flatten(item):
    """Consideration string stored in ExamObjective.considerations; nested sub-bullets stay with their parent."""
    if not item["children"]:
        return item["text"]
    return f"{item['text']}: " + "; ".join(item["children"])


def main():
    doc = pymupdf.open(GUIDE_PDF)
    RAW.mkdir(parents=True, exist_ok=True)
    text = "\n".join(f"===== page {p.number + 1}\n{p.get_text('text')}" for p in doc)
    (RAW / "pde_exam_guide.txt").write_text(text, encoding="utf8")
    intro, sections = parse(doc)

    problems = []
    if [s["number"] for s in sections] != [1, 2, 3, 4, 5]:
        problems.append(f"sections {[s['number'] for s in sections]}")
    codes = [o["code"] for s in sections for o in s["objectives"]]
    expected = ["1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "3.1", "3.2", "3.3", "3.4", "4.1", "4.2", "4.3", "5.1", "5.2", "5.3", "5.4", "5.5"]
    if codes != expected:
        problems.append(f"objectives {codes}")
    weight_sum = sum(s["weight_percent"] for s in sections)
    if weight_sum != 100:
        problems.append(f"weights sum {weight_sum}")
    for s in sections:
        for o in s["objectives"]:
            if not o["items"]:
                problems.append(f"{o['code']} has no considerations")
            if not o["code"].startswith(f"{s['number']}."):
                problems.append(f"{o['code']} under section {s['number']}")
    if problems:
        raise SystemExit("Guide structure check failed: " + "; ".join(problems))

    meta = doc.metadata or {}
    out = {
        "title": "Professional Data Engineer Certification exam guide",
        "guide_title": "Official Professional Data Engineer Certification Exam Guide",
        "file": GUIDE_PDF.name,
        "original_file_name": "professional_data_engineer_exam_guide_english.pdf",
        "sha256": sha256_file(GUIDE_PDF),
        "pages": doc.page_count,
        "pdf_metadata_title": meta.get("title") or None,
        "pdf_creation_date": meta.get("creationDate") or None,
        "effective_date": None,
        "date_note": "The guide document states no publication or effective date and its PDF metadata carries no creation date. The internal version label '2026' is an organisational label only.",
        "intro": " ".join(intro[2:]) if len(intro) > 2 else " ".join(intro),
        "weights_sum_percent": weight_sum,
        "weights_note": "Official weights are approximate (~) and sum to 100%. They are stored exactly as published.",
        "domains": [
            {
                "number": s["number"],
                "title": s["title"],
                "weight_percent": s["weight_percent"],
                "page": s["page"],
                "objectives": [
                    {"code": o["code"], "title": o["title"], "page": o["page"], "considerations": [flatten(i) for i in o["items"]], "structured": o["items"]}
                    for o in s["objectives"]
                ],
            }
            for s in sections
        ],
    }
    write_json(GUIDE_JSON, out)
    n_cons = sum(len(o["considerations"]) for d in out["domains"] for o in d["objectives"])
    print(f"guide: {len(sections)} sections, {len(codes)} objectives, {n_cons} considerations, weights {[s['weight_percent'] for s in sections]} (sum {weight_sum})")


if __name__ == "__main__":
    sys.exit(main())
