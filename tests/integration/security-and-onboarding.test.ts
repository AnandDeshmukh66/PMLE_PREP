import fs from "node:fs";
import path from "node:path";
import { PrismaClient } from "@prisma/client";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { LEGACY_PMLE_VERSION_ID as V } from "@/lib/cert-rules";
import { type Jar, setRequestHeaders } from "../stubs/next-headers";
import { RedirectSignal } from "../stubs/next-navigation";
import { freshDbUrl, PG_URL, ROOT } from "./helpers";
import { ADMIN, as, cid, configureAuthEnv, login, ok, rev, TEST_DOMAIN } from "./session";

type Mods = {
  prisma: PrismaClient;
  auth: typeof import("@/lib/auth");
  authActions: typeof import("@/lib/auth-actions");
  adminActions: typeof import("@/lib/admin-actions");
  ioActions: typeof import("@/lib/io-actions");
  actions: typeof import("@/lib/actions");
  questions: typeof import("@/lib/questions");
  cert: typeof import("@/lib/cert");
  inventory: typeof import("@/lib/inventory");
  backupRoute: typeof import("@/app/api/backup/route");
  snapshotRoute: typeof import("@/app/api/admin/db-snapshot/route");
  pdfRoute: typeof import("@/app/api/pdf/route");
  healthRoute: typeof import("@/app/api/health/route");
};

let m: Mods;
let dbUrl = "";
const USER_A = `anand@${TEST_DOMAIN}`;
const USER_B = `friend@${TEST_DOMAIN}`;
let jarB: Jar;
let idA: string;
let idB: string;
let qs: { id: number; code: string; correctLabels: string | null }[];

beforeAll(async () => {
  dbUrl = freshDbUrl("sec_onboard");
  process.env.DATABASE_URL = dbUrl;
  configureAuthEnv();
  process.env.ADMIN_ACCESS_CODE = "test-admin-secret-code-123";
  const { prisma } = await import("@/lib/db");
  m = {
    prisma,
    auth: await import("@/lib/auth"),
    authActions: await import("@/lib/auth-actions"),
    adminActions: await import("@/lib/admin-actions"),
    ioActions: await import("@/lib/io-actions"),
    actions: await import("@/lib/actions"),
    questions: await import("@/lib/questions"),
    cert: await import("@/lib/cert"),
    inventory: await import("@/lib/inventory"),
    backupRoute: await import("@/app/api/backup/route"),
    snapshotRoute: await import("@/app/api/admin/db-snapshot/route"),
    pdfRoute: await import("@/app/api/pdf/route"),
    healthRoute: await import("@/app/api/health/route"),
  };
  const { importBank } = await import("../../scripts/import-db");
  await importBank(prisma, undefined, { writeReport: false, publish: true });
  qs = await prisma.canonicalQuestion.findMany({
    where: { versionId: V, active: true, verification: "verified", multiSelect: false },
    orderBy: { code: "asc" },
    take: 5,
    select: { id: true, code: true, correctLabels: true },
  });
});

afterAll(async () => {
  delete process.env.ADMIN_ACCESS_CODE;
  await m?.prisma.$disconnect();
});

