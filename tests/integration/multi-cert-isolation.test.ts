import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import type { PrismaClient } from "@prisma/client";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import type { Jar } from "../stubs/next-headers";
import { LEGACY_PMLE_VERSION_ID as PMLE } from "@/lib/cert-rules";
import { chooseCount, selectInstruction } from "@/lib/select-instruction";
import { isGradable } from "@/lib/verification";
import { freshDbUrl, ROOT } from "./helpers";
import { as, cid, configureAuthEnv, login, ok, rev, TEST_DOMAIN } from "./session";

const PDE = "ver_pde_2026";
const BANK = path.join(ROOT, "data/pde/processed/pde_bank.json");
const IMPORT = { cert: "pde", versionId: PDE, label: "2026", bankPath: BANK, writeReport: false };

type Mods = {
  prisma: PrismaClient;
  actions: typeof import("@/lib/actions");
  questions: typeof import("@/lib/questions");
  analytics: typeof import("@/lib/analytics");
  io: typeof import("@/lib/progress-io");
  cert: typeof import("@/lib/cert");
  auth: typeof import("@/lib/auth");
  quality: typeof import("@/lib/quality");
  importCert: typeof import("../../scripts/import-cert");
  publishCert: typeof import("../../scripts/publish-cert");
};
let m: Mods;
let pmleBefore: Awaited<ReturnType<Mods["importCert"]["pmleSnapshot"]>>;
let alice: Jar;
let aliceId: string;

beforeAll(async () => {
  process.env.DATABASE_URL = freshDbUrl("pde");
  configureAuthEnv();
  const { prisma } = await import("@/lib/db");
  m = {
    prisma,
    actions: await import("@/lib/actions"),
    questions: await import("@/lib/questions"),
    analytics: await import("@/lib/analytics"),
    io: await import("@/lib/progress-io"),
    cert: await import("@/lib/cert"),
    auth: await import("@/lib/auth"),
    quality: await import("@/lib/quality"),
    importCert: await import("../../scripts/import-cert"),
    publishCert: await import("../../scripts/publish-cert"),
  };
  const { importBank } = await import("../../scripts/import-db");
  await importBank(prisma, undefined, { writeReport: false, publish: true });
  pmleBefore = await m.importCert.pmleSnapshot(prisma);
});

afterAll(async () => {
  await m?.prisma.$disconnect();
});

const pde = (code: string) => m.prisma.canonicalQuestion.findFirstOrThrow({ where: { versionId: PDE, code }, include: { options: { orderBy: { order: "asc" } }, explanations: true, occurrences: true } });

