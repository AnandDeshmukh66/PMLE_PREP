"""Shared paths and text helpers for the local PDE pipeline (scripts/pde/*.py). No network access, no external services."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PDE = ROOT / "data" / "pde"
RAW = PDE / "raw"
NORM = PDE / "normalized"
MAPPED = PDE / "mapped"
PROC = PDE / "processed"
REPORTS = PDE / "reports"
ASSETS = ROOT / "public" / "question-assets" / "pde"

GUIDE_PDF = ROOT / "data" / "raw" / "guide" / "pde_exam_guide.pdf"
BANK_PDF = ROOT / "data" / "raw" / "pdf" / "professional-data-engineer.pdf"
BANK_PDF_ORIGINAL_NAME = "professional-data-engineer (1).pdf"

GUIDE_JSON = NORM / "pde_exam_guide.json"
QUESTIONS_JSONL = NORM / "pde_questions.jsonl"
OVERRIDES_JSON = NORM / "pde_manual_overrides.json"
AUDIT_JSON = NORM / "pde_answer_audit.json"
DUPLICATES_JSON = NORM / "pde_duplicate_candidates.json"
CONCEPTS_JSON = NORM / "pde_theory_concepts.json"
LEGACY_JSON = NORM / "pde_legacy_rules.json"
REVIEW_JSON = MAPPED / "pde_semantic_review.json"
MAPPINGS_JSONL = MAPPED / "pde_domain_mappings.jsonl"
CANDIDATES_JSONL = MAPPED / "pde_mapping_candidates.jsonl"
BANK_JSON = PROC / "pde_bank.json"

EXPECTED_QUESTIONS = 469


def nfkc(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("\u200b", "").replace("\u00a0", " ")
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return s


def norm_text(s: str) -> str:
    """Lowercase alphanumeric form used for hashing and similarity (not for display)."""
    s = nfkc(s).lower()
    s = re.sub(r"\[\[img:\d+\]\]", " ", s)
    s = re.sub(r"[^a-z0-9%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sha(s: str) -> str:
    return hashlib.sha1(s.encode("utf8")).hexdigest()


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_json(p: Path, obj, indent=1):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=indent, ensure_ascii=False) + "\n", encoding="utf8")


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf8"))


def read_jsonl(p: Path):
    return [json.loads(line) for line in p.read_text(encoding="utf8").splitlines() if line.strip()]


def write_jsonl(p: Path, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8")


def content_hash(stem: str, options) -> str:
    return sha(norm_text(stem) + "||" + "|".join(f"{o['label']}:{norm_text(o['text'])}" for o in options))


def stem_hash(stem: str) -> str:
    return sha(norm_text(stem))