describe("concurrent account creation & multi-user isolation", () => {
  it("handles concurrent first-time sign-ins for the same email without creating duplicate users", async () => {
    const email = `concurrent@${TEST_DOMAIN}`;
    const attempt = async () => {
      const fd = new FormData();
      fd.set("email", `  ${email.toUpperCase()} `);
      fd.set("next", "/");
      setRequestHeaders({ "x-forwarded-for": "10.22.33.44" });
      try {
        await m.authActions.loginAction({ error: null, email: "" }, fd);
      } catch (e) {
        if (!(e instanceof RedirectSignal)) throw e;
      }
    };
    await Promise.all([attempt(), attempt(), attempt(), attempt()]);
    const users = await m.prisma.user.findMany({ where: { email } });
    expect(users).toHaveLength(1);
  });

  it("creates separate stable user IDs for two learners sharing the same question bank", async () => {
    await login(USER_A);
    idA = (await m.prisma.user.findUniqueOrThrow({ where: { email: USER_A } })).id;

    jarB = (await login(USER_B)).jar;
    idB = (await m.prisma.user.findUniqueOrThrow({ where: { email: USER_B } })).id;

    expect(idA).not.toBe(idB);

    // Both fetch the exact same shared question bank.
    const rowsA = await m.questions.loadQuestionRows(idA, V);
    const rowsB = await m.questions.loadQuestionRows(idB, V);
    expect(rowsA.length).toBeGreaterThan(300);
    expect(rowsA.length).toBe(rowsB.length);
    expect(rowsA.map((r) => r.id)).toEqual(rowsB.map((r) => r.id));
  });

  it("persists progress across a fresh database connection (simulating server restart or repo reclone)", async () => {
    as(jarB);
    const q = qs[0];
    ok(await m.actions.submitAnswer({ clientId: cid(), questionId: q.id, selected: JSON.parse(q.correctLabels!), mode: "browse" }));
    ok(await m.actions.syncFlag({ questionId: q.id, kind: "bookmark", on: true, rev: rev() }));
    ok(await m.actions.syncFlag({ questionId: q.id, kind: "review", on: true, rev: rev() }));
    ok(await m.actions.saveNote({ clientId: cid(), questionId: q.id, content: "Friend persistent note", rev: rev() }));

    // Open a completely independent PrismaClient (as a restarted server or freshly cloned repo would).
    const fresh = new PrismaClient({ datasources: { db: { url: dbUrl } } });
    try {
      const persistedUser = await fresh.user.findUniqueOrThrow({ where: { email: USER_B } });
      expect(persistedUser.id).toBe(idB);
      expect(await fresh.questionAttempt.count({ where: { userId: idB, questionId: q.id } })).toBe(1);
      expect(await fresh.questionFlag.count({ where: { userId: idB, questionId: q.id, active: true } })).toBe(2);
      const notes = await fresh.questionNote.findMany({ where: { userId: idB, questionId: q.id } });
      expect(notes.map((n) => n.content)).toEqual(["Friend persistent note"]);

      // User A's progress remains completely unaffected.
      expect(await fresh.questionAttempt.count({ where: { userId: idA, questionId: q.id } })).toBe(0);
      expect(await fresh.questionFlag.count({ where: { userId: idA, questionId: q.id, active: true } })).toBe(0);
      expect(await fresh.questionNote.count({ where: { userId: idA, questionId: q.id } })).toBe(0);
    } finally {
      await fresh.$disconnect();
    }
  });
});

describe("authorization & admin protection", () => {
  it("blocks ordinary learners from all admin endpoints, actions, and elevation", async () => {
    as(jarB);
    expect((await m.auth.getCurrentUser())!.isAdmin).toBe(false);
    expect((await m.auth.getCurrentUser())!.canManageContent).toBe(false);

    // Admin cannot be self-elevated by a learner even with the real access code.
    const elev = await m.adminActions.elevateAction(process.env.ADMIN_ACCESS_CODE);
    expect(elev).toMatchObject({ ok: false });
    expect((await m.auth.getCurrentUser())!.canManageContent).toBe(false);

    // Admin API routes reject learners.
    expect((await m.backupRoute.GET()).status).toBe(403);
    expect((await m.backupRoute.POST(new Request("http://localhost:3000/api/backup", { method: "POST" }))).status).toBe(403);
    expect((await m.snapshotRoute.GET()).status).toBe(403);
    expect((await m.pdfRoute.GET(new Request("http://localhost:3000/api/pdf"))).status).toBe(404);

    // Admin server action rejects learners.
    await expect(m.ioActions.backupAction()).rejects.toThrow(/administrators/i);
  });

  it("requires step-up code for admins and preserves admin access once elevated", async () => {
    const adminJar = (await login(ADMIN)).jar;
    as(adminJar);

    // Before step-up: isAdmin=true, canManageContent=false -> backup endpoints blocked with 403.
    expect(await m.auth.getCurrentUser()).toMatchObject({ email: ADMIN, isAdmin: true, canManageContent: false });
    expect((await m.backupRoute.GET()).status).toBe(403);
    await expect(m.ioActions.backupAction()).rejects.toThrow(/access code/i);

    // Wrong code is rejected.
    expect(await m.adminActions.elevateAction("wrong-code")).toMatchObject({ ok: false });

    // Correct code unlocks admin endpoints.
    expect(await m.adminActions.elevateAction(process.env.ADMIN_ACCESS_CODE)).toMatchObject({ ok: true });
    expect(await m.auth.getCurrentUser()).toMatchObject({ email: ADMIN, isAdmin: true, canManageContent: true });
    expect((await m.backupRoute.GET()).status).toBe(200);
  });

  it("health endpoint reports ok when database is reachable", async () => {
    const res = await m.healthRoute.GET();
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ ok: true });
  });
});

