# PDE integration — pre-production verification report

- Status: **Awaiting explicit approval** for the production steps in section 7. Production Neon has not been read from or written to during implementation.
- Plan: [professional-data-engineer-integration-plan.md](professional-data-engineer-integration-plan.md) (phases 1–5 done locally; phases 6–7 need approval)
- Date: 2026-11-26; updated 2026-11-28 after the approved human-review decisions were implemented ([professional-data-engineer-human-review-implementation.md](professional-data-engineer-human-review-implementation.md))

## 1. Summary

The Professional Data Engineer (PDE) question bank is extracted, audited, mapped and packaged as `data/pde/processed/pde_bank.json`. It was imported as a **draft** and then published, through the guarded publisher, into local SQLite and PGlite test databases only. PMLE's content fingerprint and row counts were identical before and after every import and publish. All automated checks pass. The same steps in production need your approval.

## 2. Content

| Item | Result |
|---|---|
| Source questions (CertyIQ PDF, third-party, unverified) | 469 of 469 extracted; Q1–Q469 contiguous; no missing options or answers |
| Learner-facing questions | 469 active `CanonicalQuestion`s, one per source question (no merges) |
| Exhibits | 17 images on 11 questions, in `public/question-assets/pde/`, served only through `/api/exhibit` |
| Multi-select questions | 31 |
| Explanations | 469 source-provided explanations; no community discussion |
| Exam guide | 5 domains, 19 objectives, 67 considerations; weights 22 / 25 / 20 / 15 / 18 (sum 100) |
| Theory concepts | 67 (one per official consideration); 4 have no linked question: `pde-1.2-2`, `pde-1.3-1`, `pde-3.3-3`, `pde-4.3-3` |
| Questions per domain | 96 / 115 / 99 / 89 / 70; Blueprint Distribution Alignment 94.9 |
| Verification | 452 `source_key` (labelled "Source key (unverified)"), 17 `contested` (provisional feedback, never graded) |
| Text corrections | 20, approved by a human reviewer, all in `data/pde/normalized/pde_manual_overrides.json`; original and corrected text are kept in each occurrence's `rawJson`. 8 rely on sibling duplicate copies and are not independently verified |
| Duplicate candidates | 38 pairs (21 exact, 17 fuzzy), all `pending`; none merged |
| Legacy tagging | 371 current, 36 renamed service, 38 renamed terminology, 9 deprecated feature, 15 possibly outdated |

Dates: the question-bank PDF metadata is dated 2026-09-23 (compilation date). The official guide states no effective date, so the version label `2026` is an organisational label only. The guide title shown is "Official Professional Data Engineer Certification Exam Guide".

**Mapping:** 469 of 469 questions are mapped, 0 unresolved. 228 have provenance `ai_semantic_review` and 241 `ai_targeted_review` (renamed on 2026-11-28 from `semantically_reviewed` and `manually_verified`, because every pass was AI-assisted review in Cursor, not human verification). Confidence is high for 331, medium for 114 and low for 24; the 24 low-confidence questions stay flagged in the review queue. A human reviewer decided all 24 (19 kept, 5 changed to objective 2.2); the decisions are in `data/pde/mapped/pde_mapping_decisions.tsv`. The other 445 mappings are AI-reviewed only. The Pass 4 stratified audit of 30 high-confidence mappings agreed on 29; the one disagreement (Q231) was corrected. Details: `data/pde/reports/pde_mapping_report.md` and `pde_answer_verification_report.md`.

**Contested questions (17):** Q231, Q245, Q320, Q328, Q338, Q340, Q342, Q413, Q418, Q438, Q442, Q444, Q449, Q453, Q454, Q455, Q460. Reasons are one of:
- the source's own explanation argues for another option;
- the same question appears again with a different key;
- an answer-audit flag;
- an incomplete key for a multi-select question.

A human reviewer confirmed that all 17 stay contested with provisional feedback only (`answer_decisions` in the overrides file).

**Open review items after import (none at `error` level, 143 in total):**

| Review item | Count |
|---|---|
| duplicate_pending | 38 |
| classification_low_confidence | 24 |
| legacy_needs_verification | 24 |
| answer_contested | 17 |
| inconsistent_duplicate_key | 14 |
| pdf_text_corrected (embedded PDF text extraction errors; formerly `ocr_text_corrected`) | 13 |
| source_typo_corrected | 5 |
| explanation_contradicts_key | 2 |
| answer_audit_flag | 1 |
| choose_count_mismatch | 1 |
| explanation_image_only | 1 |
| explanation_marker_corrected (Q444) | 1 |
| option_label_corrected | 1 |
| options_restored_from_explanation | 1 |

## 3. PMLE baseline (local copy of `data/pmle.db`)

Status `published`; stored fingerprint equals the recomputed fingerprint `2e6820de584b965d80ccd92b367c2a99216c9541c4388de005b10859bbd1174d`.

| Table | Count |
|---|---|
| Questions | 339 |
| Occurrences | 677 |
| Claims | 1029 |
| Explanations | 964 |
| Domains | 6 |
| Objectives | 14 |
| Concepts | 149 |
| Duplicate candidates | 406 |

These values were unchanged after the PDE import and after the PDE publish. Both scripts take the same snapshot from the live database before and after each run, and fail if anything differs.

## 4. Automated checks (all run locally, never against Neon)

