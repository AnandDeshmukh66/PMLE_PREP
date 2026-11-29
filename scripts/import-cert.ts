/**
 * Draft-only import of a certification bank (e.g. data/pde/processed/pde_bank.json) into one content version.
 * Never publishes: publication is the separate, explicitly confirmed step `scripts/publish-cert.ts`.
 *
 *   npx tsx scripts/import-cert.ts --cert pde --version ver_pde_2026 --label 2026 --bank data/pde/processed/pde_bank.json
 *
 * An existing draft with the same label blocks the import unless it is completely empty and --replace-empty-draft is
 * given, in which case that empty draft is deleted (audited) first.
 *
 * Idempotent: an unchanged bank is skipped; a changed bank refreshes the draft's content tables in place. Reviewer
 * duplicate decisions and review-queue resolutions are kept. Only rows of the target version are written, and the
 * PMLE version is checked before and after the import to prove it did not change. PMLE uses scripts/import-db.ts.
 */
import fs from "node:fs";
import path from "node:path";
import { PrismaClient } from "@prisma/client";
import { rebuildCanonicals } from "../lib/canonicalize";
import { isEditableStatus, LEGACY_PMLE_SLUG, LEGACY_PMLE_VERSION_ID } from "../lib/cert-rules";
import { sha256 } from "../lib/fingerprint";
import { computeInventory } from "../lib/inventory";
import { parseJson } from "../lib/json";
import { refreshReviewQueue } from "../lib/review-queue";
import { assertEditable, computeFingerprint, deleteDraft, refreshVersionStats, VersionError } from "../lib/versions";

const ROOT = path.resolve(__dirname, "..");

type Option = { label: string; text: string };

export type CertBank = {
  generated_at: string;
  certification: { slug: string; code: string; name: string; provider: string; description: string };
  version: { id: string; label: string; guide_title: string };
  sources_meta: { id: string; name: string; kind: string; file_name: string | null; declared_count: number | null; extracted_count: number }[];
  taxonomy: { domains: { number: number; title: string; weight_percent: number | null; objectives: { code: string; title: string; considerations: string[] }[] }[] };
  concepts: { id: string; domain: number; objective: string; secondaryObjectives?: string[]; category: string; name: string; description: string; priority: string; guideStatus: string; keywords: string[] }[];
  sources: {
    source: string;
    source_key: string;
    source_qnum: number;
    page: number | null;
    page_end?: number | null;
    url: string | null;
    origin_url?: string | null;
    topic_label?: string | null;
    stem: string;
    options: Option[];
    claims: unknown[];
    answer_primary: string[];
    explanation: string | null;
    discussion: unknown[];
    images: unknown[];
    raw_text?: string | null;
    raw?: { extraction_method?: string } & Record<string, unknown>;
    issues: string[];
    extraction_confidence: number;
    content_hash: string;
    stem_hash: string;
    legacy_status: string;
    legacy_hits: unknown[];
    classification: Record<string, unknown>;
  }[];
  duplicate_pairs: { a: string; b: string; stage: string; score: number; stem_ratio: number; option_sim: number; cosine?: number | null; number_mismatch?: string[]; answers_agree?: boolean; decision: string; reason: string }[];
  report: Record<string, unknown>;
};

export type CertImportOptions = {
  cert: string;
  versionId: string;
  label: string;
  bankPath: string;
  actor?: string;
  writeReport?: boolean;
  /** Delete an existing draft with the same label if, and only if, it has no content, jobs or learner activity. */
  replaceEmptyDraft?: boolean;
};

/** Read-only snapshot of the PMLE version, used to prove another certification's import or publish left it untouched. */
export async function pmleSnapshot(db: PrismaClient) {
  const v = await db.contentVersion.findUnique({ where: { id: LEGACY_PMLE_VERSION_ID }, select: { status: true, fingerprint: true, questionCount: true, updatedAt: true } });
  if (!v) return null;
  const where = { versionId: LEGACY_PMLE_VERSION_ID };
  const [questions, occurrences, claims, explanations, domains, objectives, concepts, duplicates] = await Promise.all([
    db.canonicalQuestion.count({ where: { ...where, active: true } }),
    db.sourceOccurrence.count({ where }),
    db.answerClaim.count({ where }),
    db.explanation.count({ where }),
    db.examDomain.count({ where }),
    db.examObjective.count({ where }),
    db.theoryConcept.count({ where }),
    db.duplicateCandidate.count({ where }),
  ]);
  return {
    status: v.status,
    storedFingerprint: v.fingerprint,
    contentFingerprint: await computeFingerprint(db, LEGACY_PMLE_VERSION_ID),
    updatedAt: v.updatedAt.toISOString(),
    counts: { questions, occurrences, claims, explanations, domains, objectives, concepts, duplicates },
  };
}