describe("environment template & onboarding safety", () => {
  it(".env.example includes all required keys and contains no real credentials", () => {
    const text = fs.readFileSync(path.join(ROOT, ".env.example"), "utf8");
    expect(text).toContain("DATABASE_URL=");
    expect(text).toContain("ALLOWED_EMAIL_DOMAINS=");
    expect(text).toContain("DIRECT_URL=");
    expect(text).toContain("ADMIN_EMAILS=");
    expect(text).toContain("ADMIN_ACCESS_CODE=");
    expect(text).toContain("SESSION_TTL_DAYS=");
    expect(text).toContain("ALLOW_SQLITE=");
    // Must never contain real Neon credentials or project endpoints.
    expect(text).not.toMatch(/npg_/);
    expect(text).not.toMatch(/ep-quiet-night/);
  });

  it(".gitignore excludes .env and local databases while keeping .env.example", () => {
    const gi = fs.readFileSync(path.join(ROOT, ".gitignore"), "utf8");
    expect(gi).toMatch(/^\.env$/m);
    expect(gi).toMatch(/^!\.env\.example$/m);
    expect(gi).toMatch(/^data\/pmle\.db$/m);
  });
});

describe.runIf(!!PG_URL)("PostgreSQL restricted learner role (pmle_learner)", () => {
  it("applies scripts/sql/create-learner-role.sql, allows learner workflows, and blocks shared-bank mutation and admin tables at the DB engine level", async () => {
    const schema = new URL(dbUrl).searchParams.get("schema") || "public";
    const sqlPath = path.join(ROOT, "scripts", "sql", "create-learner-role.sql");
    const rawSql = fs.readFileSync(sqlPath, "utf8");
    // Scope the production SQL script to our isolated test schema.
    const scopedSql = rawSql
      .replace(/BEGIN;/g, "")
      .replace(/COMMIT;/g, "")
      .replace(/SCHEMA public/g, `SCHEMA "${schema}"`)
      .replace(/public\."/g, `"${schema}"."`)
      .replace(/CHANGE_ME_STRONG_PASSWORD/g, "TestOnlyPass_12345!");

    // Execute statements individually (Prisma $executeRawUnsafe runs one statement at a time).
    // Split on semicolons outside $$ ... $$ blocks.
    const statements: string[] = [];
    let buf = "";
    let inDollar = false;
    for (const line of scopedSql.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("--")) continue;
      buf += `${line}\n`;
      const dollarMatches = line.match(/\$\$/g);
      if (dollarMatches && dollarMatches.length % 2 === 1) inDollar = !inDollar;
      if (!inDollar && trimmed.endsWith(";")) {
        statements.push(buf.trim());
        buf = "";
      }
    }
    for (const stmt of statements) {
      await m.prisma.$executeRawUnsafe(stmt);
    }

    const q = qs[1];

    // 1. Verify direct SQL mutations against shared question-bank tables are DENIED by PostgreSQL!
    const expectDenied = async (sql: string) => {
      await expect(
        m.prisma.$transaction(async (tx) => {
          await tx.$executeRawUnsafe("SET LOCAL ROLE pmle_learner");
          await tx.$executeRawUnsafe(sql);
        }),
      ).rejects.toThrow(/permission denied/i);
    };

    await expectDenied(`DELETE FROM "${schema}"."CanonicalQuestion" WHERE id = ${q.id}`);
    await expectDenied(`UPDATE "${schema}"."CanonicalQuestion" SET stem = 'hacked' WHERE id = ${q.id}`);
    await expectDenied(`UPDATE "${schema}"."AnswerOption" SET text = 'hacked' WHERE "questionId" = ${q.id}`);
    await expectDenied(`DELETE FROM "${schema}"."ContentVersion" WHERE id = '${V}'`);
    await expectDenied(`UPDATE "${schema}"."ExamDomain" SET "weightPercent" = 99 WHERE "versionId" = '${V}'`);
    await expectDenied(`DELETE FROM "${schema}"."User" WHERE id = '${idA}'`);
    await expectDenied(`DELETE FROM "${schema}"."QuestionAttempt" WHERE "userId" = '${idB}'`);

    // 2. Verify admin/internal tables are completely unreadable by pmle_learner!
    await expectDenied(`SELECT count(*) FROM "${schema}"."UploadedFile"`);
    await expectDenied(`SELECT count(*) FROM "${schema}"."AuditEvent"`);
    await expectDenied(`SELECT count(*) FROM "${schema}"."ImportRun"`);
    await expectDenied(`SELECT count(*) FROM "${schema}"."IngestionJob"`);
    await expectDenied(`SELECT count(*) FROM "${schema}"."_prisma_migrations"`);

    // 3. Verify normal learner read & write workflows SUCCEED as pmle_learner!
    const learnerOk = await m.prisma.$transaction(async (tx) => {
      await tx.$executeRawUnsafe("SET LOCAL ROLE pmle_learner");
      const certs = await tx.certification.findMany({ where: { status: "active" }, select: { id: true, slug: true } });
      const questionCount = await tx.canonicalQuestion.count({ where: { versionId: V, active: true } });
      const invDupCount = await tx.duplicateCandidate.count({ where: { versionId: V } });
      const invIssueCount = await tx.importIssue.count({ where: { versionId: V } });

      const learner = await tx.user.create({ data: { email: `rolecheck@${TEST_DOMAIN}` } });
      const sess = await tx.authSession.create({
        data: { tokenHash: "a".repeat(64), userId: learner.id, expiresAt: new Date(Date.now() + 3_600_000) },
      });
      await tx.questionAttempt.create({
        data: { userId: learner.id, questionId: q.id, mode: "browse", selectedLabels: '["A"]', verificationAtTime: "verified" },
      });
      await tx.questionFlag.create({ data: { userId: learner.id, questionId: q.id, kind: "bookmark", active: true } });
      const note = await tx.questionNote.create({ data: { userId: learner.id, questionId: q.id, content: "Role test note" } });
      await tx.questionNote.delete({ where: { id: note.id } });
      const concept = await tx.theoryConcept.findFirstOrThrow({ where: { versionId: V } });
      await tx.theoryProgress.create({ data: { userId: learner.id, versionId: V, conceptId: concept.id, status: "in_progress" } });
      const ps = await tx.practiceSession.create({
        data: { userId: learner.id, versionId: V, kind: "practice", mode: "all", title: "Role test" },
      });
      await tx.sessionQuestion.create({ data: { sessionId: ps.id, questionId: q.id, order: 0 } });
      await tx.studyTaskCompletion.create({ data: { userId: learner.id, versionId: V, date: "2026-12-01", taskKey: "t1", done: true } });
      await tx.setting.create({ data: { userId: learner.id, key: "theme", value: '"midnight"' } });
      await tx.authSession.delete({ where: { id: sess.id } });

      return { certs: certs.length, questionCount, invDupCount, invIssueCount };
    });

    expect(learnerOk.certs).toBeGreaterThanOrEqual(1);
    expect(learnerOk.questionCount).toBeGreaterThan(300);
  });
});