describe("PDE draft import", () => {
  it("creates a draft with all 469 source questions and never publishes", async () => {
    const res = await m.importCert.importCertBank(m.prisma, IMPORT);
    expect(res.skipped).toBe(false);
    const v = await m.prisma.contentVersion.findUniqueOrThrow({ where: { id: PDE }, include: { certification: true } });
    expect(v.status).toBe("draft");
    expect(v.publishedAt).toBeNull();
    expect(v.certification).toMatchObject({ slug: "pde", code: "PDE", currentVersionId: null });

    const [occs, active, inactive, domains, objectives, concepts, dups, sources] = await Promise.all([
      m.prisma.sourceOccurrence.count({ where: { versionId: PDE } }),
      m.prisma.canonicalQuestion.count({ where: { versionId: PDE, active: true } }),
      m.prisma.canonicalQuestion.count({ where: { versionId: PDE, active: false } }),
      m.prisma.examDomain.findMany({ where: { versionId: PDE }, orderBy: { number: "asc" } }),
      m.prisma.examObjective.count({ where: { versionId: PDE } }),
      m.prisma.theoryConcept.count({ where: { versionId: PDE } }),
      m.prisma.duplicateCandidate.groupBy({ by: ["status"], where: { versionId: PDE }, _count: true }),
      m.prisma.questionSource.findMany({ where: { versionId: PDE } }),
    ]);
    expect(occs).toBe(469);
    expect(active).toBe(469);
    expect(inactive).toBe(0);
    expect(domains.map((d) => d.weightPercent)).toEqual([22, 25, 20, 15, 18]);
    expect(objectives).toBe(19);
    expect(concepts).toBe(67);
    expect(dups).toEqual([{ status: "pending", _count: 38 }]);
    expect(sources).toHaveLength(1);
    expect(sources[0]).toMatchObject({ id: "pdf", name: "CertyIQ PDE Question Bank PDF (Third-Party)", kind: "pdf", declaredCount: 469, extractedCount: 469 });
    const codes = (await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE }, select: { code: true }, orderBy: { code: "asc" } })).map((q) => q.code);
    expect(codes[0]).toBe("Q-0001");
    expect(codes[468]).toBe("Q-0469");
  });

  it("leaves the published PMLE version byte-for-byte unchanged", async () => {
    const after = await m.importCert.pmleSnapshot(m.prisma);
    expect(after).toEqual(pmleBefore);
    expect(after!.storedFingerprint).toBe(after!.contentFingerprint);
    expect(after!.counts.questions).toBe(339);
  });

  it("keeps every PDE row inside the PDE version (no cross-version references)", async () => {
    const qs = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE }, select: { id: true, objectiveCode: true, domainNumber: true } });
    const ids = new Set(qs.map((q) => q.id));
    const objectives = new Set((await m.prisma.examObjective.findMany({ where: { versionId: PDE } })).map((o) => o.code));
    expect(qs.every((q) => q.objectiveCode && objectives.has(q.objectiveCode) && Number(q.objectiveCode.split(".")[0]) === q.domainNumber)).toBe(true);
    const [mappings, topics, claims, expl, occs] = await Promise.all([
      m.prisma.questionObjectiveMapping.findMany({ where: { questionId: { in: [...ids] } }, select: { versionId: true, objectiveCode: true } }),
      m.prisma.questionTopic.findMany({ where: { questionId: { in: [...ids] } }, select: { versionId: true, concept: { select: { versionId: true } } } }),
      m.prisma.answerClaim.findMany({ where: { questionId: { in: [...ids] } }, select: { versionId: true } }),
      m.prisma.explanation.findMany({ where: { questionId: { in: [...ids] } }, select: { versionId: true, kind: true } }),
      m.prisma.sourceOccurrence.findMany({ where: { versionId: PDE }, select: { canonical: { select: { versionId: true } } } }),
    ]);
    expect(mappings.every((x) => x.versionId === PDE && objectives.has(x.objectiveCode))).toBe(true);
    expect(topics.length).toBeGreaterThan(469);
    expect(topics.every((t) => t.versionId === PDE && t.concept.versionId === PDE)).toBe(true);
    expect(claims.every((c) => c.versionId === PDE)).toBe(true);
    expect(expl.every((e) => e.versionId === PDE && e.kind === "source")).toBe(true);
    expect(occs.every((o) => o.canonical?.versionId === PDE)).toBe(true);
  });

  it("is idempotent and refuses PMLE", async () => {
    const again = await m.importCert.importCertBank(m.prisma, IMPORT);
    expect(again).toMatchObject({ skipped: true, reason: "Bank unchanged since the last import." });
    await expect(m.importCert.importCertBank(m.prisma, { ...IMPORT, cert: "pmle", versionId: PMLE })).rejects.toThrow(/import-db/);
    await expect(m.importCert.importCertBank(m.prisma, { ...IMPORT, versionId: "ver_other" })).rejects.toThrow(/not ver_other/);
  });

  it("refuses a bank that still uses the pre-rename provenance labels", async () => {
    const bank = JSON.parse(fs.readFileSync(BANK, "utf8"));
    bank.sources[0].classification.provenance = "manually_verified";
    const legacy = path.join(os.tmpdir(), `pde-legacy-provenance-${process.pid}.json`);
    fs.writeFileSync(legacy, JSON.stringify(bank));
    try {
      await expect(m.importCert.importCertBank(m.prisma, { ...IMPORT, bankPath: legacy })).rejects.toThrow(/'manually_verified' was renamed to 'ai_targeted_review'.*not human verification/);
    } finally {
      fs.rmSync(legacy, { force: true });
    }
  });
});

