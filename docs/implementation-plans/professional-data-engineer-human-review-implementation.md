# PDE human-review decisions: implementation report

- Date: 2026-11-28
- Source of the decisions: `data/pde/reports/pde_human_review_packet.md`, approved by the human reviewer.
- Scope: local repository and local test databases only. Production Neon was not read from or written to. Nothing was imported or published to production. Production rollout needs a separate approval.
- No Prisma schema change and no migration. No PMLE content, mapping, explanation or learner record was changed.

All corrections were made in source-of-truth files and applied by the deterministic pipeline (`npm run pde:bank`). Two consecutive full runs produced the same `pde_bank.json` apart from the `generated_at` timestamps.

## 1. Decisions implemented

| Packet section | Decision | Where it is recorded and applied |
|---|---|---|
| 2. Contested answers | All 17 stay contested, with provisional feedback only and no authoritative key. No key was replaced by an AI answer. | `answer_decisions` and `answer_reviews[].approved_decision` in `data/pde/normalized/pde_manual_overrides.json`. `scripts/pde/audit_answers.py` and `build_bank.py` fail if the contested set differs from the approved one. |
| 3. Mappings | Of the 24 low-confidence mappings, 19 are kept and 5 changed. All 24 stay low confidence and flagged. | `data/pde/mapped/pde_mapping_decisions.tsv`, applied by `scripts/pde/finalize_mappings.py` and stored as `review_decision` on each mapping. |
| 4. Multi-select | Neutral instruction for the 9 questions whose multi-select status comes from the key, plus Q320. Stems are unchanged. Q231 keeps "(Choose two.)". | `lib/select-instruction.ts`, used by `components/question-card.tsx`, `components/mock-runner.tsx` and the `selectCount` derivation in `lib/canonicalize.ts`, whose logic is unchanged. |
| 5. Text corrections | All 20 approved. Original and corrected text are both kept. Each correction records its evidence basis, and the 8 sibling-copy corrections are marked `independently_verified: false`. | `approval`, `corrections[].evidence_basis` and `sibling_qnums` in the overrides file. Each occurrence carries `raw.correction_details`. |
| 6. Duplicates | All 38 pairs stay pending; nothing was merged or deleted. The 8 conflicting relationships are kept, and the missing Q340↔Q454 and Q342↔Q455 claims were added. | `audit_answers.py` now writes one `duplicate_key` claim per partner copy. `lib/canonicalize.ts` adds the partner number to the claim key, so the claims cannot collide on `AnswerClaim @@unique([versionId, claimKey])`. |
| 7. Provenance | `semantically_reviewed` became `ai_semantic_review`, and `manually_verified` became `ai_targeted_review`. The counts are unchanged (228 / 241). | `finalize_mappings.py`, `build_bank.py`, `scripts/import-cert.ts`, the reports and the docs. |
| 8. Reports | The answer and mapping reports were regenerated. Q444's ❌ marker was corrected, and the "OCR error" wording was replaced. | See section 7 below. |

## 2. Mappings before and after

| Question | Before (primary; secondaries) | After (primary; secondaries) | Domain |
|---|---|---|---|
| Q181 | 2.1; 5.1 | 2.2 (consideration 2.2.3); 2.1, 5.1 | 2 → 2 |
| Q385 | 2.3; none | 2.2 (2.2.2); 2.3 | 2 → 2 |
| Q399 | 5.1; none | 2.2 (2.2.2); 5.1 | 5 → 2 |
| Q405 | 5.1; none | 2.2 (2.2.2); 5.1 | 5 → 2 |
| Q409 | 5.1; none | 2.2 (2.2.2); 5.1 | 5 → 2 |

The domain is always derived from the primary objective; `finalize_mappings.py` checks this. The former primary is kept as a secondary objective. Questions per domain moved from 96 / 112 / 99 / 89 / 73 to 96 / 115 / 99 / 89 / 70. Nothing was adjusted to match the guide weights (22 / 25 / 20 / 15 / 18). Blueprint Distribution Alignment is 94.9.

