# Professional Data Engineer (PDE) Integration — Implementation Plan

- **Status:** In progress. Phases 1–5 were completed and verified locally on 2026-11-26. Phases 6–7 (human sign-off, then production Neon draft import and publication) await explicit approval. See [professional-data-engineer-preproduction-verification.md](professional-data-engineer-preproduction-verification.md) for results, the production runbook and the **deviations** from this plan.
- **Target Portal:** `pmle-prep` (Multi-Certification Exam Preparation Portal)
- **Target Certification:** Google Cloud Professional Data Engineer (`slug: "pde"`, `code: "PDE"`)
- **Date:** 2026-11-26
- **Source Documents Inspected:**
  - Official Exam Guide: `/Users/anand/Desktop/Anand/PMLE Prep Anand /professional_data_engineer_exam_guide_english.pdf` (5 pages, 5 sections, 19 objectives, weights sum to 100%)
  - Question Bank PDF: `/Users/anand/Desktop/Anand/PMLE Prep Anand /professional-data-engineer (1).pdf` (430 pages, 469 numbered questions, CertyIQ compilation)

---

## 1. Executive Summary

Repository inspection reveals a decisive architectural advantage: **`pmle-prep` has already been refactored into a multi-certification, versioned-content platform** (via migration `20261105090000_multi_certification`). Both the Prisma schema (`prisma/schema.prisma` and `prisma/postgres/schema.prisma`) and the Next.js 16 App Router frontend (`app/(portal)/c/[cert]/...`) are already built around normalized, certification- and version-scoped models (`Certification`, `ContentVersion`, `ExamDomain`, `ExamObjective`, `CanonicalQuestion`, `SourceOccurrence`, `Explanation`, etc.).

Furthermore, three requirements that might otherwise have required substantial engineering are already natively supported:

1. **Multi-Certification Database Architecture:** The shared normalized schema already isolates questions, domains, objectives, theory concepts, user attempts, flags, bookmarks, notes, mock sessions, and analytics per `ContentVersion` (and therefore per `Certification` and per release year). **Zero Prisma schema changes and zero database migrations are required.**
2. **All Certifications Home & Navigation:** `app/(portal)/(home)/page.tsx` and `lib/cert.ts` (`loadHomeCards`) automatically render a certification card for every `active` certification that has a `published` `ContentVersion`, and route into `/c/[cert]/...` with identical layout, sidebar, practice/mock runners, question bank, and analytics.
3. **Source Explanations Instead of Community Forum:** The `Explanation` table and `components/question-card.tsx` (`Explanations`) already render `kind = "source"` explanations prominently and only render the Community discussion collapsible when `kind = "community"` rows exist. Seeding PDE's source explanations with `kind = "source"` and `discussion = []` automatically achieves the desired PDE behavior while keeping PMLE's Community discussion untouched.

Consequently, integrating PDE is primarily a **high-rigor data engineering, domain-mapping, offline-import, and targeted verification effort**, with only minimal, localized code updates:
- Build a deterministic, local Python extraction and normalization pipeline for the two PDE PDFs that handles **verified PDF layout quirks** (out-of-order text streams, Q206 option-delimiter shift, 1,588 decorative card background JPEGs vs. 17 genuine exhibit diagrams, intra-PDF duplicates, and specific OCR anomalies in Q88, Q224, and Q243).
- Perform context-aware mapping of all 469 PDE questions to the 5 official PDE domains and 19 objectives, with confidence scores, rationales, and a validation report.
- Generalize offline database seeding (`scripts/import-db.ts` or a dedicated `scripts/import-pde.ts` reusing `lib/canonicalize.ts`, `lib/review-queue.ts`, and `lib/versions.ts`) so PDE is imported as a draft, verified, and published into `ContentVersion` (`ver_pde_2026`) without touching PMLE (`ver_pmle_2026`).
- Apply minor certification-agnostic polish (e.g., removing a `<= 6` domain guard in `app/(portal)/c/[cert]/theory/page.tsx`, optional explanation formatting polish in `components/question-card.tsx`, and configuring `BLUEPRINT_VERIFIED_WEIGHTS` after running `scripts/verify-exam-weights.ts --cert pde`).

In-app PDF uploads, Data Settings, Add Certification UI, and automated ingestion workflows remain **explicitly out of scope** (consistent with the 2026-11-24 removal plan in `docs/implementation-plans/remove-data-settings-and-exam-ingestion.md`).

---

## 2. Current Application Architecture

### 2.1 Technology Stack (Verified from `package.json` and `docs/CURRENT_STATE.md`)

- **Framework:** Next.js `16.4.3` (App Router, Turbopack), React `19.2.0`, TypeScript `5`.
- **Styling & UI:** Tailwind CSS `4`, `lucide-react`, `recharts`, `clsx`, `tailwind-merge`, custom primitives in `components/ui.tsx`.
- **ORM & Database:** Prisma `6.19.3` with dual-provider support controlled by `scripts/db.mjs`:
  - Local development/testing: SQLite (`prisma/schema.prisma`, `DATABASE_URL="file:..."`).
  - Production: Neon PostgreSQL (`prisma/postgres/schema.prisma`, generated from `prisma/schema.prisma`, with `DATABASE_URL` + `DIRECT_URL`).
  - PostgreSQL tests: In-process PGlite (`@electric-sql/pglite`, `@electric-sql/pglite-socket`).
- **Validation:** Zod `4.6.7`.
- **Testing:** Vitest `3.2.4` (unit + integration), Playwright `1.56.0` (e2e).
- **Local Python Tooling:** `../.venv/bin/python` with PyMuPDF (`pymupdf==1.28.2`), RapidFuzz, numpy, scikit-learn (used offline by `scripts/pipeline.py` and `scripts/pdf_extract.py`).

### 2.2 Route & Layout Hierarchy

```mermaid
flowchart TB
  RootLayout["app/layout.tsx"]
  LoginPage["app/login/page.tsx (public)"]
  PortalLayout["app/(portal)/layout.tsx (requireUser + SyncProvider)"]
  HomeLayout["app/(portal)/(home)/layout.tsx"]
  HomePage["app/(portal)/(home)/page.tsx (All Certifications)"]
  SettingsPage["app/(portal)/(home)/settings/page.tsx"]
  CertLayout["app/(portal)/c/[cert]/layout.tsx (certAdminPage + CertProvider + Sidebar)"]

  RootLayout --> LoginPage
  RootLayout --> PortalLayout
  PortalLayout --> HomeLayout
  PortalLayout --> CertLayout
  HomeLayout --> HomePage
  HomeLayout --> SettingsPage

  subgraph certRoutes ["Certification-Scoped Pages (/c/[cert]/...)"]
    Dash["page.tsx (Dashboard)"]
    Plan["plan/page.tsx"]
    Practice["practice/page.tsx & [id]/page.tsx"]
    Mock["mock/page.tsx & [id]/page.tsx"]
    Questions["questions/page.tsx & [code]/page.tsx"]
    Lists["review | flagged | incorrect | bookmarks"]
    Theory["theory/page.tsx & [id]/page.tsx"]
    Blueprint["blueprint/page.tsx"]
    Analytics["analytics/page.tsx"]
    History["history/page.tsx"]
    DQ["data-quality/page.tsx (Admin read-only)"]
  end

  CertLayout --> certRoutes
```

### 2.3 Request Gate, Auth, and Data Flow

- **Request Gate:** `proxy.ts` enforces session cookie presence (`pmle_session`), redirects unauthenticated requests to `/login`, and applies security headers.
- **Authentication & Authorization (`lib/auth.ts`, `lib/auth-actions.ts`):** Email-only sign-in constrained by `ALLOWED_EMAIL_DOMAINS`; opaque 256-bit token stored as SHA-256 in `AuthSession.tokenHash`. Roles are derived at request time:
  - **Learner:** Signed-in user; sees only `published`/`archived` versions under neutral source labels (`"Source"` / `"Source 1..N"`).
  - **Admin (`ADMIN_EMAILS`):** Sees source provenance and read-only `/c/[cert]/data-quality`.
  - **Admin Elevated (`ADMIN_ACCESS_CODE`):** Unlocks server DB snapshots (`/api/backup`, `/api/admin/db-snapshot`).
- **Data Fetching & Mutations:** Server Components query Prisma directly (`lib/db.ts`); interactive mutations go through Zod-validated Server Actions (`lib/actions.ts`, `lib/list-actions.ts`) wrapped in a resilient client autosave outbox (`lib/sync-client.ts`, `components/sync-provider.tsx`) with `localStorage` persistence and `BroadcastChannel` tab sync.
- **API Route Handlers (`app/api/`):**
  - `GET /api/health` (liveness)
  - `GET /api/me/backup`, `GET /api/export/progress`, `POST /api/me/restore` (personal progress backup v4, version-aware)
  - `GET /api/export/questions` (supports `?cert=<slug>`, defaults to `LEGACY_PMLE_SLUG`)
  - `GET /api/exhibit?q=<questionId>&i=<index>` (streams local exhibit images from `public/question-assets/` with path confinement)
  - `GET /api/pdf?v=<versionId>&s=<sourceId>` (admin-only PDF viewer, reads `UploadedFile.data` or `data/raw/pdf/`)
  - `GET/POST /api/backup`, `GET /api/admin/db-snapshot` (admin elevated)

---

## 3. Existing PMLE Implementation Analysis

Tracing all 12 core features confirms that **almost the entire runtime application is already certification-independent**.