describe("PDE answers, explanations and exhibits", () => {
  it("grades source-key questions and marks audited disputes as contested", async () => {
    const byVerification = await m.prisma.canonicalQuestion.groupBy({ by: ["verification"], where: { versionId: PDE }, _count: true });
    expect(Object.fromEntries(byVerification.map((r) => [r.verification, r._count]))).toEqual({ source_key: 452, contested: 17 });

    const q231 = await pde("Q-0231");
    expect(q231).toMatchObject({ verification: "contested", correctLabels: null, provisionalLabels: '["C","D"]', selectCount: 2, multiSelect: true });
    const q444 = await pde("Q-0444");
    expect(q444).toMatchObject({ verification: "contested", selectCount: 1, multiSelect: false, provisionalLabels: '["A"]' });
    expect(await m.prisma.canonicalQuestion.count({ where: { versionId: PDE, multiSelect: true } })).toBe(31);
    const q418 = await pde("Q-0418");
    expect(q418.verificationNote).toMatch(/explanation argues for C/);
  });

  it("keeps the restored Q88 options and the corrected Q224 label", async () => {
    const q88 = await pde("Q-0088");
    expect(q88.options.map((o) => o.label)).toEqual(["A", "B", "C", "D"]);
    expect(q88.verification).toBe("source_key");
    const q224 = await pde("Q-0224");
    expect(q224.options.map((o) => o.label)).toEqual(["A", "B", "C", "D"]);
  });

  it("stores the source explanation and exhibit placeholders for stems, options and explanations", async () => {
    const q243 = await pde("Q-0243");
    expect(q243.options.map((o) => o.text)).toEqual(["[[img:0]]", "[[img:1]]", "[[img:2]]", "[[img:3]]"]);
    expect(q243.explanations.map((e) => e.content)).toEqual(["[[img:4]]"]);
    expect(JSON.parse(q243.occurrences[0].images)).toHaveLength(5);
    expect(q243.hasImages).toBe(true);
    const q9 = await pde("Q-0009");
    expect(q9.stem).toContain("[[img:0]]");
    expect(q9.explanations[0].content).toContain("[[img:1]]");
    const withImages = await m.prisma.canonicalQuestion.count({ where: { versionId: PDE, hasImages: true } });
    expect(withImages).toBe(11);
    const community = await m.prisma.explanation.count({ where: { versionId: PDE, kind: "community" } });
    expect(community).toBe(0);
  });

  it("keeps the 17 approved contested questions contested, unscored by default and with the printed key separate", async () => {
    const contested = ["Q-0231", "Q-0245", "Q-0320", "Q-0328", "Q-0338", "Q-0340", "Q-0342", "Q-0413", "Q-0418", "Q-0438", "Q-0442", "Q-0444", "Q-0449", "Q-0453", "Q-0454", "Q-0455", "Q-0460"];
    const rows = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE, verification: "contested" }, select: { code: true, correctLabels: true, provisionalLabels: true }, orderBy: { code: "asc" } });
    expect(rows.map((r) => r.code)).toEqual(contested);
    expect(rows.every((r) => r.correctLabels === null && r.provisionalLabels)).toBe(true);
    expect(isGradable("contested")).toBe(false);
    expect(isGradable("contested", true)).toBe(true);
    expect(Object.fromEntries(rows.filter((r) => ["Q-0320", "Q-0444"].includes(r.code)).map((r) => [r.code, r.provisionalLabels]))).toEqual({ "Q-0320": '["B","D"]', "Q-0444": '["A"]' });

    const q231 = await m.prisma.answerClaim.findFirstOrThrow({ where: { versionId: PDE, claimKey: "pdf:231:pdf_key" } });
    expect(q231).toMatchObject({ labels: '["C"]', sourceLabels: '["C"]', incomplete: true });
    const q224 = await pde("Q-0224");
    expect(JSON.parse(q224.occurrences[0].rawJson!).answer_raw).toBe("G");
    expect(JSON.parse(q224.occurrences[0].answerLabels)).toEqual(["C"]);
  });

  it("records every conflicting duplicate partner with its printed key", async () => {
    const claims = await m.prisma.answerClaim.findMany({ where: { versionId: PDE, kind: "duplicate_key", sourceKey: { in: ["pdf:340", "pdf:342"] } }, select: { claimKey: true, labels: true }, orderBy: { claimKey: "asc" } });
    expect(claims).toEqual([
      { claimKey: "pdf:340:duplicate_key:442", labels: '["C"]' },
      { claimKey: "pdf:340:duplicate_key:454", labels: '["C"]' },
      { claimKey: "pdf:342:duplicate_key:453", labels: '["C"]' },
      { claimKey: "pdf:342:duplicate_key:455", labels: '["C"]' },
    ]);
    const q454 = await pde("Q-0454");
    const raw = JSON.parse(q454.occurrences[0].claims) as { kind: string; duplicate_of?: number; labels: string[]; partner_printed_labels?: string[] }[];
    expect(raw.find((c) => c.duplicate_of === 340)).toMatchObject({ labels: ["A"], partner_printed_labels: ["B"] });
    expect(await m.prisma.answerClaim.count({ where: { versionId: PDE, kind: "duplicate_key" } })).toBe(16);
  });

  it("applies the approved mapping decisions and AI review provenance", async () => {
    const changed = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE, code: { in: ["Q-0181", "Q-0385", "Q-0399", "Q-0405", "Q-0409"] } }, select: { objectiveCode: true, domainNumber: true } });
    expect(changed.every((q) => q.objectiveCode === "2.2" && q.domainNumber === 2)).toBe(true);
    const low = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE, classificationConfidence: "low" }, select: { code: true, classificationExplanation: true }, orderBy: { code: "asc" } });
    expect(low).toHaveLength(24);
    expect(low.every((q) => q.classificationExplanation.includes("Approved review decision"))).toBe(true);
    const text = Object.fromEntries(low.map((q) => [q.code, q.classificationExplanation]));
    for (const c of ["Q-0022", "Q-0113", "Q-0174", "Q-0192"]) expect(text[c]).toMatch(/4\.2 is a fallback only.*outside the current guide's direct scope/);
    for (const c of ["Q-0367", "Q-0368", "Q-0371"]) expect(text[c]).toMatch(/retired product detail.*legacy status is retained/);
    expect(text["Q-0357"]).toMatch(/Outdated context: legacy SQL/);
    expect(text["Q-0407"]).toMatch(/Outdated context: the keyed minute-by-minute billing/);
    const legacy = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE, code: { in: ["Q-0367", "Q-0368", "Q-0371"] } }, select: { legacyStatus: true } });
    expect(legacy.every((q) => q.legacyStatus === "renamed_service")).toBe(true);

    const occs = await m.prisma.sourceOccurrence.findMany({ where: { versionId: PDE }, select: { classification: true } });
    const prov = occs.map((o) => JSON.parse(o.classification).provenance as string);
    expect(prov.filter((p) => p === "ai_semantic_review")).toHaveLength(228);
    expect(prov.filter((p) => p === "ai_targeted_review")).toHaveLength(241);
  });

  it("keeps approved corrections auditable and shows a neutral instruction for inferred multi-select", async () => {
    const occs = await m.prisma.sourceOccurrence.findMany({ where: { versionId: PDE }, select: { sourceQnum: true, rawJson: true } });
    const details = occs.flatMap((o) => (JSON.parse(o.rawJson!).correction_details as { evidence_basis: string; independently_verified?: boolean; original?: unknown; replacements?: unknown }[]).map((d) => ({ q: o.sourceQnum, ...d })));
    expect(details).toHaveLength(20);
    expect(details.every((d) => d.original !== undefined || d.replacements !== undefined)).toBe(true);
    expect(details.filter((d) => d.evidence_basis === "sibling_copy").map((d) => d.q).sort((a, b) => a - b)).toEqual([340, 428, 430, 439, 453, 454, 455, 464]);
    expect(details.filter((d) => d.evidence_basis === "sibling_copy").every((d) => d.independently_verified === false)).toBe(true);

    const q444 = await pde("Q-0444");
    expect(q444.explanations[0].content).toContain("✅Option A: Create a materialized view");
    expect(JSON.parse(q444.occurrences[0].rawJson!).explanation_original).toContain("❌Option A: Create a materialized view");

    const multi = await m.prisma.canonicalQuestion.findMany({ where: { versionId: PDE, multiSelect: true }, select: { code: true, stem: true, selectCount: true } });
    const inferred = multi.filter((q) => !chooseCount(q.stem)).map((q) => q.code).sort();
    expect(inferred).toEqual(["Q-0320", "Q-0366", "Q-0370", "Q-0374", "Q-0375", "Q-0378", "Q-0379", "Q-0396", "Q-0401", "Q-0415"]);
    expect(multi.filter((q) => inferred.includes(q.code)).every((q) => selectInstruction(q.stem, q.selectCount) === "Select the correct answer(s)")).toBe(true);
    const q231 = multi.find((q) => q.code === "Q-0231")!;
    expect(q231.stem).toContain("(Choose two.)");
    expect(selectInstruction(q231.stem, q231.selectCount)).toBe("Choose 2");
  });

  it("has no error-level review items, so readiness only warns", async () => {
    const errors = await m.prisma.importIssue.count({ where: { versionId: PDE, active: true, severity: "error" } });
    expect(errors).toBe(0);
    const pf = await m.publishCert.preflight(m.prisma, PDE, 469);
    expect(pf.errors).toEqual([]);
    expect(pf.ok).toBe(true);
  });
});