| Check | Result |
|---|---|
| `npm run pde:bank` (full Python pipeline, reproducible) | passes its built-in validation |
| `tsc --noEmit`, `eslint .` | clean |
| `next build` (SQLite, `ALLOW_SQLITE=true`) | succeeds; prints the existing Next.js security advisory |
| Vitest on SQLite | 19 files, **172 passed** (rerun 2026-11-28) |
| Vitest on PostgreSQL via PGlite (`--no-file-parallelism`, `--max-connections=4`) | **169 passed, 3 skipped** (the SQLite-only migration tests; rerun 2026-11-28) |
| Playwright e2e (PMLE and PDE published in `data/test-e2e.db`) | **28 passed** |
| `verify-exam-weights.ts --cert pmle --sections 6` | PASS: `ver_pmle_2026=13,16,21,20,18,13` |
| `verify-exam-weights.ts --cert pde --sections 5 --guide data/raw/guide/pde_exam_guide.pdf` | PASS: `ver_pde_2026=22,25,20,15,18` (guide SHA-256 `4332edc1…d064b`) |

New tests:
- **`tests/integration/multi-cert-isolation.test.ts` (18 tests after the 2026-11-28 human-review checks, SQLite and PGlite):**
  - draft-only import;
  - PMLE snapshot unchanged after import and after publish;
  - no cross-version references;
  - idempotent re-import and PMLE refusal;
  - contested and exhibit handling;
  - the draft hidden until publish;
  - the guarded publish, including refusal of a wrong count and of publishing twice;
  - both home cards shown;
  - one learner's answers, flags, notes, theory, practice and mock sessions and analytics isolated between PMLE and PDE;
  - backup and restore across both certifications.
- **`tests/unit/verification.test.ts`:** 6 new cases for the dissent rules.
- **`tests/e2e/app.spec.ts`:** 3 new PDE tests:
  - **learner view:** blueprint, no source-name leaks, exhibits, unverified-key wording, the third-party explanation without community discussion, the contested question ungraded, and PMLE still showing community discussion;
  - **isolation:** progress, flags, sessions and analytics kept separate;
  - **administrator provenance:** PDF link and coverage page.
- Two existing e2e tests now expect PDE to be published.

## 5. Deviations from the plan

1. **File names.** The question-bank PDF is stored as `data/raw/pdf/professional-data-engineer.pdf`; the original name `professional-data-engineer (1).pdf` is recorded in the report. The guide is stored as `data/raw/guide/pde_exam_guide.pdf`.
2. **No `ensureFingerprints` in `import-cert.ts`.** It can write to other versions, including PMLE. PDE's fingerprint is stored by `submitForReview` and checked by `publishVersion`.
3. **Explicit publisher inputs.** `publish-cert.ts` requires `--expect-questions 469`, and `--actor` with `--confirm-publish`. Without `--confirm-publish` it only runs the read-only preflight.
4. **`--replace-empty-draft`.** The import refuses when a version labelled `2026` already exists for PDE. With this flag it deletes that draft, with an audit entry, **only if it is completely empty**, then creates `ver_pde_2026`. Production probably has such an empty draft (a local copy did).
5. **Three new claim kinds.** `explanation_key`, `duplicate_key` and `audit_flag` are stored in the existing `AnswerClaim.kind` text column. They can make a question contested but never act as a second key. There is no schema change or migration.
6. **Small certification-agnostic fixes** found during testing:
   - The practice page's session list is now scoped to the current version; before, it showed sessions from the other certification.
   - The practice and theory domain filters now validate against the version's own domains.
   - The "choose N" detection now also accepts "four" and "4" (it gives identical results on the PMLE bank).
   - Analytics adds a note when graded answers relied on unverified source keys.
7. **Counts that differ from the plan's estimates.** There are 38 duplicate candidates instead of about 13. Four concepts have no questions.
8. **E2e sign-in limit.** The PDE e2e group sends its own `x-forwarded-for` address, because the suite now exceeds the app's 30-sign-ins-per-IP-per-10-minutes limit. The limit itself is unchanged.
9. **Certification row update.** The production import updates the existing PDE certification row's name, provider and description (upsert by slug).

## 6. Known limitations

- PDE answer keys come from a single unverified third-party source. They are labelled that way everywhere and are never presented as Google-verified.
- The `examDate` setting is shared across certifications (as noted in the plan).
- Duplicate pairs and low-confidence mappings stay in the read-only review queue. Resolving them means editing the bank offline and importing a new draft version. The 24 low-confidence mappings have approved decisions but intentionally remain low confidence and flagged.

## 7. Production steps awaiting your approval (nothing below has been run)

1. **Deploy the code and assets first.** Include `public/question-assets/pde/` (exhibits are read from disk) and, for administrator PDF links, `data/raw/pdf/professional-data-engineer.pdf`. Deploying before the import is safe: the draft is invisible, and PMLE behaviour is covered by the e2e suite.
2. **Take a recovery point:** a Neon branch, or `npm run backup`.
3. **Generate the PostgreSQL Prisma client** with the production URL (`npm run db:generate`). The local client is currently generated for SQLite.
4. **Draft import:** `npm run pde:import -- --replace-empty-draft --actor <your email>`. This deletes the existing PDE `2026` draft only if it is empty, and refuses otherwise. It writes the PDE draft and checks the PMLE snapshot before and after.
5. **Preflight (read-only):** `npm run pde:preflight`.
6. **Publish:** `npm run pde:publish -- --actor <your email>`. It reruns the preflight and refuses without `--actor`.
7. **Set the verified weights:** `BLUEPRINT_VERIFIED_WEIGHTS=ver_pmle_2026=13,16,21,20,18,13;ver_pde_2026=22,25,20,15,18`. Optionally confirm the live PDE guide first with `verify-exam-weights.ts --cert pde --sections 5 --live --guide-url <official PDE guide URL>`.
8. **Smoke check:**
   - both cards on `/`;
   - `/c/pde` blueprint and a question with an exhibit;
   - PMLE unchanged.