export function assertSameSnapshot(before: Awaited<ReturnType<typeof pmleSnapshot>>, after: Awaited<ReturnType<typeof pmleSnapshot>>) {
  if (JSON.stringify(before) !== JSON.stringify(after)) {
    throw new Error(`PMLE version ${LEGACY_PMLE_VERSION_ID} changed during the operation.\nbefore: ${JSON.stringify(before)}\nafter:  ${JSON.stringify(after)}`);
  }
}

/** Mapping provenance labels of earlier PDE banks; they overstated AI-assisted review as manual verification. */
const RENAMED_PROVENANCE: Record<string, string> = { semantically_reviewed: "ai_semantic_review", manually_verified: "ai_targeted_review" };

function checkBank(bank: CertBank, opts: CertImportOptions) {
  if (bank.certification?.slug !== opts.cert) throw new VersionError(`Bank is for certification '${bank.certification?.slug}', not '${opts.cert}'.`);
  if (bank.version?.id !== opts.versionId || bank.version.label !== opts.label) throw new VersionError(`Bank is for version ${bank.version?.id} (${bank.version?.label}), not ${opts.versionId} (${opts.label}).`);
  if (!bank.sources_meta?.length) throw new VersionError("Bank declares no question sources (sources_meta).");
  const sourceIds = new Set(bank.sources_meta.map((s) => s.id));
  const keys = new Set<string>();
  for (const s of bank.sources) {
    if (!sourceIds.has(s.source) || !s.source_key.startsWith(`${s.source}:`)) throw new VersionError(`${s.source_key}: unknown source '${s.source}'.`);
    if (keys.has(s.source_key)) throw new VersionError(`${s.source_key} appears twice in the bank.`);
    keys.add(s.source_key);
    const provenance = s.classification?.provenance;
    if (typeof provenance === "string" && provenance in RENAMED_PROVENANCE)
      throw new VersionError(`${s.source_key}: mapping provenance '${provenance}' was renamed to '${RENAMED_PROVENANCE[provenance]}' because the review was AI-assisted, not human verification. Regenerate the bank with npm run pde:bank.`);
  }
  for (const p of bank.duplicate_pairs) if (!keys.has(p.a) || !keys.has(p.b)) throw new VersionError(`Duplicate pair ${p.a}|${p.b} references unknown questions.`);
  const objectives = new Set(bank.taxonomy.domains.flatMap((d) => d.objectives.map((o) => o.code)));
  for (const c of bank.concepts) if (!objectives.has(c.objective)) throw new VersionError(`Concept ${c.id} references unknown objective ${c.objective}.`);
}

/** Rows in the draft that the bank no longer contains would silently survive an upsert; refuse instead. */
async function assertNoStaleRows(db: PrismaClient, versionId: string, bank: CertBank) {
  const [occs, objectives, concepts, domains, sources] = await Promise.all([
    db.sourceOccurrence.findMany({ where: { versionId }, select: { sourceKey: true } }),
    db.examObjective.findMany({ where: { versionId }, select: { code: true } }),
    db.theoryConcept.findMany({ where: { versionId }, select: { id: true } }),
    db.examDomain.findMany({ where: { versionId }, select: { number: true } }),
    db.questionSource.findMany({ where: { versionId }, select: { id: true } }),
  ]);
  const missing = (label: string, inDraft: (string | number)[], inBank: (string | number)[]) => {
    const keep = new Set(inBank);
    return inDraft.filter((k) => !keep.has(k)).map((k) => `${label} ${k}`);
  };
  const stale = [
    ...missing("question", occs.map((o) => o.sourceKey), bank.sources.map((s) => s.source_key)),
    ...missing("objective", objectives.map((o) => o.code), bank.taxonomy.domains.flatMap((d) => d.objectives.map((o) => o.code))),
    ...missing("concept", concepts.map((c) => c.id), bank.concepts.map((c) => c.id)),
    ...missing("domain", domains.map((d) => d.number), bank.taxonomy.domains.map((d) => d.number)),
    ...missing("source", sources.map((s) => s.id), bank.sources_meta.map((s) => s.id)),
  ];
  if (stale.length) throw new VersionError(`Draft ${versionId} contains rows the bank does not (${stale.slice(0, 10).join(", ")}${stale.length > 10 ? ", ..." : ""}). Delete the draft and import again.`, "CONFLICT");
}