describe("explicit PDE publication", () => {
  it("does not expose the draft before publication", async () => {
    await expect(m.quality.loadPublishedQuality(m.prisma, PDE)).rejects.toThrow(/only available for a published version/);
    alice = (await login(`alice@${TEST_DOMAIN}`)).jar;
    aliceId = (await m.prisma.user.findUniqueOrThrow({ where: { email: `alice@${TEST_DOMAIN}` } })).id;
    const user = (await m.auth.getCurrentUser())!;
    expect((await m.cert.loadHomeCards(user)).map((c) => c.slug)).toEqual(["pmle"]);
  });

  it("refuses a wrong expected count, then publishes and proves PMLE unchanged", async () => {
    await expect(m.publishCert.publishCert(m.prisma, { versionId: PDE, expectQuestions: 468, actor: "test" })).rejects.toThrow(/Expected 468 active questions/);
    const res = await m.publishCert.publishCert(m.prisma, { versionId: PDE, expectQuestions: 469, actor: "test" });
    expect(res.published.previousVersionId).toBeNull();
    const v = await m.prisma.contentVersion.findUniqueOrThrow({ where: { id: PDE }, include: { certification: true } });
    expect(v.status).toBe("published");
    expect(v.certification.currentVersionId).toBe(PDE);
    expect(await m.importCert.pmleSnapshot(m.prisma)).toEqual(pmleBefore);
    await expect(m.publishCert.publishCert(m.prisma, { versionId: PDE, expectQuestions: 469, actor: "test" })).rejects.toThrow(/published/);
  });

  it("shows both certification cards and the PDE quality page", async () => {
    as(alice);
    const user = (await m.auth.getCurrentUser())!;
    const cards = await m.cert.loadHomeCards(user);
    expect(new Map(cards.map((c) => [c.slug, c.version?.questionCount]))).toEqual(
      new Map([
        ["pmle", 339],
        ["pde", 469],
      ]),
    );
    const q = await m.quality.loadPublishedQuality(m.prisma, PDE);
    expect(q).toBeTruthy();
  });
});