| Feature | Actual Implementation Files | Certification-Independent? | PMLE-Specific Assumptions / Gaps |
|---|---|---|---|
| 1. All Questions | `app/(portal)/c/[cert]/questions/page.tsx`, `lib/questions.ts`, `components/question-bank.tsx` | **Yes** (scoped by `versionId`) | None in runtime queries. |
| 2. Marked for Review | `app/(portal)/c/[cert]/review/page.tsx`, `lib/questions.ts` (`scope="marked"`) | **Yes** | None. |
| 3. Flagged Questions | `app/(portal)/c/[cert]/flagged/page.tsx`, `lib/questions.ts` (`scope="flagged"`) | **Yes** | None. |
| 4. Incorrect Questions | `app/(portal)/c/[cert]/incorrect/page.tsx`, `lib/questions.ts` (`scope="incorrect"`) | **Yes** | None. |
| 5. Bookmarks | `app/(portal)/c/[cert]/bookmarks/page.tsx`, `lib/questions.ts` (`scope="bookmarked"`) | **Yes** | None. |
| 6. Answering & Validation | `components/question-card.tsx`, `lib/actions.ts` (`submitAnswer`), `lib/grading.ts`, `lib/verification.ts` | **Yes** | `lib/actions.ts:31` defaults omitted `versionId` to `LEGACY_PMLE_VERSION_ID` only for legacy offline outbox payloads; all current clients send `versionId`. |
| 7. Explanations / Forum | `components/question-card.tsx` (`Explanations`), `lib/question-data.ts` (`toCardData`), `Explanation` model | **Yes** | Renders `kind === "source"` automatically and hides `kind === "community"` when absent. Minor formatting polish optional. |
| 8. Domain Organization | `app/(portal)/c/[cert]/blueprint/page.tsx`, `lib/cert.ts` (`versionDomains`), `lib/blueprint.ts` | **Yes** | `app/(portal)/c/[cert]/theory/page.tsx:65` checks `dom >= 1 && dom <= 6` (harmless for 5 domains, should check `domains.some(...)`). |
| 9. Exam Coverage & Quality | `app/(portal)/c/[cert]/data-quality/page.tsx`, `lib/quality.ts`, `components/distribution-card.tsx` | **Yes** (admin read-only, published only) | `BLUEPRINT_VERIFIED_WEIGHTS` env var must include PDE's `versionId=22,25,20,15,18` for BDA score to display. |
| 10. Analytics & Progress | `app/(portal)/c/[cert]/analytics/page.tsx`, `lib/analytics.ts`, `lib/stats.ts` | **Yes** (all queries filtered by `versionId`) | `revisionQueue()` and `Theory` stats gracefully handle 0 `TheoryConcept` rows, though Dashboard "Revise next" card is empty unless PDE `TheoryConcept` rows are seeded. |
| 11. Mock Tests & Practice | `lib/selection.ts`, `lib/allocation.ts`, `lib/mock.ts`, `components/mock-runner.tsx`, `components/practice-runner.tsx` | **Yes** (uses `versionId` + version's `ExamDomain` weights) | Default mock count (60) and duration (120m) come from user `Setting` (shared across certs); PDE official exam is 50–60 questions / 120m, so defaults fit cleanly. |
| 12. Certification Home & Cards | `app/(portal)/(home)/page.tsx`, `lib/cert.ts` (`loadHomeCards`) | **Yes** | Automatically lists every `active` certification with `currentVersion.status === "published"`. |

### Additional PMLE-Specific References Identified (via Repository Grep)

1. **Offline Import Script (`scripts/import-db.ts`):**
   - Defaults to `LEGACY_PMLE_SLUG` (`"pmle"`) and `LEGACY_PMLE_VERSION_ID` (`"ver_pmle_2026"`).
   - Hardcodes two `QuestionSource` upserts (`"pdf"` and `"examprepper"`) and reads `bank.report.sources.examprepper.missing_pages`.
   - **Action needed:** Generalize or add a PDE-compatible offline import script (see Section 14) while preserving `scripts/import-db.ts` backward compatibility for existing Vitest/Playwright fixtures.
2. **Weight Verifier (`scripts/verify-exam-weights.ts`):**
   - Defaults `--guide` to PMLE's PDF and `--cert` to `"pmle"`, but already accepts `--guide <path> --cert pde --sections 5`. Works out of the box for PDE.
3. **User Settings (`Setting` table, `lib/settings.ts`):**
   - Keyed by `(userId, key)` globally, NOT per certification. Therefore `examDate` and `dailyHours` are currently shared across PMLE and PDE. **Not a blocker for initial PDE launch**, but documented as a known trade-off and optional future enhancement (Section 11 & Section 24).
4. **Portal Branding Strings:**
   - `app/layout.tsx`, `app/login/page.tsx`, `app/global-error.tsx`, `lib/auth-rules.ts` (`pmle_session`), `lib/progress-io.ts` (`pmle-prep-progress`), `lib/sync-client.ts` (`pmle-outbox:*`).
   - **Recommendation:** Do NOT rename cookie names, backup format identifiers, or localStorage keys (would break active sessions, queued offline writes, and existing backups). UI title strings (`"PMLE Prep"`) can remain as-is or be optionally updated only if desired.
5. **Existing Production Neon State (`docs/CURRENT_STATE.md`):**
   - An unpublished `Certification` row for `PDE` already exists in production Neon with `currentVersionId = null`. Any import/seed script MUST use `upsert` on `slug: "pde"` rather than assuming the row does not exist.

---

## 4. Current Database Schema and Relationship Analysis

`prisma/schema.prisma` (source of truth for SQLite) and `prisma/postgres/schema.prisma` (generated by `scripts/db.mjs` for Neon PostgreSQL) contain **25 models** organized into four cleanly separated layers:

1. **Certification & Release Lifecycle:**
   - `Certification` (`id`, `slug` `@unique`, `code`, `name`, `description`, `provider`, `status`, `currentVersionId` `@unique`)
   - `ContentVersion` (`id`, `certificationId`, `label`, `status` [`draft`|`review`|`published`|`archived`], `basedOnId`, `guideTitle`, `sources`, `fingerprint`, `questionCount`, `objectiveCount`, `publishedAt`, `archivedAt`; `@@unique([certificationId, label])`)
   - `AuditEvent`, plus retained-idle `UploadedFile` and `IngestionJob` (left untouched per the 2026-11-24 plan).
2. **Version-Scoped Blueprint & Taxonomy:**
   - `ExamDomain` (`@@id([versionId, number])`, `title`, `weightPercent`)
   - `ExamObjective` (`@@id([versionId, code])`, `domainNumber`, `title`, `considerations` JSON, `order`)
   - `QuestionObjectiveMapping` (`@@id([questionId, objectiveCode])`, `versionId`, `role` [`primary`|`secondary`])
   - `TheoryConcept` (`@@id([versionId, id])`, `domainNumber`, `objectiveCode`, `category`, `name`, `description`, `priority`, `guideStatus`, `keywords`, `order`)
   - `QuestionTopic` (`@@id([questionId, conceptId])`, `versionId`, `score`, `rank`, `matchedTerms`)
3. **Version-Scoped Question Bank & Provenance:**
   - `QuestionSource` (`@@id([versionId, id])`, `name`, `kind`, `url`, `fileName`, `declaredCount`, `extractedCount`)
   - `SourceOccurrence` (`@@unique([versionId, sourceKey])`, `sourceId`, `canonicalId`, `sourceQnum`, `page`, `pageEnd`, `stem`, `options` JSON, `answerLabels` JSON, `explanation`, `discussion` JSON, `images` JSON, `issues` JSON, `extractionConfidence`, `extractionMethod`, `contentHash`, `stemHash`, `legacyStatus`, `legacyHits` JSON, `classification` JSON, `claims` JSON)
   - `CanonicalQuestion` (`@@unique([versionId, code])`, `stem`, `multiSelect`, `selectCount`, `verification`, `verificationNote`, `correctLabels` JSON, `provisionalLabels` JSON, `domainNumber`, `objectiveCode`, `topic`, `subtopic`, `alignmentScore`, `alignmentBand`, `classificationConfidence`, `classificationConfidenceValue`, `classificationExplanation`, `classificationEvidence`, `classificationStatus`, `legacyStatus`, `legacyNotes`, `inPdf`, `inExamprepper`, `isCommon`, `hasImages`, `active`, `mergedIntoId`, `contentHash`)
   - `AnswerOption` (`@@unique([questionId, label])`, `text`, `order`)
   - `AnswerClaim` (`@@unique([versionId, claimKey])`, `questionId`, `sourceKey`, `kind`, `labels`, `sourceLabels`, `percent`, `incomplete`, `unmappable`)
   - `Explanation` (`@@unique([versionId, explKey])`, `questionId`, `sourceKey`, `kind` [`source`|`community`|`supplemental`], `content`, `verification` [`source_provided`|`community_unverified`|`ai_generated_unverified`], `upvotes`, `sourceUrl`)
   - `DuplicateCandidate`, `ImportRun`, `ImportIssue`
4. **User & Version-Isolated Activity:**
   - `User`, `AuthSession`, `Setting`
   - `QuestionAttempt` (FK `userId`, `questionId` -> `CanonicalQuestion` -> `versionId`, `sessionId`; `@@unique([userId, clientId])`)
   - `QuestionFlag` (FK `userId`, `questionId`; `@@unique([userId, questionId, kind])`)
   - `QuestionNote` (FK `userId`, `questionId`; `@@unique([userId, clientId])`)
   - `TheoryProgress` (`@@id([userId, versionId, conceptId])`)
   - `PracticeSession` (FK `userId`, `versionId`, `kind` [`practice`|`mock`]) -> `SessionQuestion`
   - `StudyTaskCompletion` (`@@unique([userId, versionId, date, taskKey])`)

### Key Integrity Observations

- **Cross-certification isolation is structurally enforced by composite FKs:** `ExamDomain`, `ExamObjective`, `QuestionObjectiveMapping`, `TheoryConcept`, `QuestionTopic`, and `SourceOccurrence` all carry `versionId` in their primary keys and foreign keys. A PDE question in `ver_pde_2026` **cannot** reference a PMLE domain or objective in `ver_pmle_2026`.
- **Year-wise versioning works without destroying history:** Publishing a future `ver_pde_2027` archives `ver_pde_2026` and updates `Certification.currentVersionId`. Learner attempts on `ver_pde_2026` remain intact and viewable in `/c/pde/history`, while `ver_pde_2027` starts with fresh progress.
- **No PMLE-only coupling in core tables:** Only two boolean convenience flags on `CanonicalQuestion` (`inPdf`, `inExamprepper`) reflect PMLE's original two sources; for PDE (a single PDF source), `inPdf = true`, `inExamprepper = false`, `isCommon = false`, which works cleanly without schema changes.

---

## 5. PDE Source Document Analysis

Both source PDFs were programmatically inspected using PyMuPDF (`../.venv/bin/python`).

### 5.1 Document 1: Official PDE Examination Guide

- **File:** `/Users/anand/Desktop/Anand/PMLE Prep Anand /professional_data_engineer_exam_guide_english.pdf`
- **Pages:** 5 pages, clean selectable text (no OCR required).
- **Structure:** 5 top-level sections (`Section 1` through `Section 5`) with approximate weights summing to **100%** (`22 + 25 + 20 + 15 + 18 = 100`), 19 numbered objectives (`1.1`–`5.5`), and bulleted considerations (including nested sub-bullets under `2.2` Transformations: Batch, Streaming, Processing logic, AI data enrichment).
- **Version & Date Metadata Distinction (Do Not Fabricate Official Dates):**
  - **Official exam guide effective/publication date:** *Unstated in the supplied PDF* (no effective date or publication year is printed in the guide body; do not invent one).
  - **Guide PDF creation/file metadata date:** Technical PDF artifact metadata only — must **not** be treated as Google's official guide effective date.
  - **Question-bank compilation date:** `2026-09-23` (CertyIQ PDF metadata `creationDate: D:20260923222939Z`), which reflects third-party compilation time only.
  - **Internal application content-version label:** `"2026"` (`ContentVersion.id = "ver_pde_2026"`, `label = "2026"`) is an internal portal release identifier; `ContentVersion.guideTitle` should be set to `"Official Professional Data Engineer Certification Exam Guide"` without fabricating an effective date.
- **Compatibility with `lib/blueprint.ts`:** `parseGuideWeights()` regex `/Section\s+(\d+):\s*(.+?)\s*\(~\s*(\d+)%\s*of the exam\)/g` matches all 5 PDE sections verbatim.

### 5.2 Document 2: PDE Question Bank (`professional-data-engineer (1).pdf`)

- **Pages:** 430 pages (third-party CertyIQ compilation generated by `pdf-lib` / `pdf-merger-js`; PDF compilation/creation date `2026-09-23` — not an official Google publication).
  - Pages 1–3: CertyIQ cover/marketing/title page declaring **`Total: 469 Questions`**.
  - Pages 4–429: Question content (`Question: 1` through `Question: 469`).
  - Page 430: Closing thank-you page (`Total: 469 Questions`).
- **Completeness:** All **469** question headers (`Question: 1` .. `Question: 469`) exist with **0 missing numbers** and **0 duplicate numbers**. Every question has an `Answer:` line and an `Explanation:` header.

### 5.3 Critical Extraction Hazards Discovered in the PDF

Inspecting the actual PDF bytes uncovered **six concrete hazards** that naive text extraction would break on:

1. **Out-of-Order PDF Content Stream (Critical):**
   - In `page.get_text("text")`, the `Question: N` and `CertyIQ` header blocks are emitted at the **very end of each page's text stream** (after the body text and answers of the questions on that page).
   - **Solution:** Extract using spatial coordinate sorting — `page.get_text("blocks")` sorted by `(round(y0, 1), round(x0, 1))` (or `page.get_text("text", sort=True)`), which restores exact top-to-bottom visual reading order (`Question: 1` -> stem -> options -> `Answer:` -> `Explanation:`).
2. **Option-Delimiter Format Shift Starting at Q206 (Critical):**
   - Q1–Q205 format options with a space after the period: `A. Threading`.
   - Q206–Q469 format options with **no space** after the period: `A.Use Cloud Storage...`.
   - **Solution:** Match option starts with `(?m)^([A-H])\.\s*` (only within the pre-`Answer:` slice, never inside `Explanation:`).
3. **Embedded Images — Decorative Backgrounds vs. Real Exhibits (Critical):**
   - The PDF contains **1,627 total image instances**, of which **1,588** are decorative CertyIQ question/explanation card box backgrounds (widths `557` or `535`) and **10** are tiny `9x6` icons.
   - **Exactly 17 images across 14 pages** (pages `10, 11, 26, 46, 47, 55, 64, 180, 198, 199, 204, 233, 234, 238`, corresponding to ~14 questions including Q9, Q10, Q28/29, Q44, Q45, Q53/54, Q63, Q188, Q207, Q208/209, Q213/214, Q243, Q244, Q248) have distinct dimensions (`294x28` up to `918x801`) and are **genuine question/option/explanation exhibits** (diagrams, SQL/code screenshots, schema tables). In addition, `Q15` references a visual/table in its stem.
   - **Solution:** Filter out card-background images by width (`width in (557, 535)` and tiny icons `< 20px`), extract the 17 real exhibit images to `public/question-assets/pde/`, record their page + `y0` bounding box to attach each exhibit to the exact owning question (and distinguish stem exhibits vs. explanation exhibits), and insert `[[img:0]]` placeholders so existing `StemText` and `/api/exhibit` render them natively.
4. **Source-Document Content Anomalies (Must Be Flagged, Not Silently Altered):**
   - **Q88:** Only 1 option (`A.`) is parsed in the question block because the PDF author mangled/merged B, C, D into A; however, the `Explanation:` block repeats all 4 options cleanly (`1. A. ... 4. D. ...`). **Flag for manual review** (`issues: ["incomplete_options_in_stem"]`).
   - **Q224:** Option C is printed as `G.` (`A.`, `B.`, `G.`, `D.`) and `Answer: G` (with explanation also saying `G`). **Preserve verbatim in raw extraction**, flag (`issues: ["non_standard_option_label_G"]`), and confirm during manual review whether to keep label `G` or map to `C`.
   - **Q243:** `Explanation:` section is empty (followed by an image on page 233/234). **Flag for manual review** (`issues: ["empty_explanation_text"]`) and verify whether the explanation is inside the attached image.
   - **1 Unusual Multi-word Answer Line (inside an explanation or question):** Verified via regex; confirm whether the extra `Answer:` line (`Answer: Use session windows with a 30-minute gap duration (option D).`) sits inside an `Explanation:` block rather than as a question's primary answer.
5. **Intra-PDF Duplicate Candidates and Shared Case Studies (Preserve All 469 Entries):**
   - **41 mentions of `Flowlogistic`** and **48 mentions of `MJTelco`** (retired PDE case studies) appear in question stems (e.g., Q34–Q37 & Q83; Q38–Q41 & Q80–Q82 share case-study lead-in text — these are **distinct questions sharing a case study**, NOT duplicates).
   - **~13 candidate duplicate/near-duplicate pairs** exist inside the same PDF (e.g., `[166, 209]`, `[320, 444]`, `[321, 432]`, `[327, 429]`, `[328, 438]`, `[332, 448]`, `[337, 443]`, `[338, 449]`, `[346, 441]`, `[348, 433]`, `[349, 451]`, `[391, 394]`, `[453, 455]`).
   - **Solution (Non-Destructive Preservation):** Do **not** auto-merge or silently reduce the learner-facing bank from 469 to ~456. Record genuine candidate pairs in `DuplicateCandidate` with `status: "pending"` (never `"auto_confirmed"`), and exclude shared case-study questions from duplicate pairing. Because `lib/canonicalize.ts` (`buildGroups`) only merges occurrences whose `DuplicateCandidate.status` is `"auto_confirmed"` or `"approved"`, all **469** numbered entries remain distinct, accessible learner-facing `CanonicalQuestion` records (`Q-0001`..`Q-0469`) while administrators can still inspect the flagged pairs in Exam Coverage & Quality.
6. **Multi-Select, Code/SQL, URLs, and Explanation Formatting:**
   - **30 multi-select questions** (`AB`, `AC`, `AD`, `BC`, `BD`, `BE`, `CD`, `CE`, `ABD`, `ACE`, `BCD`, `BDE`, `BDF`), plus option counts: 443×4-option, 20×5-option, 5×6-option, 1×broken (`Q88`).
   - **53 questions** contain SQL/CLI/code snippets (`SELECT`, `CREATE TABLE`, `gcloud`, `bq`, `gsutil`, `kubectl`); **339 explanations** contain authoritative Google Cloud documentation URLs.
   - Later questions (e.g., Q469) pack option-by-option rationales with `✅`/`❌` markers onto single lines (`...metrics.A. Review... ❌This is incorrect...B. Run...`). Preservation of original text with careful line-break hygiene (without rewriting words) should be evaluated during normalization.

---

## 6. PDF Extraction and Structured Data Strategy

### 6.1 Recommended Format Architecture

Rather than a single monolithic file, separate the offline data pipeline into **four deterministic, version-controlled (or reproducible local) artifact layers** under `pmle-prep/data/pde/`:

```mermaid
flowchart LR
  GuidePdf["PDE Exam Guide PDF"] --> RawGuide["1a. raw/guide_pages.json"]
  BankPdf["PDE Question Bank PDF"] --> RawBank["1b. raw/bank_blocks.json"]
  BankPdf --> Exhibits["1c. public/question-assets/pde/*.png"]

  RawGuide --> NormGuide["2. normalized/pde_exam_guide.json"]
  RawBank --> NormBank["3. normalized/pde_questions.jsonl"]
  Exhibits --> NormBank

  NormGuide --> Mapper["Domain & Objective Mapper"]
  NormBank --> Mapper
  Mapper --> Mapped["4. mapped/pde_domain_mappings.jsonl"]
  Mapper --> Report["4b. reports/pde_mapping_report.md + .json"]

  NormGuide --> BankJson["5. processed/pde_bank.json (import-ready)"]
  NormBank --> BankJson
  Mapped --> BankJson
  BankJson --> Importer["scripts/import-pde.ts -> Prisma (SQLite / Neon)"]
```

**Format Rationale:**
- **Raw layer (`JSON`):** Stores page-level PyMuPDF text blocks with bounding boxes `(x0, y0, x1, y1)` and image metadata (`xref`, `width`, `height`, `bbox`, `sha256`). Enables full source traceability and re-parsing without re-reading the PDF.
- **Normalized Exam Guide (`JSON`):** Preserves the exact 3-level hierarchy (`sections[] -> objectives[] -> considerations[]`, including nested sub-considerations under `2.2`) plus SHA-256 of the source PDF.
- **Normalized Question Bank (`JSONL` — one JSON object per line, 469 lines):** Ideal for diffing, streaming validation, git-friendly inspection of individual questions, and flagging anomalies per record without corrupting the whole file.
- **Domain Mapping Output (`JSONL` — 469 lines):** Cleanly separates immutable extracted question text from classification/mapping outputs so mappings can be iterated, reviewed, and re-validated independently of extraction.
- **Final Import Bundle (`pde_bank.json`):** Conforms to the existing `Bank` contract consumed by the offline importer (`taxonomy`, `concepts`, `sources`, `duplicate_pairs`, `report`), ensuring seamless reuse of `lib/canonicalize.ts`, `lib/review-queue.ts`, and `lib/versions.ts`.

### 6.2 Reproducibility

All extraction scripts live in `scripts/pde/` (local Python using the existing `../.venv/bin/python` and PyMuPDF — **zero new dependencies** and **zero paid external APIs**):
- `scripts/pde/extract_guide.py` -> produces `data/pde/normalized/pde_exam_guide.json`
- `scripts/pde/extract_questions.py` -> produces `data/pde/normalized/pde_questions.jsonl` + `public/question-assets/pde/*` + `data/pde/reports/extraction_validation.json`
- `scripts/pde/map_domains.py` -> produces `data/pde/mapped/pde_domain_mappings.jsonl` + `data/pde/reports/mapping_validation.md`
- `scripts/pde/build_bank.py` -> combines guide + questions + mappings + intra-PDF dedupe into `data/pde/processed/pde_bank.json`

---

## 7. PDE Examination Guide Structure

Extracted directly from `/Users/anand/Desktop/Anand/PMLE Prep Anand /professional_data_engineer_exam_guide_english.pdf`:

- **Section 1: Designing data processing systems (`~22%` of the exam)**
  - `1.1` Designing for security and compliance (Cloud IAM, org policies, encryption/KMS, PII privacy, regional data sovereignty, legal/regulatory compliance, project/dataset/table governance, multi-environment dev vs. prod)
  - `1.2` Designing for reliability and fidelity (preparing/cleaning with Dataform, Dataflow, Cloud Data Fusion, LLM query generation; monitoring & orchestration; DR & fault tolerance; ACID vs. availability; data validation)
  - `1.3` Designing for flexibility and portability (mapping business requirements, multi-cloud & data residency portability, data staging/cataloging/profiling/discovery)
  - `1.4` Designing data migrations (stakeholder/process analysis, migration & validation using BigQuery Data Transfer Service, Database Migration Service, Transfer Appliance, GCP networking, Datastream)
- **Section 2: Ingesting and processing the data (`~25%` of the exam)**
  - `2.1` Planning the data pipelines (sources & sinks, transformation & orchestration logic, networking fundamentals, data encryption)
  - `2.2` Building the pipelines (data cleansing; Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop, Apache Kafka; Batch & Streaming transformations including windowing, late-arriving data, processing logic, AI data enrichment; data acquisition/import; integrating new sources)
  - `2.3` Deploying and operationalizing the pipelines (Cloud Composer, Workflows, CI/CD)
- **Section 3: Storing the data (`~20%` of the exam)**
  - `3.1` Selecting storage systems (access patterns; BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore; storage costs & performance; lifecycle management)
  - `3.2` Planning for using a data warehouse (data modeling, normalization vs. denormalization, mapping business requirements, access-pattern architecture)
  - `3.3` Using a data lake (discovery, access, cost controls, processing, monitoring)
  - `3.4` Designing for a data platform (Dataplex, Dataplex Catalog, BigQuery, Cloud Storage; federated governance for distributed systems)
- **Section 4: Preparing and using data for analysis (`~15%` of the exam)**
  - `4.1` Preparing data for visualization (connecting BI tools, precalculating fields, BigQuery BI Engine & materialized views, troubleshooting slow queries, security/data masking/IAM/Cloud DLP)
  - `4.2` Preparing data for AI and ML (feature engineering, training & serving ML models e.g. BigQuery ML; preparing unstructured data for embeddings and RAG)
  - `4.3` Sharing data (sharing rules, publishing datasets, publishing reports/visualizations, BigQuery sharing / Analytics Hub)
- **Section 5: Maintaining and automating data workloads (`~18%` of the exam)**
  - `5.1` Optimizing resources (minimizing costs, ensuring business-critical capacity, persistent vs. ephemeral/job-based Dataproc clusters)
  - `5.2` Designing automation and repeatability (Cloud Composer DAGs, repeatable scheduling & orchestration)
  - `5.3` Organizing workloads based on business requirements (BigQuery Editions & reservations, interactive vs. batch query jobs)
  - `5.4` Monitoring and troubleshooting processes (Cloud Monitoring, Cloud Logging, BigQuery admin panel, planned usage, troubleshooting errors/billing/quotas, managing jobs/queries/reservations)
  - `5.5` Maintaining awareness of failures and mitigating impact (fault tolerance & restarts, multi-region/zone jobs, data corruption/missing data, replication & failover e.g. Cloud SQL, Redis clusters)

**Weight Sum:** `22 + 25 + 20 + 15 + 18 = 100%` (exact).

---

## 8. Question Bank Extraction Strategy

### 8.1 Step-by-Step Extraction Algorithm (`scripts/pde/extract_questions.py`)

1. **Page Range:** Process pages `4..429` (skip cover/marketing pages `1..3` and closing page `430`).
2. **Coordinate-Sorted Text Reconstruction:**
   - Extract text blocks via `page.get_text("blocks")` (text blocks only, `block_type == 0`), sort by `(round(y0, 1), round(x0, 1))`.
   - Strip standalone `CertyIQ` header lines while preserving `[[PAGE:N]]` markers so every question records exact `page_start` and `page_end`.
3. **Exhibit Image Extraction:**
   - Iterate `page.get_image_info(xrefs=True)`.
   - Exclude decorative card frames (`width in (557, 535)` or `width < 20` or `height < 20`).
   - For each remaining image (17 verified real exhibits), extract raw bytes via `doc.extract_image(xref)`, save deterministically as `public/question-assets/pde/p{page}_img{idx}.{ext}`, and associate it with the question active at that `(page, y0)` coordinate.
   - Inject `[[img:k]]` at the corresponding position in the stem (or attach to explanation if `y0` falls after `Explanation:`).
4. **Question Segmentation:**
   - Split stream on `(?m)^Question:\s*(\d+)\s*$`.
   - Verify exact contiguous sequence `1..469`.
5. **Field Parsing (Strict Verbatim Preservation):**
   - Split at the **first** `(?m)^Explanation:\s*` into `question_block` and `explanation_text`.
   - Within `question_block`, split at the **last** `(?m)^Answer:\s*(.+)$` into `stem_and_options` and `raw_answer`.
   - Parse options within `stem_and_options` using `(?m)^([A-H])\.\s*` (handling both Q1–Q205 `A. ` and Q206–Q469 `A.`).
   - Parse `answer_labels` from `raw_answer`: handle single letters (`C`), concatenated multi-select (`BDE`), and comma/space-separated (`A, B`). Detect `multi_select = len(answer_labels) > 1` or stem containing `Choose two|three|2|3`.
   - Preserve original wording, SQL/code indentation, special characters, and URLs verbatim. Do NOT rewrite or silently fix typos.
6. **Per-Record Schema (`pde_questions.jsonl`):**
   - `source_qnum`, `source_key` (`"pdf:<n>"`), `page_start`, `page_end`, `stem`, `options` (`[{label, text}]`), `question_type` (`"single_select" | "multi_select"`), `select_count`, `answer_raw`, `answer_labels`, `explanation`, `images` (`[{local, remote, placement, page}]`), `content_hash`, `stem_hash`, `issues` (`string[]`), `extraction_confidence` (`0..1`), `raw_text`.

### 8.2 Automated Extraction Validation Gates

The script MUST fail/flag any record violating:
- Total extracted count `!= 469` or any gap/duplicate in `1..469`.
- Empty stem or stem `< 20` characters.
- Fewer than 4 options or non-sequential option letters (e.g., `Q88`, `Q224` -> flagged for manual verification).
- Empty `answer_labels` or any answer label not present in the question's parsed options (e.g., `Q88` where `Answer: D` is missing from broken options -> flagged).
- `multi_select` stem count disagrees with `len(answer_labels)`.
- Empty explanation (e.g., `Q243` -> flagged).
- Unmatched exhibit reference (e.g., `Q15` mentions visual/table -> flagged for manual check).

---

## 9. Question-to-Domain Mapping Methodology

### 9.1 Mapping Principles

- **Primary Domain + Objective Assignment:** Assign **exactly one primary objective** (e.g., `3.1`) — which deterministically sets `domainNumber` (`3`) via `lib/canonicalize.ts` — plus optional `secondary_objectives` when a question genuinely spans two objectives (e.g., Dataflow streaming `2.2` writing to BigQuery partitioned tables `3.2`).
- **Context-First Classification (No Simplistic Keyword Matching):**
  - Example: A question mentioning **BigQuery** could belong to:
    - `1.1` (authorized views, column-level security, CMEK, dataset governance)
    - `1.4` (BigQuery Data Transfer Service migration)
    - `3.1` / `3.2` (choosing BigQuery vs. Bigtable/Spanner, partitioning & clustering, schema normalization)
    - `4.1` (BI Engine, materialized views for Looker/Data Studio, query performance troubleshooting)
    - `4.2` (BigQuery ML training/serving, embeddings/RAG)
    - `4.3` (Analytics Hub / dataset sharing)
    - `5.3` / `5.4` (BigQuery Editions, slot reservations, `INFORMATION_SCHEMA.JOBS`, billing/quotas)
  - The mapper MUST weigh **what decision/problem the question stem and correct answer + explanation are actually testing**, not merely which GCP product name appears most often.
- **No Artificial Weight-Matching:** Never distort domain assignments to force the question bank to match the official `22/25/20/15/18%` exam weights. Official weights are stored on `ExamDomain.weightPercent`; actual bank share is computed dynamically by `lib/blueprint.ts`.

### 9.2 Multi-Stage Semantic Mapping Workflow (Cost-Efficient, No Paid External APIs)

Local TF-IDF and intent-weighted scoring is useful for candidate generation, but **must not be treated as sufficient evidence of semantic correctness**, and a high TF-IDF score must **never** be automatically interpreted as high semantic confidence.

1. **Structured Competency Rubric:** Build a rich, local rubric from the 19 official PDE objectives and their considerations (distinguishing intent phrases like "reduce bytes scanned / partitioning" -> `3.2`/`4.1`, "slot reservations / Editions" -> `5.3`, "execution graph / slow JOIN" -> `4.1`/`5.4`, "IAM / CMEK / DLP / PII / sovereignty" -> `1.1`, "windowing / watermarks / late data / sideOutput" -> `2.2`, "Composer DAGs / Workflows" -> `2.3`/`5.2`, "Dataplex / federated governance" -> `3.4`, "overfitting / dropout / BigQuery ML / RAG" -> `4.2`).
2. **Pass 1 — Local Candidate Generation (`scripts/pde/map_domains.py`):**
   - Score each of the **469** questions using stem + all options + source-provided answer + explanation against the 19-objective competency rubric (TF-IDF + intent-weighted phrase scoring) to produce **top-3 candidate objectives**, alignment score, and initial rationale.
   - Mark all Pass 1 outputs with `mapping_provenance: "algorithmically_suggested"` (never promoted directly to verified status without semantic review).
3. **Pass 2 — Contextual Semantic Evaluation (Controlled Local Batches via Cursor):**
   - Evaluate the complete question, all answer options, source-provided answer, and explanation in the context of the official PDE exam guide in controlled batches (e.g., 20–25 questions per batch) using Cursor's available model capabilities — requiring **zero personal external AI APIs**.
   - Assign **exactly one primary objective** (`1.1`–`5.5`) per question, derive `primary_domain_number` deterministically from that objective, and assign `secondary_objective_codes` only when genuinely justified.
   - Upgrade reviewed records to `mapping_provenance: "ai_semantic_review"` with explicit semantic rationale and guide evidence. (This label was `semantically_reviewed` until 2026-11-28; it was renamed because the review is AI-assisted, not human verification.)
4. **Pass 3 — Targeted Review of Ambiguous, Low-Confidence, and Legacy Questions:**
   - Review (AI-assisted, in Cursor) and resolve every question with low confidence, close top-2 objective margin, cross-domain ambiguity, or legacy/retired content (e.g., retired TensorFlow neural-network questions like Q1–Q2, `Flowlogistic`, `MJTelco`).
   - Note on **retired ML/TensorFlow questions in the PDE bank** (e.g., Q1 Dropout overfitting, Q2 continual retraining): Under the current PDE guide, ML-related questions map to **`4.2` (Preparing data for AI and ML)**, and legacy items (e.g., Google Data Studio 360, Stackdriver, Cloud ML Engine, Flowlogistic/MJTelco) are additionally tagged in `legacyStatus` / `legacyNotes` so learners see the same transparent "possibly outdated" badge that PMLE provides.
   - Mark resolved items as `mapping_provenance: "ai_targeted_review"` (formerly `manually_verified`; renamed 2026-11-28 because it is AI-assisted review, not human verification); leave genuinely unresolvable items as `mapping_provenance: "unresolved"` rather than forcing an arbitrary domain.
5. **Pass 4 — Independent Stratified Audit of High-Confidence Mappings:**
   - Independently audit a representative sample (e.g., 10–15% stratified across all 5 domains) of high-confidence mappings to verify precision and detect systematic misclassification bias. Record audited items as `ai_targeted_review`.
6. **Mapping Output Record (`data/pde/mapped/pde_domain_mappings.jsonl` — all 469 entries):**
   - Every one of the **469** original source questions (`pdf:1`..`pdf:469`) has a traceable primary mapping record containing:
   - `source_qnum`, `source_key`, `primary_domain_number`, `primary_domain_title`, `primary_objective_code`, `secondary_objective_codes`, `topic`, `subtopic`, `alignment_score`, `alignment_band`, `confidence`, `confidence_value`, `mapping_provenance` (`algorithmically_suggested` | `ai_semantic_review` | `ai_targeted_review` | `unresolved`), `rationale`, `guide_evidence`, `status` (`mapped` | `manual` | `needs_review` | `unmapped`), `legacy_status`, `legacy_hits`.

---

## 10. Mapping Validation and Data Quality Strategy

Before draft import and publication, generate `data/pde/reports/pde_mapping_report.md` (and `.json`) and `data/pde/reports/pde_answer_verification_report.md` containing:

- **Completeness Audit:** Total PDF questions (`469`), extracted (`469`), learner-visible canonical questions (`469`, 1:1 with source occurrences by default), candidate duplicate pairs flagged as `pending` (`~13` pairs for admin visibility without hiding questions), mapped count (`469` traceable source mappings), unmapped count (target: `0` unexplained unmapped).
- **Mapping Provenance Breakdown (Mandatory):** Separate counts and percentages of:
  - `algorithmically_suggested` (Pass 1 only)
  - `ai_semantic_review` (Pass 2 contextual batch evaluation)
  - `ai_targeted_review` (Pass 3 ambiguous resolution + Pass 4 stratified high-confidence audit, including audit agreement rate per domain)
  - `unresolved` (explicitly listed for review)
- **Confidence Breakdown:** Counts and percentages of `high`, `medium`, and `low` semantic confidence mappings (decoupled from raw TF-IDF score).
- **Domain Distribution vs. Official Weights:** Side-by-side table of actual mapped question count and bank share (%) vs. official PDE guide weight (`22%`, `25%`, `20%`, `15%`, `18%`), plus computed Blueprint Distribution Alignment (BDA) score using the exact formula from `lib/blueprint.ts`. Domain assignments must **never** be artificially adjusted to match official weights.
- **Objective Coverage:** Count of questions per objective (`1.1`–`5.5`), explicitly highlighting any zero-question or under-represented objectives (e.g., newer objectives like `4.2` RAG/embeddings or `3.4` Dataplex federated governance).
- **Answer Verification & Anomaly Log:** Explicit accounting of `Q88` (mangled options), `Q224` (`G` option label), `Q243` (empty explanation text), `Q15` (visual reference), the 17 exhibit images, all detected answer-vs-explanation contradictions or suspect keys (marked `contested`), and all legacy/deprecated-service questions.
- **Cross-Consistency Check:** Verify that candidate duplicate pairs receive consistent primary domain and objective assignments.

---

## 11. Recommended Multi-Certification Architecture

### 11.1 Comparison of Database Approaches

- **Approach 1: Separate Tables per Certification (`PdeQuestion`, `PdeDomain`, `PdeAttempt`, etc.)**
  - *Verdict: Rejected.* Duplicates all 17 content/activity tables per certification, forces branching queries in every Server Component and Server Action, breaks shared analytics/mock/backup pipelines, and requires schema migrations for every future Google certification (PCA, ACE, PCSE, etc.).
- **Approach 2: Shared Normalized Tables with Certification & Version Relationships (Existing Schema)**
  - *Verdict: Strongly Recommended (and Already Implemented).*
  - Normalization & Integrity: Composite keys `(versionId, number)`, `(versionId, code)`, `(versionId, id)` make cross-certification data leakage structurally impossible.
  - Scalability: Adding PDE (and future certifications like PCA or ACE) requires **zero schema migrations** — only inserting a `Certification` row and a `ContentVersion` graph.
  - Query Simplicity & Prisma Compatibility: Every existing loader (`loadQuestionRows`, `loadAnalytics`, `loadPublishedQuality`, `loadHomeCards`, `loadVersionHistory`) already filters cleanly by `versionId`.
  - Performance: Existing indexes (`@@index([versionId, active, domainNumber])`, `@@index([userId, versionId, status])`, `@@index([userId, questionId, createdAt])`) keep both SQLite and Neon PostgreSQL fast at ~808 combined questions (339 PMLE + 469 PDE).

### 11.2 Known Architectural Nuance: `Setting` Scope

- `Setting` (`@@id([userId, key])`) stores `examDate`, `dailyHours`, `mockCount`, `mockMinutes`, etc., **per user**, not per certification.
- **Decision for PDE Phase 1:** Keep `Setting` unchanged (zero schema migration, zero risk to PMLE). If a user studies both PMLE and PDE simultaneously and wants separate exam dates per certification, a future non-breaking enhancement can key cert-specific settings as `examDate:<certSlug>` inside the existing `Setting.key` column with fallback to `examDate` — still requiring zero schema changes.

---

## 12. Proposed Database Schema and ER Relationships

**Schema Changes Required: NONE.** Both `prisma/schema.prisma` (SQLite) and `prisma/postgres/schema.prisma` (PostgreSQL) already support PDE completely.

```mermaid
erDiagram
  Certification ||--o{ ContentVersion : "versions"
  Certification |o--o| ContentVersion : "currentVersion"
  ContentVersion ||--o{ ExamDomain : "domains"
  ExamDomain ||--o{ ExamObjective : "objectives"
  ContentVersion ||--o{ TheoryConcept : "concepts"
  ContentVersion ||--o{ QuestionSource : "sources"
  QuestionSource ||--o{ SourceOccurrence : "occurrences"
  ContentVersion ||--o{ CanonicalQuestion : "questions"
  CanonicalQuestion ||--o{ SourceOccurrence : "members"
  CanonicalQuestion ||--o{ AnswerOption : "options"
  CanonicalQuestion ||--o{ AnswerClaim : "claims"
  CanonicalQuestion ||--o{ Explanation : "explanations"
  CanonicalQuestion ||--o{ QuestionObjectiveMapping : "objectiveMappings"
  ExamObjective ||--o{ QuestionObjectiveMapping : "mappings"
  CanonicalQuestion ||--o{ QuestionTopic : "topics"
  TheoryConcept ||--o{ QuestionTopic : "questions"

  User ||--o{ QuestionAttempt : "attempts"
  CanonicalQuestion ||--o{ QuestionAttempt : "attempts"
  User ||--o{ QuestionFlag : "flags"
  CanonicalQuestion ||--o{ QuestionFlag : "flags"
  User ||--o{ QuestionNote : "notes"
  CanonicalQuestion ||--o{ QuestionNote : "notes"
  User ||--o{ PracticeSession : "sessions"
  ContentVersion ||--o{ PracticeSession : "sessions"
  PracticeSession ||--o{ SessionQuestion : "questions"
  User ||--o{ TheoryProgress : "theory"
  TheoryConcept ||--o{ TheoryProgress : "progress"
  User ||--o{ StudyTaskCompletion : "studyTasks"
  ContentVersion ||--o{ StudyTaskCompletion : "studyTasks"
```

### PDE Seed Record Blueprint (Representative Data Values)

- **`Certification` (upsert on `slug: "pde"`):**
  - `slug`: `"pde"`
  - `code`: `"PDE"`
  - `name`: `"Professional Data Engineer"`
  - `provider`: `"Google Cloud"`
  - `description`: `"Design, build, operationalize, secure, and monitor data processing systems and data platforms on Google Cloud."`
  - `status`: `"active"`
- **`ContentVersion`:**
  - `id`: `"ver_pde_2026"`
  - `label`: `"2026"` *(internal application content-version label — distinct from the unstated official Google guide effective date and the `2026-09-23` CertyIQ PDF compilation date)*
  - `status`: `"draft"` -> `"review"` -> `"published"` (strictly separated operations: import creates/updates `"draft"` only; explicit authorization invokes `submitForReview` + `publishVersion` in `lib/versions.ts`)
  - `guideTitle`: `"Official Professional Data Engineer Certification Exam Guide"` *(no invented effective date)*
- **`QuestionSource`:**
  - `id`: `"pdf"`, `name`: `"CertyIQ PDE Question Bank PDF (Third-Party)"`, `kind`: `"pdf"`, `fileName`: `"professional-data-engineer (1).pdf"`, `declaredCount`: `469`, `extractedCount`: `469`
- **`ExamDomain`:** 5 rows (`number: 1..5`, `weightPercent: 22, 25, 20, 15, 18`)
- **`ExamObjective`:** 19 rows (`1.1`..`5.5`) with full `considerations` JSON arrays from the official guide
- **`SourceOccurrence` vs. `CanonicalQuestion` (All 469 Entries Preserved):**
  - **Original source-question records (`SourceOccurrence`):** All **469** rows (`pdf:1`..`pdf:469`), preserving original wording, options, answer, explanation, and `page`/`pageEnd` references.
  - **Canonical question records (`CanonicalQuestion`):** **469 active rows** (`Q-0001`..`Q-0469`), 1:1 with `SourceOccurrence` by default. Intra-PDF candidate duplicate pairs (~13 pairs) are stored in `DuplicateCandidate` with `status: "pending"` (never `"auto_confirmed"`), so `lib/canonicalize.ts` (`buildGroups`) does **not** merge or hide any entry unless an explicit future product decision approves a verbatim-identical merge (in which case both `SourceOccurrence` rows still remain retained under the surviving canonical).
  - **Learner-visible questions:** **469** accessible questions in `/c/pde/questions`.
- **`AnswerClaim` & Verification Provenance (Zero Schema Migrations):**
  - Every extracted answer is stored verbatim in `AnswerClaim` (`kind: "pdf_key"`, `sourceKey: "pdf:<qnum>"`) with provenance tied to `QuestionSource` (third-party CertyIQ PDF), never represented as Google-official or independently verified.
  - **Standard internally consistent PDE questions (`verification: "source_key"`):** Usable for practice and mock scoring via existing `isGradable()`, but surfaced transparently as **unverified third-party source key** (not Google-endorsed) in `VerificationBadge`, `QuestionCard` feedback, and analytics breakdowns (`QuestionAttempt.verificationAtTime`).
  - **Contradictory, suspect, or malformed answers (e.g., `Q88` broken options, or any explanation contradicting its printed answer):** Recorded with `incomplete: true` or a flagged review issue so `computeVerification()` assigns `verification: "contested"` (`isGradable() === false` by default). `gradeAnswer()` (`lib/grading.ts`) still lets learners practice these questions with **provisional feedback** (`outcome: "ungraded"`, `provisionalOutcome`) without polluting graded accuracy metrics. Questions are never automatically discarded.
  - **Outdated GCP services:** Tagged in existing `legacyStatus` / `legacyNotes` (rendering `LegacyBadge`) while preserving the question verbatim.
- **`Explanation`:** `kind: "source"`, `verification: "source_provided"`, `explKey: "pdf:<qnum>:source"`, `content: <original PDF explanation>` (and **zero** `kind: "community"` rows), transparently labelled in the UI as a third-party source-provided explanation.
- **`TheoryConcept` (Optional but Recommended):** Seed atomic PDE theory concepts derived from the 19 official objectives so the **Theory Checklist**, **Dashboard "Revise next"**, and **Study Plan** work at full parity with PMLE (see Section 15.2).

---

## 13. PMLE Backward Compatibility and Migration Strategy

Because **no schema migration is required**, PMLE backward compatibility is extraordinarily safe:

1. **Zero DDL Changes:** Neither `prisma/migrations/` (SQLite) nor `prisma/postgres/migrations/` (PostgreSQL) is modified.
2. **Pre-Seed Database Backup:** Before seeding PDE into local SQLite or production Neon, take a snapshot (SQLite file copy; Neon branch or `pg_dump` snapshot).
3. **PMLE Immutability Guarantee:**
   - All PDE rows are inserted strictly under `certificationId` of `slug = "pde"` and `versionId = "ver_pde_2026"`.
   - `ver_pmle_2026` (339 questions, 6 domains, 149 theory concepts, all existing `QuestionAttempt`, `QuestionFlag`, `QuestionNote`, `PracticeSession`, `TheoryProgress`, `StudyTaskCompletion` rows) is never touched.
   - Verify PMLE's stored `ContentVersion.fingerprint` before and after PDE seeding (must remain byte-for-byte identical).
4. **Handling Existing Unpublished `PDE` Row on Neon & Separated Publication Gate:**
   - `docs/CURRENT_STATE.md` notes an unpublished `PDE` row already exists on production Neon.
   - The offline import script must inspect the existing `Certification` row for `slug: "pde"`, upsert its metadata (`name`, `description`, `provider`, `status: "active"`), create `ver_pde_2026` strictly as a **`draft`**, import all 469 PDE questions, and run `rebuildCanonicals` + `refreshReviewQueue` + `refreshVersionStats`. **Import must never auto-publish.**
   - Publication to production Neon is a **separate, explicitly authorized operation** requiring: (a) a verified Neon backup/recovery point, (b) a successful preflight check (confirming PMLE `ver_pmle_2026` integrity and PDE draft readiness), (c) passing data-quality, database, functional, and regression tests, and (d) explicit human publication approval before invoking `submitForReview` + `publishVersion`.
5. **Instant Rollback:**
   - If any issue is discovered after publishing PDE, rollback is a single non-destructive update: set `Certification.currentVersionId = null` (or `status = "archived"`) for `slug = "pde"` and archive `ver_pde_2026`. PMLE remains 100% unaffected.

---

## 14. PDE Backend Integration

### 14.1 Separated Offline Draft Importer & Explicit Publisher (`scripts/import-cert.ts` + `scripts/publish-cert.ts`)

`scripts/import-db.ts` currently hardcodes PMLE's two sources (`pdf` + `examprepper`) and `LEGACY_PMLE_VERSION_ID`, and supports an inline `--publish` flag used by test bootstrap. For PDE and future certifications, keep **draft import** and **publication** strictly separate operations while leaving `scripts/import-db.ts` intact for existing PMLE tests:

1. **Draft Importer (`scripts/import-cert.ts` — draft-only, never auto-publishes):**
   - Accepts `--cert pde --version ver_pde_2026 --label 2026 --bank data/pde/processed/pde_bank.json`.
   - Reads `bank.sources_meta[]` dynamically (so PDE registers only its third-party `"pdf"` source).
   - Writes `DuplicateCandidate` rows with `status: "pending"` (preserving all 469 questions as distinct active `CanonicalQuestion` records).
   - Reuses existing core library functions verbatim:
     - `rebuildCanonicals(db, { versionId })` (`lib/canonicalize.ts`)
     - `refreshReviewQueue(db, versionId, { runId })` (`lib/review-queue.ts`)
     - `refreshVersionStats(db, versionId, { hashes: true })` (`lib/versions.ts`)
     - `ensureFingerprints(db)` (`lib/versions.ts`)
   - Writes PDE-specific import reports to `data/pde/reports/import_report.json` and `.md` (does not overwrite PMLE's `data/reports/import_report.*`).
   - Leaves `ContentVersion.status = "draft"` so automated validation, testing, and human review occur **before** publication.
2. **Explicit Publication CLI (`scripts/publish-cert.ts` — separate authorized step):**
   - Accepts `--version ver_pde_2026 --actor <email> --confirm-publish`.
   - Runs preflight assertions (draft exists, `questionCount === 469`, zero unresolved blocking errors, PMLE `ver_pmle_2026` fingerprint unchanged).
   - Invokes `submitForReview(db, versionId, actor)` -> fingerprint verification -> `publishVersion(db, versionId, actor)` (`lib/versions.ts`).

### 14.2 Minor Backend Checks & Adjustments

- **`lib/canonicalize.ts:193` (Multi-select regex):** Currently `/\(choose (two|three|2|3)\.?\)/i`. PDE questions sometimes write `Choose two.` without parentheses. Extend to `/\(?choose\s+(two|three|four|2|3|4)\.?\)?/i` (also backed by `v.correct.length` and `keyLens`).
- **`lib/verification.ts` & `lib/grading.ts` (Answer Provenance & Verification Transparency — Zero Schema Migrations):**
  - Inspecting `lib/verification.ts` confirms `source_key` currently displays `"Single-source key"` (`"Only one source provides a key, and nothing contradicts it."`) and is treated as gradable by `isGradable()`, while `contested` produces provisional-only feedback via `gradeAnswer()` (`outcome: "ungraded"`, `isCorrect: null`, `provisionalOutcome` preserved for practice).
  - **Refinement (no schema change):**
    1. Clarify `VERIFICATION_LABEL["source_key"]` / `VERIFICATION_HELP["source_key"]` (e.g., `"Source key (unverified)"` / `"Provided by a single third-party source; not independently verified or officially endorsed."`) so learners and analytics never confuse third-party CertyIQ keys with Google-verified answers.
    2. In `components/question-card.tsx`, when `data.verification === "source_key"`, display `"Source-provided answer (unverified): X"` instead of an unqualified `"Correct answer: X"`, and show a subtle provenance note on the Explanation header (`"Source-provided explanation (third-party)"`).
    3. For any PDE question where offline validation detects a broken key (`Q88`), answer-vs-explanation contradiction, or suspect answer, mark the claim `incomplete: true` / contested so `computeVerification()` assigns `verification: "contested"`. Learners can still practice these questions with provisional feedback (`lib/grading.ts`), and `analytics` (`lib/analytics.ts`) excludes them from authoritative graded accuracy unless the user explicitly enables `gradeContested`.
    4. In `lib/analytics.ts` / Analytics UI, surface a brief transparency note when graded attempts include `source_key` (unverified third-party) questions (using the already-stored `QuestionAttempt.verificationAtTime` column).
- **`app/api/exhibit/route.ts` & `lib/exhibits.ts`:** Verify that local paths `public/question-assets/pde/...` pass the existing path-confinement check (`public/question-assets/`). Already compatible!
- **`app/api/pdf/route.ts`:** Admin PDF viewer falls back to `data/raw/pdf/` when `UploadedFile` is null. Confirm where the PDE PDF should be placed if admins want `/api/pdf?v=ver_pde_2026&s=pdf` to stream it (e.g., copy to `data/raw/pdf/professional-data-engineer.pdf` and set `QuestionSource.fileName` accordingly).
- **`BLUEPRINT_VERIFIED_WEIGHTS` & `scripts/verify-exam-weights.ts`:**
  - Run `npx tsx scripts/verify-exam-weights.ts --guide "../professional_data_engineer_exam_guide_english.pdf" --cert pde --sections 5`.
  - Append `;ver_pde_2026=22,25,20,15,18` to `BLUEPRINT_VERIFIED_WEIGHTS` in `.env` / production environment so Exam Coverage & Quality displays the verified Blueprint Distribution Alignment score for PDE alongside PMLE.

---

## 15. PDE Frontend Integration

### 15.1 Reusable Pages (Zero Redesign Required)

All pages under `app/(portal)/c/[cert]/` already accept `params.cert`, resolve `version` via `certPage(params)`, and pass `CertProvider` context to shared components:
- `/c/pde` (Dashboard)
- `/c/pde/questions` & `/c/pde/questions/[code]` (All Questions & Question Detail)
- `/c/pde/review`, `/c/pde/flagged`, `/c/pde/incorrect`, `/c/pde/bookmarks`
- `/c/pde/practice` & `/c/pde/practice/[id]`
- `/c/pde/mock` & `/c/pde/mock/[id]`
- `/c/pde/blueprint` (Exam Blueprint with PDE's 5 domains, weights `22/25/20/15/18%`, and 19 objectives)
- `/c/pde/analytics` (Certification-scoped analytics)
- `/c/pde/plan` (Study Plan)
- `/c/pde/theory` & `/c/pde/theory/[id]` (Theory Checklist)
- `/c/pde/history` (Version History)
- `/c/pde/data-quality` (Admin-only read-only Exam Coverage & Quality)

### 15.2 Small Mandatory & Recommended Frontend Adjustments

1. **Mandatory Bug Fix (`app/(portal)/c/[cert]/theory/page.tsx:65`):**
   - Current: `domain: dom >= 1 && dom <= 6 ? dom : null`
   - Change to: `domain: domains.some((d) => d.number === dom) ? dom : null` (so domain query validation matches any certification's actual domain count).
2. **Theory Concepts Decision (Recommended):**
   - `Dashboard` (`app/(portal)/c/[cert]/page.tsx`), `Theory Checklist`, `Analytics` (`revisionQueue`), and `Study Plan` all read `TheoryConcept` rows.
   - If PDE has 0 `TheoryConcept` rows, all pages still render without crashing, but Theory shows `0/0` and "Revise next" is empty.
   - **Recommendation:** Derive a clean initial set of ~60–80 atomic PDE `TheoryConcept` rows directly from the official PDE Exam Guide's 19 objectives and considerations (one concept per bullet/consideration, `guideStatus: "explicit"`), so PDE has full feature parity with PMLE across Dashboard, Theory Checklist, Analytics, and Study Plan.
3. **Domain Color Palette (`lib/utils.ts`):**
   - Verify `domainColor(number)` supports domains `1..5` cleanly (it already supports `1..6`).

---

## 16. Certification Card and Navigation

- **Certification Home (`app/(portal)/(home)/page.tsx`):**
  - `loadHomeCards(user)` queries `prisma.certification.findMany({ where: { status: "active", currentVersion: { status: "published" } }, orderBy: [{ createdAt: "asc" }, { code: "asc" }] })`.
  - Once `ver_pde_2026` is published and set as `Certification.currentVersionId`, the **Google Cloud — Professional Data Engineer (`PDE`)** card renders automatically beside **PMLE** with:
    - Badge `PDE`, provider `Google Cloud`, full title `Professional Data Engineer`
    - Description
    - Version `2026`, publish date, question count (`469 questions`)
    - Independent user progress bar (`X of Y questions attempted`), accuracy, theory progress, last studied timestamp
    - `Start` / `Continue` primary CTA linking to `/c/pde`
  - Notice `cards.length === 1` empty state (`"No other certifications yet"`) automatically disappears once 2 certifications are published!
- **Sidebar (`components/sidebar.tsx`):**
  - Automatically displays `PDE` context, PDE-scoped counts (`all`, `marked`, `flagged`, `incorrect`, `bookmarked`), and `"All certifications"` link back to `/` to switch seamlessly between PMLE and PDE.

---

## 17. Question Explanation Implementation

### 17.1 Existing Implementation Inspection

Investigation of `prisma/schema.prisma`, `lib/canonicalize.ts`, `lib/question-data.ts`, and `components/question-card.tsx` confirms **an explanation system already exists**:

- **Database (`Explanation` model):** Stores `kind` (`"source"` | `"community"` | `"supplemental"`), `content`, `verification` (`"source_provided"` | `"community_unverified"` | `"ai_generated_unverified"`), `upvotes`, `sourceUrl`.
- **Canonicalization (`lib/canonicalize.ts:184–190`):**
  - Automatically creates `kind: "source"`, `verification: "source_provided"` rows from `SourceOccurrence.explanation`.
  - Automatically creates `kind: "community"`, `verification: "community_unverified"` rows from `SourceOccurrence.discussion`.
- **Frontend (`components/question-card.tsx:375–405`):**
  - `Explanations` renders inside the `showAnswer` feedback panel (shown after submitting an answer or clicking **Reveal answer**).
  - Filters `source = data.explanations.filter(e => e.kind === "source")` and renders each under **"Source explanation"** using `<p className="prose-q text-[13px] text-fg-2">` (`.prose-q` in `app/globals.css` applies `white-space: pre-wrap; line-height: 1.65`).
  - Filters `community = data.explanations.filter(e => e.kind === "community")` and **only** renders the Community discussion `<details>` section when `community.length > 0`.

### 17.2 Required Behaviour & Small Polish

- **For PDE:** Seed `SourceOccurrence.explanation` with the extracted original explanation and `discussion: []`. `QuestionCard` will automatically show the PDE explanation and omit the Community discussion section.
- **For PMLE:** Untouched — PMLE continues to have `discussion` rows (`kind: "community"`) and zero `source` explanations, preserving its exact Community Forum behaviour.
- **Recommended Small UI Polish in `components/question-card.tsx` (`Explanations`):**
  1. When `source.length > 0`, render the section inside a subtle bordered container matching the existing card design system (`rounded-lg border border-line bg-surface-2/40 p-3.5`) with heading **"Explanation"** so long multi-paragraph PDE explanations (often 150–300 words with URLs and option breakdowns) read cleanly.
  2. Safely auto-link `https://...` URLs inside source explanations (`rel="noopener noreferrer" target="_blank"`) or keep plain text with `break-words` so long GCP documentation URLs (present in 339 PDE explanations) never overflow mobile layouts.
  3. Preserve inline code/SQL readability (`.prose-q` already preserves newlines via `white-space: pre-wrap`).
  4. Do NOT alter the PMLE fallback/community rendering branch.

---

## 18. Analytics and Progress Tracking

Verified in `lib/analytics.ts` (`loadAnalytics(userId, versionId)`):
- Every query is strictly scoped to `(userId, versionId)`:
  - `loadQuestionRows(userId, versionId)`
  - `examDomain.findMany({ where: { versionId } })`
  - `examObjective.findMany({ where: { versionId } })`
  - `theoryConcept.findMany({ where: { versionId } })`
  - `questionAttempt.findMany({ where: { userId, question: { versionId } } })`
  - `practiceSession.findMany({ where: { userId, versionId, kind: "mock", status: "submitted" } })`
- Metrics automatically computed independently for PDE:
  - Total questions, attempted, unattempted, latest accuracy, first-attempt accuracy, mastered count, practice time.
  - Domain-wise coverage, accuracy, mock accuracy, and theory completion across PDE's 5 domains (`22/25/20/15/18%`).
  - Weighted readiness heuristic (`Σ (weight / wsum) × accuracy × min(1, coverage / 0.6)`).
  - Daily activity & cumulative coverage chart, mock history chart, and recent mistakes list.
- **No analytics code duplication is needed.**

---

## 19. Testing and Regression Strategy

All automated tests MUST run locally against SQLite and PGlite — **never against production Neon**.

### 19.1 Data & Extraction Validation Tests
- Verify PDE guide extraction: exact 5 domains, 19 objectives, weights `[22, 25, 20, 15, 18]`, sum `100%`, no invented official guide effective date.
- Verify PDE question extraction: exact 469 source records (`Q1`–`Q469`), 0 missing IDs, 0 duplicate IDs, **all 469 preserved as active learner-facing `CanonicalQuestion` records** (candidate duplicate pairs stored as `pending` only), all 17 exhibits extracted and linked, all flagged anomalies (`Q88`, `Q224`, `Q243`, `Q15`) and answer-vs-explanation contradictions explicitly documented.
- Verify PDE mapping: all 469 source questions have a traceable primary objective (`1.1`–`5.5`) and derived domain (`1`–`5`), 0 cross-certification objective references, provenance counts (`algorithmically_suggested`, `semantically_reviewed`, `manually_verified`, `unresolved`) audited, and stratified high-confidence audit completed across all 5 domains.
- Verify answer provenance: PDE `source_key` questions display unverified third-party provenance; contradictory/malformed answers (`contested`) return provisional feedback (`isCorrect: null`) rather than authoritative grades.
- Run `npx tsx scripts/verify-exam-weights.ts --guide "../professional_data_engineer_exam_guide_english.pdf" --cert pde --sections 5` -> must exit `0` (`PASS`).

### 19.2 Database & Isolation Tests (Vitest — SQLite + PGlite)
- Add integration tests verifying:
  - PMLE (`ver_pmle_2026`) and PDE (`ver_pde_2026`) coexist in the same DB with independent question counts, domains, and objectives.
  - Same user answering, flagging, bookmarking, and taking mocks in PDE does **not** alter PMLE counts, accuracy, analytics, or mock history (and vice versa).
  - Personal backup/restore (`/api/me/backup`, `/api/me/restore`) preserves both PMLE and PDE progress independently.
  - `loadPublishedQuality(prisma, "ver_pde_2026")` succeeds for published PDE and rejects drafts.

### 19.3 Functional & E2E Tests (Playwright)
- Certification Home (`/`) displays both **PMLE** and **PDE** cards with independent progress.
- Clicking **PDE** navigates to `/c/pde` with 5 PDE domains on Dashboard, Blueprint, and Analytics.
- `/c/pde/questions` lists PDE questions; domain filter shows only PDE's 5 domains; All/Review/Flagged/Incorrect/Bookmarks operate independently of PMLE.
- Answering a PDE question validates against the PDE key and displays the **Explanation** section with **no Community discussion** block.
- Answering a PMLE question continues to display the **Community discussion** block with zero regressions.
- Exhibit image rendering works via `/api/exhibit` for PDE questions that include diagrams.
- Admin `/c/pde/data-quality` displays verified Blueprint Distribution Alignment when `BLUEPRINT_VERIFIED_WEIGHTS` is configured; learners still receive `404`.

### 19.4 Regression Verification Commands
1. `npx tsc --noEmit`
2. `npx eslint .`
3. `DATABASE_URL="file:$PWD/data/test-base.db" npm test` (SQLite Vitest)
4. PostgreSQL Vitest via local PGlite (`--max-connections=4`, `--no-file-parallelism`)
5. `npm run build`
6. `npm run test:e2e` (Playwright)
7. `npx tsx scripts/verify-exam-weights.ts --cert pmle` AND `--cert pde`

---

## 20. Ordered Implementation Roadmap

The implementation follows a strict **8-stage lifecycle** that separates offline extraction, semantic mapping, draft import, automated verification, human review, and explicit publication authorization. **Importing never auto-publishes.**

### Phase 1: Extract & Normalize PDFs (Local Python)
- **Objective:** Deterministically extract both PDE PDFs into structured raw and normalized artifacts, preserving all 469 numbered entries verbatim and distinguishing PDF metadata dates from official guide metadata.
- **Files to Create:** `scripts/pde/extract_guide.py`, `scripts/pde/extract_questions.py`; outputs in `data/pde/raw/`, `data/pde/normalized/`, `public/question-assets/pde/`.
- **Dependencies:** None.
- **Database Implications:** None.
- **Completion Criteria:** 5 domains / 19 objectives / 100% weight extracted; 469/469 questions extracted with coordinate sorting and `A.\s*` handling; 17 real exhibits extracted and card-background JPEGs excluded; extraction validation report generated with `Q88`, `Q224`, `Q243`, `Q15` explicitly flagged.
- **Risks & Mitigation:** Missed exhibit-to-question ownership -> verify every one of the 17 images visually against its assigned question page/y-coordinate.

### Phase 2: Answer-Consistency Audit, Anomaly Flagging & Non-Destructive Duplicate Detection
- **Objective:** Audit all 469 source answers against options and explanations (identifying contradictions, suspect answers, broken options like `Q88`, non-standard labels like `Q224`, empty explanation `Q243`, and outdated GCP services) and flag ~13 intra-PDF duplicate candidates as `pending` **without** merging or removing any of the 469 entries.
- **Files to Create:** `scripts/pde/audit_answers.py`, `scripts/pde/dedupe_pde.py`, `data/pde/normalized/pde_manual_overrides.json`, `data/pde/reports/pde_answer_verification_report.md`.
- **Dependencies:** Phase 1.
- **Database Implications:** None.
- **Completion Criteria:** All 469 entries retained; contradictory/malformed answers flagged for `contested` (provisional) handling; outdated GCP services tagged in `legacyStatus`/`legacyNotes`; candidate duplicate pairs recorded with `status: "pending"` and zero false-positive pairing on `Flowlogistic` / `MJTelco`.

### Phase 3: Multi-Stage Semantic Domain & Objective Mapping + Validation Report
- **Objective:** Map all 469 PDE questions to official PDE objectives (`1.1`–`5.5`) and derived domains (`1`–`5`) via Pass 1 local candidate generation, Pass 2 contextual semantic evaluation in controlled Cursor batches, Pass 3 manual review of ambiguous/low-confidence/legacy items, and Pass 4 independent stratified audit of high-confidence mappings; generate optional PDE `TheoryConcept` list and build `pde_bank.json`.
- **Files to Create:** `scripts/pde/map_domains.py`, `scripts/pde/build_bank.py`, `data/pde/mapped/pde_domain_mappings.jsonl`, `data/pde/reports/pde_mapping_report.md`, `data/pde/processed/pde_bank.json`.
- **Dependencies:** Phase 1 & Phase 2.
- **Database Implications:** None.
- **Completion Criteria:** All 469 original source questions have a traceable primary objective & domain mapping; mapping report distinguishes `algorithmically_suggested`, `semantically_reviewed`, `manually_verified`, and `unresolved` counts; stratified high-confidence audit across all 5 domains passes; `pde_bank.json` passes schema validation.

### Phase 4: Separated Draft Importer, Explicit Publisher & Minor App Polish
- **Objective:** Implement draft-only `scripts/import-cert.ts` and separate `scripts/publish-cert.ts`, apply minor certification-agnostic fixes, and add transparent third-party answer-provenance labels in `lib/verification.ts` and `components/question-card.tsx`.
- **Files to Modify/Create:**
  - Create `scripts/import-cert.ts` (draft-only import; never auto-publishes) and `scripts/publish-cert.ts` (explicitly authorized `submitForReview` + `publishVersion`).
  - Update `lib/canonicalize.ts` (multi-select regex without mandatory parentheses).
  - Update `lib/verification.ts` & `components/question-card.tsx` (transparent unverified third-party `source_key` label/copy + clean explanation container & safe URL wrapping; PMLE community block untouched).
  - Update `app/(portal)/c/[cert]/theory/page.tsx` (dynamic domain validation instead of `<= 6`).
- **Dependencies:** Phase 3 (can be developed in parallel with Phase 3; tested against `pde_bank.json` once Phase 3 completes).
- **Database Implications:** Zero schema changes, zero migrations.
- **Completion Criteria:** `tsc --noEmit` and `eslint .` clean; `scripts/import-cert.ts` imports all 469 PDE questions into a local SQLite **`draft`** `ContentVersion` (`ver_pde_2026`) without auto-publishing.

### Phase 5: Automated Data-Quality Checks, Local Verification & Regression Suite
- **Objective:** Run automated data-quality checks against the imported PDE draft, run database/functional/regression tests on local SQLite and PGlite (including local test publication in isolated test DBs only), and verify zero PMLE regressions.
- **Files to Modify/Create:** `tests/integration/multi-cert-isolation.test.ts` (or extend existing suites), `tests/e2e/app.spec.ts`.
- **Dependencies:** Phase 3 & Phase 4.
- **Database Implications:** Local test DBs only (never production Neon).
- **Completion Criteria:** Automated checks confirm 469 active PDE questions, 0 cross-cert FKs, weight verification passes (`verify-exam-weights.ts --cert pmle` and `--cert pde`), and Vitest (SQLite + PGlite), `next build`, and Playwright e2e all pass.

### Phase 6: Human Review & Explicit Publication Authorization
- **Objective:** Review the imported PDE question bank, `pde_answer_verification_report.md`, and `pde_mapping_report.md`, and obtain explicit human approval to publish `ver_pde_2026`.
- **Dependencies:** Phase 5.
- **Database Implications:** None (read-only review gate).
- **Completion Criteria:** Explicit sign-off recorded on question completeness (469/469), answer provenance/contested flags, and domain/objective mapping quality.

### Phase 7: Production Neon Draft Import & Authorized Publication
- **Objective:** Import `ver_pde_2026` as a draft into production Neon, run preflight verification, execute explicitly authorized publication via `scripts/publish-cert.ts --version ver_pde_2026 --confirm-publish`, and configure `BLUEPRINT_VERIFIED_WEIGHTS`.
- **Dependencies:** Phase 6 explicit approval.
- **Database Implications:** Mandatory pre-import Neon backup/recovery point; preflight verifying existing `PDE` row and PMLE `ver_pmle_2026` fingerprint baseline; draft import -> preflight -> explicit publish; post-publish check confirming PMLE `ver_pmle_2026` row counts and `fingerprint` unchanged.
- **Completion Criteria:** Both PMLE (339 questions) and PDE (469 questions) cards live on `/`; smoke test passes for learner and admin roles; `docs/CURRENT_STATE.md` and `docs/DEVELOPMENT_LOG.md` updated.

---

## 21. Risks, Dependencies and Mitigations

| Risk | Severity | Mitigation |
|---|---|---|
| Naive PDF text extraction misaligns `Question: N` headers with wrong stems | **High** | Enforce spatial block sorting `(y0, x0)` and validate contiguous `1..469` with stem/answer cross-checks. |
| Option-delimiter shift at Q206 (`A.Text`) drops options for ~264 questions | **High** | Use `(?m)^([A-H])\.\s*` and enforce automated gate failing any question with `< 4` options unless explicitly whitelisted (`Q88`). |
| Decorative card-frame JPEGs (1,588 images) misclassified as exhibits | **Medium** | Filter by exact frame widths (`557`, `535`) and `< 20px` icons; manually verify all 17 retained exhibits. |
| Shared case studies (`Flowlogistic`, `MJTelco`) merged as false-positive duplicates | **Medium** | Deduplicate on combined stem + options similarity; exclude known shared case-study preambles from stem-only matching. |
| Existing unpublished `PDE` row on production Neon causes unique-constraint failure | **Medium** | Use `prisma.certification.upsert({ where: { slug: "pde" }, ... })` and verify existing state before writing. |
| Shared user `Setting` (`examDate`) applies to both PMLE and PDE | **Low** | Document clearly; keep zero-migration scope for Phase 1; optionally namespace by `examDate:<slug>` later if needed. |
| Missing `BLUEPRINT_VERIFIED_WEIGHTS` entry hides admin BDA score for PDE | **Low** | Run `verify-exam-weights.ts --cert pde` and add `ver_pde_2026=22,25,20,15,18` to env config during Phase 7. |

---

## 22. Acceptance Criteria

1. **Zero Regressions on PMLE:** All 339 PMLE questions, 6 domains, 149 theory concepts, user attempts/flags/bookmarks/notes/mocks, Community discussion rendering, and `ver_pmle_2026` fingerprint remain unchanged.
2. **Complete PDE Data Integrity (All 469 Preserved):** All **469** original PDE source questions (`Q1`–`Q469`) retained in `SourceOccurrence` and accessible as **469** active learner-facing `CanonicalQuestion` records (no silent reduction); candidate duplicate pairs stored as `pending`; all 17 exhibits accessible via `/api/exhibit`; `Q88`, `Q224`, `Q243`, and `Q15` explicitly audited.
3. **Transparent Answer Provenance & Verification:** Third-party CertyIQ provenance is preserved and never presented as Google-verified; `source_key` questions remain usable for practice with explicit unverified third-party labelling; contradictory or malformed answers are flagged `contested` (provisional feedback only) without discarding questions.
4. **Validated Semantic Domain Mapping:** All 469 source questions have a traceable primary objective (`1.1`–`5.5`) and derived domain (`1`–`5`); mapping report breaks down `algorithmically_suggested`, `semantically_reviewed`, `manually_verified`, and `unresolved` counts with stratified high-confidence audit signed off; `verify-exam-weights.ts --cert pde` passes (`22, 25, 20, 15, 18`).
5. **Separated Import & Authorized Publication:** Draft import never auto-publishes; production Neon publication occurs only after verified backup, passing preflight and regression tests, and explicit approval.
6. **Full Multi-Certification Isolation:** Same user's attempts, flags, bookmarks, review marks, incorrect lists, mock exams, and analytics are completely isolated between `/c/pmle` and `/c/pde`.
7. **PDE Explanations Rendered:** PDE questions display original extracted third-party explanations under the feedback panel with no Community discussion section; PMLE retains its Community discussion section.
8. **Zero Schema Migrations & Clean CI:** Zero changes to `prisma/schema.prisma` or `prisma/migrations/`; `tsc --noEmit`, `eslint .`, Vitest (SQLite + PGlite), `next build`, and Playwright e2e all pass.

---

## 23. Explicitly Out-of-Scope Functionality

Per project scope boundaries and `docs/implementation-plans/remove-data-settings-and-exam-ingestion.md`, the following are **excluded**:
- User-facing PDF upload UI or `/api/ingest/upload`.
- Re-enabling Data Settings (`/c/[cert]/data`) or Add Certification (`/certifications/new`).
- In-app draft editing, review/publish UI, or background ingestion workers (`IngestionJob`).
- External web scraping, automated document fetching, or paid external LLM APIs.
- Redesigning the portal UI, replacing Next.js/Prisma/Neon, or refactoring authentication/settings tables.

---

## 24. Final Architectural Recommendations

1. **Leverage What Already Exists:** Resist the urge to add tables or duplicate routes. The existing `Certification -> ContentVersion -> CanonicalQuestion / ExamDomain / Explanation` model is already production-grade for PDE and future Google Cloud certifications (PCA, ACE, PCSE).
2. **Invest Effort in Data Quality, Not Boilerplate:** The highest-value work is clean spatial PDF extraction, verifying the 17 exhibit images, auditing `Q88`/`Q224`/`Q243`, separating genuine intra-PDF duplicates from `Flowlogistic`/`MJTelco` case studies, and validating context-aware domain mappings.
3. **Seed PDE Theory Concepts from the Official Guide:** Generating ~60–80 atomic `TheoryConcept` rows from the 19 official PDE objectives unlocks full parity for PDE on the Dashboard, Theory Checklist, Revision Queue, and Study Plan with minimal effort.
4. **Keep `scripts/import-db.ts` Intact for PMLE Tests:** Introduce a clean, parameterized `scripts/import-cert.ts` (or backward-compatible options) so PMLE's test suite remains green while establishing a repeatable offline CLI pattern for PDE and every future certification.

### Open Questions to Confirm Before Implementation Starts

1. **PDE Theory Concepts:** Should we seed ~60–80 atomic `TheoryConcept` rows derived from the official PDE Exam Guide's 19 objectives so Theory Checklist and Dashboard "Revise next" are populated for PDE, or launch PDE with 0 theory concepts initially?
2. **Source Anomalies (`Q88`, `Q224`, `Q243`):** Should `Q88` (mangled options in stem, intact in explanation) and `Q224` (`G.` instead of `C.`) be kept strictly verbatim and flagged as ungradable/review, or lightly repaired via an auditable `pde_manual_overrides.json` file?
3. **PDE Content-Version Label & Guide Title:** Since the official PDE guide PDF does not print an effective date (distinct from the `2026-09-23` CertyIQ question-bank compilation date), is internal `ContentVersion.label = "2026"` with `guideTitle = "Official Professional Data Engineer Certification Exam Guide"` acceptable?