/** Everything that would make a version non-empty: content, ingestion state, and learner activity tied to it. */
async function versionContents(db: PrismaClient, versionId: string) {
  const where = { versionId };
  const [sources, occurrences, questions, domains, objectives, concepts, duplicates, issues, importRuns, jobs, sessions, studyTasks] = await Promise.all([
    db.questionSource.count({ where }),
    db.sourceOccurrence.count({ where }),
    db.canonicalQuestion.count({ where }),
    db.examDomain.count({ where }),
    db.examObjective.count({ where }),
    db.theoryConcept.count({ where }),
    db.duplicateCandidate.count({ where }),
    db.importIssue.count({ where }),
    db.importRun.count({ where }),
    db.ingestionJob.count({ where }),
    db.practiceSession.count({ where }),
    db.studyTaskCompletion.count({ where }),
  ]);
  return { sources, occurrences, questions, domains, objectives, concepts, duplicates, issues, importRuns, jobs, sessions, studyTasks };
}

async function targetDraft(db: PrismaClient, bank: CertBank, opts: CertImportOptions) {
  const c = bank.certification;
  const meta = { code: c.code, name: c.name, provider: c.provider, description: c.description, status: "active" };
  const cert = await db.certification.upsert({ where: { slug: c.slug }, create: { id: `cert_${c.slug}`, slug: c.slug, ...meta, createdBy: opts.actor ?? "import" }, update: meta });
  const existing = await db.contentVersion.findUnique({ where: { id: opts.versionId } });
  if (existing) {
    if (existing.certificationId !== cert.id) throw new VersionError(`Version ${opts.versionId} belongs to another certification.`, "CONFLICT");
    return existing;
  }
  const sameLabel = await db.contentVersion.findUnique({ where: { certificationId_label: { certificationId: cert.id, label: opts.label } } });
  if (sameLabel) {
    const contents = await versionContents(db, sameLabel.id);
    const empty = sameLabel.status === "draft" && !sameLabel.publishedAt && Object.values(contents).every((n) => n === 0);
    if (!opts.replaceEmptyDraft || !empty) {
      throw new VersionError(
        `${c.code} already has a ${sameLabel.status} version labelled "${opts.label}" (${sameLabel.id}; ${JSON.stringify(contents)}). ` +
          (empty ? "It is an empty draft: rerun with --replace-empty-draft to delete it and import into " + opts.versionId + "." : "It is not an empty draft, so it is never replaced; use another label."),
        "CONFLICT",
      );
    }
    await deleteDraft(db, sameLabel.id, opts.actor ?? "import");
  }
  return db.contentVersion.create({ data: { id: opts.versionId, certificationId: cert.id, label: opts.label, status: "draft", guideTitle: bank.version.guide_title, createdBy: opts.actor ?? "import" } });
}