describe("one learner, two certifications, independent progress", () => {
  it("keeps PDE answers, flags, notes, theory and sessions out of PMLE (and back)", async () => {
    as(alice);
    const pdeQ = await m.prisma.canonicalQuestion.findFirstOrThrow({ where: { versionId: PDE, verification: "source_key", multiSelect: false }, orderBy: { code: "asc" } });
    const contested = await pde("Q-0245");
    const pdeConcept = await m.prisma.theoryConcept.findFirstOrThrow({ where: { versionId: PDE }, orderBy: { order: "asc" } });

    const graded = ok(await m.actions.submitAnswer({ clientId: cid(), questionId: pdeQ.id, selected: JSON.parse(pdeQ.correctLabels!), mode: "browse" }));
    expect(graded).toMatchObject({ outcome: "correct", gradable: true, isCorrect: true });
    const ungraded = ok(await m.actions.submitAnswer({ clientId: cid(), questionId: contested.id, selected: ["C"], mode: "browse" }));
    expect(ungraded).toMatchObject({ outcome: "ungraded", isCorrect: null, gradable: false, provisionalOutcome: "correct" });
    ok(await m.actions.syncFlag({ questionId: pdeQ.id, kind: "flag", on: true, reason: "PDE only", rev: rev() }));
    ok(await m.actions.syncFlag({ questionId: pdeQ.id, kind: "bookmark", on: true, rev: rev() }));
    ok(await m.actions.syncFlag({ questionId: pdeQ.id, kind: "review", on: true, rev: rev() }));
    ok(await m.actions.saveNote({ clientId: cid(), questionId: pdeQ.id, content: "PDE note", rev: rev() }));
    ok(await m.actions.syncTheory({ versionId: PDE, conceptId: pdeConcept.id, patch: { status: "completed" }, rev: rev() }));
    const practice = await m.actions.createPracticeSession("pde", { mode: "all", count: 5, shuffle: false, immediateFeedback: true, includeAttempted: true, includeUnverified: true });
    const mock = await m.actions.createMockExam("pde", { mockQuestions: 20 });
    expect(practice.id).toBeTruthy();
    expect(mock.id).toBeTruthy();

    const mockQs = await m.prisma.sessionQuestion.findMany({ where: { sessionId: mock.id! }, include: { question: { select: { versionId: true, domainNumber: true } } } });
    expect(mockQs).toHaveLength(20);
    expect(mockQs.every((x) => x.question.versionId === PDE)).toBe(true);
    expect(new Set(mockQs.map((x) => x.question.domainNumber))).toEqual(new Set([1, 2, 3, 4, 5]));
    const practiceQs = await m.prisma.sessionQuestion.findMany({ where: { sessionId: practice.id! }, include: { question: { select: { versionId: true } } } });
    expect(practiceQs.every((x) => x.question.versionId === PDE)).toBe(true);

    const pmleRows = await m.questions.loadQuestionRows(aliceId, PMLE);
    expect(pmleRows.filter((r) => r.stats.attempts > 0 || r.flagged || r.bookmarked || r.marked)).toHaveLength(0);
    const pmleA = await m.analytics.loadAnalytics(aliceId, PMLE);
    expect(pmleA.agg.totalAttempts).toBe(0);
    expect(pmleA.theory.completed).toBe(0);
    expect(pmleA.mockHistory).toHaveLength(0);
    expect(await m.prisma.practiceSession.count({ where: { userId: aliceId, versionId: PMLE } })).toBe(0);

    const pdeA = await m.analytics.loadAnalytics(aliceId, PDE);
    expect(pdeA.agg.totalAttempts).toBe(2);
    expect(pdeA.agg.gradedAttempts).toBe(1);
    expect(pdeA.keyProvenance).toEqual({ graded: 1, unverifiedSource: 1 });
    expect(pdeA.theory).toMatchObject({ total: 67, completed: 1 });
    expect(pdeA.domainStats.map((d) => d.number)).toEqual([1, 2, 3, 4, 5]);

    const pmleQ = await m.prisma.canonicalQuestion.findFirstOrThrow({ where: { versionId: PMLE, verification: "verified", multiSelect: false }, orderBy: { code: "asc" } });
    ok(await m.actions.submitAnswer({ clientId: cid(), questionId: pmleQ.id, selected: ["H"], mode: "browse" }));
    const pdeAfter = await m.analytics.loadAnalytics(aliceId, PDE);
    expect(pdeAfter.agg.totalAttempts).toBe(2);
    expect((await m.analytics.loadAnalytics(aliceId, PMLE)).agg).toMatchObject({ totalAttempts: 1, gradedAttempts: 1, correctAttempts: 0 });
    expect((await m.analytics.loadAnalytics(aliceId, PMLE)).keyProvenance).toEqual({ graded: 1, unverifiedSource: 0 });
  });

  it("round-trips both certifications' progress through a personal backup", async () => {
    const backup = await m.io.exportProgress(m.prisma, aliceId);
    const bob = (await login(`bob@${TEST_DOMAIN}`)).jar;
    const bobId = (await m.prisma.user.findUniqueOrThrow({ where: { email: `bob@${TEST_DOMAIN}` } })).id;
    as(bob);
    const sum = await m.io.importProgress(m.prisma, bobId, JSON.parse(JSON.stringify(backup)));
    expect(sum.unmatched).toBe(0);
    expect(sum.attempts).toBe(3);
    const bobPde = await m.analytics.loadAnalytics(bobId, PDE);
    const bobPmle = await m.analytics.loadAnalytics(bobId, PMLE);
    expect(bobPde.agg.totalAttempts).toBe(2);
    expect(bobPde.theory.completed).toBe(1);
    expect(bobPmle.agg.totalAttempts).toBe(1);
    expect(await m.prisma.practiceSession.count({ where: { userId: bobId, versionId: PDE } })).toBe(2);
    expect(await m.prisma.practiceSession.count({ where: { userId: bobId, versionId: PMLE } })).toBe(0);
    expect(await m.importCert.pmleSnapshot(m.prisma)).toEqual(pmleBefore);
  });
});
