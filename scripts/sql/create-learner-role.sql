-- ============================================================================
-- PMLE Prep: Restricted PostgreSQL Role for Learners (pmle_learner)
-- ============================================================================
-- Run this script ONCE as the database owner (e.g. neondb_owner) against your
-- Neon PostgreSQL database using the direct connection string or Neon SQL Editor.
--
-- BEFORE RUNNING:
--   Replace CHANGE_ME_STRONG_PASSWORD below with a strong random password
--   (for example generated with: openssl rand -base64 24), OR create the role
--   `pmle_learner` in the Neon Console first and keep the DO block below as-is.
--
-- WHAT THIS GRANTS:
--   - READ-ONLY (SELECT) on the shared certification & question-bank tables.
--     Learners CANNOT delete, update, insert, truncate, or alter questions,
--     options, answers, explanations, domains, objectives, concepts, or versions.
--   - NO ACCESS AT ALL to admin/internal tables:
--     UploadedFile, IngestionJob, ImportRun, AuditEvent, _prisma_migrations.
--   - ONLY the required personal-progress privileges on user-scoped tables
--     (and NO DELETE on User, QuestionAttempt, QuestionFlag, TheoryProgress,
--     PracticeSession, SessionQuestion, StudyTaskCompletion, or Setting).
--   - Safe to re-run: revokes excess privileges first and reapplies exact grants.
-- ============================================================================

BEGIN;

-- 1. Create the restricted login role if it does not already exist.
--    If you created `pmle_learner` in the Neon Console, this block is a no-op.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pmle_learner') THEN
    CREATE ROLE pmle_learner
      LOGIN
      PASSWORD 'CHANGE_ME_STRONG_PASSWORD'
      NOSUPERUSER
      NOCREATEDB
      NOCREATEROLE
      NOINHERIT;
  END IF;
END
$$;

-- 2. Reset any prior grants on schema public so this script is idempotent.
REVOKE ALL ON SCHEMA public FROM pmle_learner;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM pmle_learner;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM pmle_learner;

-- 3. Allow connecting to the current database and reading objects in public
--    (USAGE only — never CREATE, so the role cannot create/drop tables).
DO $$
BEGIN
  EXECUTE format('GRANT CONNECT ON DATABASE %I TO pmle_learner', current_database());
END
$$;
GRANT USAGE ON SCHEMA public TO pmle_learner;

-- 4. Shared certification & question-bank tables: STRICTLY READ-ONLY (SELECT).
GRANT SELECT ON TABLE
  public."Certification",
  public."ContentVersion",
  public."QuestionSource",
  public."SourceOccurrence",
  public."CanonicalQuestion",
  public."AnswerOption",
  public."AnswerClaim",
  public."Explanation",
  public."ExamDomain",
  public."ExamObjective",
  public."QuestionObjectiveMapping",
  public."TheoryConcept",
  public."QuestionTopic",
  public."DuplicateCandidate",
  public."ImportIssue"
TO pmle_learner;

-- Admin/internal tables intentionally NOT granted (0 privileges):
--   public."UploadedFile"
--   public."IngestionJob"
--   public."ImportRun"
--   public."AuditEvent"
--   public."_prisma_migrations"

-- 5. User & personal progress tables: minimum privileges needed by the app.
GRANT SELECT, INSERT, UPDATE ON TABLE
  public."User",
  public."QuestionAttempt",
  public."QuestionFlag",
  public."TheoryProgress",
  public."PracticeSession",
  public."SessionQuestion",
  public."StudyTaskCompletion",
  public."Setting"
TO pmle_learner;

-- Sessions (logout/expiry cleanup) and personal notes (edit/delete) also need DELETE.
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  public."AuthSession",
  public."QuestionNote"
TO pmle_learner;

-- 6. Autoincrement sequences for personal progress tables only.
GRANT USAGE, SELECT ON SEQUENCE
  public."QuestionAttempt_id_seq",
  public."QuestionFlag_id_seq",
  public."QuestionNote_id_seq",
  public."SessionQuestion_id_seq",
  public."StudyTaskCompletion_id_seq"
TO pmle_learner;

COMMIT;

-- ============================================================================
-- AFTER RUNNING:
-- Build the learner's pooled Neon connection string using your existing Neon
-- pooled host, replacing ONLY the username and password:
--
--   DATABASE_URL="postgresql://pmle_learner:<PASSWORD>@<YOUR-EP>-pooler.<REGION>.aws.neon.tech/neondb?sslmode=require&connect_timeout=15"
--
-- Do NOT give learners your neondb_owner credentials or DIRECT_URL.
-- ============================================================================