export async function importCertBank(db: PrismaClient, opts: CertImportOptions) {
  if (opts.cert === LEGACY_PMLE_SLUG || opts.versionId === LEGACY_PMLE_VERSION_ID) throw new VersionError("PMLE is imported with scripts/import-db.ts, not import-cert.ts.");
  const raw = fs.readFileSync(opts.bankPath);
  const bankHash = sha256(raw);
  const bank: CertBank = JSON.parse(raw.toString("utf8"));
  checkBank(bank, opts);

  const before = await pmleSnapshot(db);
  const version = await targetDraft(db, bank, opts);
  const versionId = version.id;
  const last = await db.importRun.findFirst({ where: { versionId, status: "succeeded" }, orderBy: { id: "desc" } });
  const lastHash = last ? parseJson<{ bank_hash?: string }>(last.summary, {}).bank_hash : undefined;
  if (!isEditableStatus(version.status)) {
    if (lastHash === bankHash) return { runId: last!.id, skipped: true as const, versionId, status: version.status, reason: `Version ${version.label} is ${version.status}; bank unchanged.` };
    throw new VersionError(`Version ${version.label} is ${version.status} and immutable. Import a changed bank into a new draft version.`, "LOCKED");
  }
  if (lastHash === bankHash) return { runId: last!.id, skipped: true as const, versionId, status: version.status, reason: "Bank unchanged since the last import." };
  await assertEditable(db, versionId);
  await assertNoStaleRows(db, versionId, bank);
  const run = await db.importRun.create({ data: { versionId } });

  await db.$transaction(
    async (tx) => {
      for (const s of bank.sources_meta) {
        const data = { name: s.name, kind: s.kind, fileName: s.file_name, declaredCount: s.declared_count, extractedCount: s.extracted_count };
        await tx.questionSource.upsert({ where: { versionId_id: { versionId, id: s.id } }, create: { versionId, id: s.id, ...data }, update: data });
      }
      let order = 0;
      for (const d of bank.taxonomy.domains) {
        await tx.examDomain.upsert({ where: { versionId_number: { versionId, number: d.number } }, create: { versionId, number: d.number, title: d.title, weightPercent: d.weight_percent }, update: { title: d.title, weightPercent: d.weight_percent } });
        for (const o of d.objectives) {
          const data = { domainNumber: d.number, title: o.title, considerations: JSON.stringify(o.considerations), order: order++ };
          await tx.examObjective.upsert({ where: { versionId_code: { versionId, code: o.code } }, create: { versionId, code: o.code, ...data }, update: data });
        }
      }
      for (let i = 0; i < bank.concepts.length; i++) {
        const c = bank.concepts[i];
        const data = {
          domainNumber: c.domain,
          objectiveCode: c.objective,
          secondaryObjectives: JSON.stringify(c.secondaryObjectives ?? []),
          category: c.category,
          name: c.name,
          description: c.description,
          priority: c.priority,
          guideStatus: c.guideStatus,
          keywords: JSON.stringify(c.keywords),
          order: i,
        };
        await tx.theoryConcept.upsert({ where: { versionId_id: { versionId, id: c.id } }, create: { versionId, id: c.id, ...data }, update: data });
      }
      for (const s of bank.sources) {
        const data = {
          sourceId: s.source,
          sourceQnum: s.source_qnum,
          page: s.page ?? null,
          pageEnd: s.page_end ?? null,
          url: s.url,
          originUrl: s.origin_url ?? null,
          topicLabel: s.topic_label ?? null,
          stem: s.stem,
          options: JSON.stringify(s.options),
          answerLabels: JSON.stringify(s.answer_primary),
          rawText: s.raw_text ?? null,
          rawJson: s.raw ? JSON.stringify(s.raw) : null,
          explanation: s.explanation,
          discussion: JSON.stringify(s.discussion ?? []),
          images: JSON.stringify(s.images ?? []),
          issues: JSON.stringify(s.issues),
          extractionConfidence: s.extraction_confidence,
          extractionMethod: s.raw?.extraction_method ?? "pipeline",
          contentHash: s.content_hash,
          stemHash: s.stem_hash,
          legacyStatus: s.legacy_status,
          legacyHits: JSON.stringify(s.legacy_hits),
          classification: JSON.stringify(s.classification),
          claims: JSON.stringify(s.claims),
          lastImportRunId: run.id,
        };
        await tx.sourceOccurrence.upsert({ where: { versionId_sourceKey: { versionId, sourceKey: s.source_key } }, create: { versionId, sourceKey: s.source_key, ...data }, update: data });
      }
      for (const p of bank.duplicate_pairs) {
        const pairKey = `${p.a}|${p.b}`;
        const metrics = {
          aKey: p.a,
          bKey: p.b,
          stage: p.stage,
          score: p.score,
          stemRatio: p.stem_ratio,
          optionSim: p.option_sim,
          cosine: p.cosine ?? null,
          numberMismatch: JSON.stringify(p.number_mismatch ?? []),
          answersAgree: !!p.answers_agree,
          suggestedDecision: p.decision,
          reason: p.reason,
        };
        const where = { versionId_pairKey: { versionId, pairKey } };
        const existing = await tx.duplicateCandidate.findUnique({ where });
        if (!existing) await tx.duplicateCandidate.create({ data: { versionId, pairKey, ...metrics, status: p.decision } });
        else {
          const userDecided = existing.status === "approved" || existing.status === "rejected";
          await tx.duplicateCandidate.update({ where, data: { ...metrics, ...(userDecided ? {} : { status: p.decision }) } });
        }
      }
    },
    { timeout: 300_000, maxWait: 20_000 },
  );

  const rebuild = await rebuildCanonicals(db, { versionId });
  await refreshReviewQueue(db, versionId, { runId: run.id });
  await refreshVersionStats(db, versionId, { hashes: true });
  const summary = await computeInventory(db, versionId);
  const after = await pmleSnapshot(db);
  const final = { ...bank.report, final: summary, rebuild, import_run: run.id, bank_hash: bankHash, version_id: versionId, version_status: "draft", pmle_unchanged: true, pmle: after };
  try {
    assertSameSnapshot(before, after);
  } catch (e) {
    await db.importRun.update({ where: { id: run.id }, data: { finishedAt: new Date(), status: "failed", summary: JSON.stringify({ ...final, pmle_unchanged: false, error: String(e) }) } });
    throw e;
  }
  await db.importRun.update({ where: { id: run.id }, data: { finishedAt: new Date(), status: "succeeded", summary: JSON.stringify(final) } });
  if (opts.writeReport !== false) writeReports(opts.cert, final);
  return { runId: run.id, skipped: false as const, versionId, status: "draft", rebuild, summary };
}