The other 19 are kept, each with an evidence-based rationale:
- **Fallback (4.2 is only the nearest objective; the question is outside the guide's direct scope):** Q22, Q113, Q174, Q192.
- **Retired Cloud ML Engine details, with the legacy status `renamed_service` retained:** Q367, Q368, Q371.
- **Outdated context stated explicitly:**
  - Q357: BigQuery legacy SQL versus Standard SQL, which is now GoogleSQL.
  - Q407: Dataproc minute-by-minute billing; Dataproc is now billed per second.
- **Kept without a scope note:** Q78, Q369, Q386, Q394, Q402, Q403, Q408, Q410, Q411, Q426.

Each rationale ends with "Approved review decision (kept)" or "Approved review decision (changed from X)". The admin metadata panel and the data-quality Classification tab show this text, and the review queue shows it on the `classification_low_confidence` item.

## 3. Contested handling

- The 17 contested questions are Q231, Q245, Q320, Q328, Q338, Q340, Q342, Q413, Q418, Q438, Q442, Q444, Q449, Q453, Q454, Q455 and Q460. Each has `correctLabels = null` and is never scored by default (`isGradable("contested") === false`). They are scored only when the learner turns on the existing `gradeContested` setting (`isGradable("contested", true) === true`).
- Provisional feedback:
  - Q320 is B, D and Q444 is A. The two copies disagree on the number of answers (two versus one), not on a different single answer.
  - Q231 is C, D and stays contested.
  - Q413 and Q418 stay contested.
- The printed key stays separate from provisional feedback:
  - Q231's `pdf_key` claim keeps the printed C, marked incomplete. The provisional C, D lives only in `provisionalLabels`.
  - Q224 keeps the printed G in `raw.answer_raw` and the normalised C as its key.
- The card shows "Contested" and the "ungraded" outcome, and lists every claim: the printed key, the explanation's claim, and each duplicate copy. Playwright covers this for Q418 and Q340.

## 4. Provenance changes

| Before | After | Meaning |
|---|---|---|
| `semantically_reviewed` (228) | `ai_semantic_review` (228) | Pass 2 assignment by the Cursor agent |
| `manually_verified` (241) | `ai_targeted_review` (241) | Pass 3 targeted re-read (211) plus the Pass 4 audit sample (30), by the Cursor agent |

Neither label claims human verification. Human decisions are recorded separately, in `review_decision` (24 mappings) and in the approval blocks of the overrides file.

Backward compatibility is handled explicitly:
- `build_bank.py` only accepts the new labels.
- `scripts/import-cert.ts` refuses a bank that still carries an old label, names the replacement, and says to regenerate with `npm run pde:bank`. An integration test covers this.
- The issue key `ocr_text_corrected` is now `pdf_text_corrected`. `lib/review-queue.ts` keeps an entry for the old key with the same accurate wording, for banks generated earlier.
- No database rows carry the old labels: PDE has not been imported into production, and local databases are re-created by the tests.

A repo-wide search finds the old labels only in:
- the historical review packet, which now opens with a note about the rename;
- the alias entry in `lib/review-queue.ts`;
- the importer's rename map in `import-cert.ts`;
- the rename notes in the docs and the legacy-label test.

## 5. Corrections and sibling provenance

- The 20 approved text corrections are applied to stems and options. The original text stays in the occurrence's `raw_text`, and `raw.correction_details` holds each original and corrected value with its evidence basis:
  - `same_question`: 9;
  - `sibling_copy`: 8;
  - `bank_convention`: 1 (Q435);
  - `product_naming`: 2 (Q244, Q436).
- The sibling-copy corrections take their wording from another copy in the same PDF. They are approved normalisation but not independent confirmation:

  | Question | Sibling copy |
  |---|---|
  | Q340 | Q442 |
  | Q454 | Q442, Q340 |
  | Q453 | Q342 |
  | Q455 | Q342, Q453 |
  | Q428 | Q322 |
  | Q430 | Q333 |
  | Q439 | Q334 |
  | Q464 | Q120 |

- The issue is now `pdf_text_corrected`, with the rationale "embedded PDF text extraction error". Every page has an embedded text layer, so "OCR" was misleading.
- Q444: a separate presentation correction (`presentation_corrections`, issue `explanation_marker_corrected`) changes only "❌Option A: Create a materialized view" to "✅Option A: …". The original explanation is kept in `raw.explanation_original`. It is not counted among the 20 text corrections.
- Explanation-claim reviews for Q338 (C), Q342 (D), Q449 (C), Q453 (A) and Q455 (A) record the quoted sentence. They are applied only where automated detection found no explicit claim, and only if the quote appears in the explanation.

## 6. Duplicate fixes

- The cause of the missing relationships was that duplicate claims were deduplicated by their labels. Q340's two partners, Q442 and Q454, both re-letter to C, so one claim was dropped; Q342 had the same problem. Claims are now deduplicated per partner.
- There are 16 `duplicate_key` claims across the 14 contested duplicate copies. Q340 and Q342 each have two (`pdf:340:duplicate_key:442`, `pdf:340:duplicate_key:454`, `pdf:342:duplicate_key:453`, `pdf:342:duplicate_key:455`).
- A claim's labels are the partner's key re-lettered into this question's options. The partner's printed key is kept as `partner_printed_labels`. The card label ("Same question elsewhere in the source (its key in this question's option order)") and the verification note now say this. The report shows both, for example "Q460 prints the same question with key C (printed), which is D here".
- All 469 questions remain active and accessible. All 38 pairs stay `pending`.

## 7. Report locations

All reports were regenerated by the pipeline or importer, never edited by hand:
- `data/pde/reports/pde_answer_verification_report.md`: source facts, review conclusions and approved decisions in separate columns, plus the duplicate key table, the corrections with their evidence basis, and the presentation corrections.
- `data/pde/reports/pde_mapping_report.md` and `.json`: the provenance table, now with a meaning column, and the approved human-review decisions table.
- `data/pde/mapped/pde_domain_mappings.jsonl` and `pde_semantic_review.json`.
- `data/pde/normalized/pde_answer_audit.json` and `pde_duplicate_candidates.json`.
- `data/pde/processed/pde_bank.json`.
- `data/pde/reports/import_report.json` and `.md`: regenerated from a fresh local SQLite draft import, which was not published.

Docs updated: `professional-data-engineer-preproduction-verification.md`, `professional-data-engineer-integration-plan.md`, `CURRENT_STATE.md`, `DEVELOPMENT_LOG.md`, and a header note on the review packet.

## 8. Test results (all local, never against Neon)

| Check | Result |
|---|---|
| `npm run pde:bank` (full pipeline with built-in validation) | passes. Output: 469 questions, 17 exhibits, 17 contested, 20 corrections, 38 pending pairs; provenance 228 / 241; confidence 331 / 114 / 24 |
| `verify-exam-weights.ts --cert pmle --sections 6` | PASS, 13 / 16 / 21 / 20 / 18 / 13 |
| `verify-exam-weights.ts --cert pde --sections 5 --guide data/raw/guide/pde_exam_guide.pdf` | PASS, 22 / 25 / 20 / 15 / 18. Run against the e2e database, where PDE is published locally |
| `tsc --noEmit` | clean |
| `eslint .` | clean |
| Vitest on SQLite | 19 files, 172 passed |
| Vitest on PGlite (`--no-file-parallelism`) | 169 passed, 3 skipped (the SQLite-only migration tests) |
| Playwright | 28 passed |
| `next build` (SQLite, `ALLOW_SQLITE=true`) | succeeds |

New or changed tests:
- **`tests/integration/multi-cert-isolation.test.ts`, 5 new tests:**
  - contested set, scoring and `gradeContested`, plus printed versus provisional keys for Q231 and Q224;
  - per-partner duplicate claims and printed partner keys;
  - mapping decisions, rationales, legacy status and provenance counts;
  - corrections, sibling provenance, the Q444 original explanation and the neutral instruction;
  - refusal of old-label banks.
- **`tests/e2e/app.spec.ts`:** the neutral instruction on Q366 and Q320, "Choose 2" on Q231, and two duplicate claims on Q340.
- **`tests/unit/verification.test.ts`:** the expected duplicate note now includes "in this question's option order". The assertion is still exact; only the wording changed.

Content integrity, enforced by `build_bank.py` and the tests:

| Item | Result |
|---|---|
| Questions and source occurrences | 469 |
| Exhibits | 17 |
| Explanations | 469 |
| Contested | 17 |
| `source_key` | 452 |
| Corrections | 20 |
| Pending duplicate pairs | 38 |
| Low-confidence mappings (all decided and flagged) | 24 |
| Domains derived from primary objectives | yes |
| Stems, options, answer keys, raw text and images | unchanged against the pre-change bank. The only explanation change is Q444's marker |

## 9. PMLE fingerprint comparison

Both snapshots were built in fresh local SQLite databases with PMLE imported and published and PDE imported as a draft.

| | Before | After |
|---|---|---|
| PMLE content fingerprint | `2e6820de584b965d80ccd92b367c2a99216c9541c4388de005b10859bbd1174d` | `2e6820de584b965d80ccd92b367c2a99216c9541c4388de005b10859bbd1174d` |
| PMLE counts (questions / occurrences / claims / explanations / domains / objectives / concepts / duplicates) | 339 / 677 / 1029 / 964 / 6 / 14 / 149 / 406 | identical |
| PMLE explanations hash (964 community discussions) | `123ece76…8e4775` | `123ece76…8e4775` |
| PMLE unchanged by the PDE import | yes | yes |
| PDE fingerprint | `bce41b13…c330c8` | `856f67e8…729be9` (expected: mappings, claims, notes and the Q444 explanation changed) |

The integration test still checks that learner data stays separate per certification.

## 10. Limitations

- **Q407 legacy status.** It stays `current`, because no legacy rule covers billing granularity. Its outdated context is stated in the mapping rationale only. No new database field was added.
- **Where decisions are stored.** Mapping decisions sit in the occurrence's `classification` JSON (`review_decision`) and in the rationale text, not in a dedicated column. The app shows the rationale text, not a structured "decided" badge, and the low-confidence review items stay open by design.
- **Scope of human review.** Apart from the 24 decided mappings, the other 445 mappings are AI-reviewed only.
- **Contested notes with two partners.** For Q340 and Q342, the verification note text cites the first dissenting claim only. The claims list shows both partners.
- **`ocr_text` review item.** The existing review-queue entry for genuinely OCR-extracted occurrences (`extractionMethod` `pdf_ocr` or `screenshot_ocr`) is unchanged. It is accurate for those methods, and no PDE question uses them.
- **Next.js security advisory.** `next build` and the Playwright web server print it. On alternate runs it stops the command once before continuing on retry. Upgrading Next.js was outside this task and was not done.
