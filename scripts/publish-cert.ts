/**
 * Explicitly authorized publication of an imported certification draft (never PMLE).
 *
 *   npx tsx scripts/publish-cert.ts --version ver_pde_2026 --expect-questions 469                                  # preflight only (read-only)
 *   npx tsx scripts/publish-cert.ts --version ver_pde_2026 --expect-questions 469 --actor <email> --confirm-publish
 *
 * Preflight (always run, read-only): the version is an editable draft (or in review) of a non-PMLE certification,
 * its last import succeeded, it has exactly the expected number of active questions with every source occurrence its
 * own question, every question is mapped to an objective, `checkReadiness` reports no blocking errors, and the PMLE
 * version's stored fingerprint still matches its content. Only with --confirm-publish does it submit for review and
 * publish (lib/versions.ts), then prove PMLE is unchanged.
 */
import { PrismaClient } from "@prisma/client";
import { LEGACY_PMLE_SLUG, LEGACY_PMLE_VERSION_ID } from "../lib/cert-rules";
import { computeInventory } from "../lib/inventory";
import { parseJson } from "../lib/json";
import { checkReadiness, publishVersion, submitForReview } from "../lib/versions";
import { assertSameSnapshot, pmleSnapshot } from "./import-cert";

export type Preflight = { ok: boolean; errors: string[]; warnings: string[]; facts: Record<string, unknown> };

export async function preflight(db: PrismaClient, versionId: string, expectQuestions: number): Promise<Preflight> {
  const errors: string[] = [];
  const v = await db.contentVersion.findUnique({ where: { id: versionId }, include: { certification: true } });
  if (!v) return { ok: false, errors: [`Version ${versionId} not found.`], warnings: [], facts: {} };
  if (versionId === LEGACY_PMLE_VERSION_ID || v.certification.slug === LEGACY_PMLE_SLUG) errors.push("publish-cert.ts does not publish PMLE.");
  if (v.status !== "draft" && v.status !== "review") errors.push(`Version is ${v.status}; only a draft or a version in review can be published.`);

  const lastRun = await db.importRun.findFirst({ where: { versionId }, orderBy: { id: "desc" } });
  if (!lastRun || lastRun.status !== "succeeded") errors.push(`The last import of ${versionId} did not succeed (${lastRun?.status ?? "never imported"}).`);
  const runSummary = parseJson<{ bank_hash?: string; pmle_unchanged?: boolean }>(lastRun?.summary ?? "{}", {});
  if (lastRun && runSummary.pmle_unchanged !== true) errors.push("The last import did not confirm that PMLE was unchanged.");

  const inv = await computeInventory(db, versionId);
  const readiness = await checkReadiness(db, versionId);
  const [unmapped, excluded, occurrences] = await Promise.all([
    db.canonicalQuestion.count({ where: { versionId, active: true, objectiveCode: null } }),
    db.sourceOccurrence.count({ where: { versionId, excluded: true } }),
    db.sourceOccurrence.count({ where: { versionId } }),
  ]);
  if (inv.uniqueQuestions !== expectQuestions) errors.push(`Expected ${expectQuestions} active questions, found ${inv.uniqueQuestions}.`);
  if (occurrences !== expectQuestions || excluded) errors.push(`Expected ${expectQuestions} included source occurrences, found ${occurrences} (${excluded} excluded).`);
  if (!inv.identityHolds || inv.sourceOccurrences !== inv.uniqueQuestions) errors.push("Not every source occurrence is its own active question.");
  if (unmapped) errors.push(`${unmapped} question(s) are not mapped to an exam objective.`);
  errors.push(...readiness.errors);

  const pmle = await pmleSnapshot(db);
  if (pmle && pmle.status === "published" && pmle.storedFingerprint !== pmle.contentFingerprint) errors.push("PMLE's stored fingerprint no longer matches its content; investigate before publishing anything.");

  return {
    ok: errors.length === 0,
    errors,
    warnings: readiness.warnings,
    facts: {
      certification: v.certification.slug,
      version: { id: v.id, label: v.label, status: v.status },
      currentVersionId: v.certification.currentVersionId,
      lastImportRun: lastRun ? { id: lastRun.id, status: lastRun.status, bankHash: runSummary.bank_hash } : null,
      questions: inv.uniqueQuestions,
      byVerification: inv.byVerification,
      byDomain: inv.byDomain,
      duplicateCandidates: inv.duplicateCandidates,
      openReviewItems: inv.openReviewItems,
      readiness: readiness.stats,
      pmle,
    },
  };
}

export async function publishCert(db: PrismaClient, opts: { versionId: string; expectQuestions: number; actor: string }) {
  const pf = await preflight(db, opts.versionId, opts.expectQuestions);
  if (!pf.ok) throw new Error(`Preflight failed:\n- ${pf.errors.join("\n- ")}`);
  const before = await pmleSnapshot(db);
  const v = await db.contentVersion.findUniqueOrThrow({ where: { id: opts.versionId }, include: { certification: true } });
  if (v.status === "draft") await submitForReview(db, opts.versionId, opts.actor);
  const published = await publishVersion(db, opts.versionId, opts.actor, v.certification.currentVersionId);
  assertSameSnapshot(before, await pmleSnapshot(db));
  return { preflight: pf, published };
}

async function main() {
  const args = process.argv.slice(2);
  const arg = (name: string) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
  const versionId = arg("--version");
  const expectQuestions = Number(arg("--expect-questions"));
  if (!versionId || !Number.isInteger(expectQuestions) || expectQuestions <= 0) {
    console.error("Usage: npx tsx scripts/publish-cert.ts --version <versionId> --expect-questions <n> [--actor <email> --confirm-publish]");
    process.exit(2);
  }
  const db = new PrismaClient();
  try {
    if (!args.includes("--confirm-publish")) {
      const pf = await preflight(db, versionId, expectQuestions);
      console.log(JSON.stringify({ mode: "preflight only (nothing written)", ...pf }, null, 1));
      process.exitCode = pf.ok ? 0 : 1;
      return;
    }
    const actor = arg("--actor");
    if (!actor) {
      console.error("--confirm-publish requires --actor <email> for the audit trail.");
      process.exit(2);
    }
    const res = await publishCert(db, { versionId, expectQuestions, actor });
    console.log(JSON.stringify({ mode: "published", ...res }, null, 1));
  } finally {
    await db.$disconnect();
  }
}

if (typeof require !== "undefined" && typeof module !== "undefined" && require.main === module) {
  main().catch((e) => {
    console.error(e instanceof Error ? e.message : e);
    process.exit(1);
  });
}