function writeReports(cert: string, final: Record<string, unknown>) {
  const dir = path.join(ROOT, "data", cert, "reports");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "import_report.json"), JSON.stringify(final, null, 1));
  const f = final.final as Awaited<ReturnType<typeof computeInventory>>;
  const r = final.rebuild as { groups: number; created: number; merged: number; retired: number };
  const lines = [
    `# ${cert.toUpperCase()} draft import report`,
    ``,
    `Bank generated: ${final.generated_at}. Version \`${final.version_id}\` is left as a **draft**; publishing is a separate step (\`scripts/publish-cert.ts\`).`,
    ``,
    `| Measure | Value |`,
    `|---|---|`,
    `| Source occurrences | ${f.sourceOccurrences} |`,
    `| Active questions | ${f.uniqueQuestions} |`,
    `| Every occurrence is its own question | ${f.identityHolds ? "yes" : "no"} |`,
    `| Canonical groups / created / merged / retired | ${r.groups} / ${r.created} / ${r.merged} / ${r.retired} |`,
    `| Verification | ${Object.entries(f.byVerification).map(([k, v]) => `${k} ${v}`).join(", ")} |`,
    `| By domain | ${Object.entries(f.byDomain).map(([k, v]) => `${k}: ${v}`).join(", ")} |`,
    `| Legacy status | ${Object.entries(f.byLegacy).map(([k, v]) => `${k} ${v}`).join(", ")} |`,
    `| Duplicate candidates by status | ${Object.entries(f.duplicateCandidates).map(([k, v]) => `${k} ${v}`).join(", ")} |`,
    `| Multi-select / with images | ${f.multiSelect} / ${f.withImages} |`,
    `| Open review items | ${f.openReviewItems} |`,
    `| PMLE version unchanged | ${final.pmle_unchanged ? "yes" : "no"} |`,
    ``,
  ];
  fs.writeFileSync(path.join(dir, "import_report.md"), lines.join("\n"));
}

async function main() {
  const args = process.argv.slice(2);
  const arg = (name: string) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
  const cert = arg("--cert");
  const versionId = arg("--version");
  const label = arg("--label");
  const bankPath = arg("--bank");
  if (!cert || !versionId || !label || !bankPath) {
    console.error("Usage: npx tsx scripts/import-cert.ts --cert <slug> --version <versionId> --label <label> --bank <path> [--actor <email>] [--replace-empty-draft]");
    process.exit(2);
  }
  if (args.includes("--publish")) {
    console.error("import-cert.ts never publishes. Review the draft, then run scripts/publish-cert.ts --version <id> --actor <email> --confirm-publish.");
    process.exit(2);
  }
  const db = new PrismaClient();
  try {
    const res = await importCertBank(db, { cert, versionId, label, bankPath: path.resolve(bankPath), actor: arg("--actor"), replaceEmptyDraft: args.includes("--replace-empty-draft") });
    console.log(JSON.stringify(res, null, 1));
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
