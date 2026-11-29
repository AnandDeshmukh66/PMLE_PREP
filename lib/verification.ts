import { labelSig, sortedLabels } from "./json";

export type Verification = "verified" | "source_key" | "contested" | "conflict" | "unknown" | "user_verified";

export type ClaimInput = {
  kind: string;
  sourceKey?: string | null;
  labels: string[];
  percent?: number | null;
  distribution?: { labels: string[]; percent: number }[] | null;
  incomplete?: boolean;
  unmappable?: boolean;
};

export type VerificationResult = {
  status: Verification;
  correct: string[] | null;
  provisional: string[] | null;
  note: string;
};

export const VERIFICATION_LABEL: Record<Verification, string> = {
  verified: "Verified",
  source_key: "Source key (unverified)",
  user_verified: "Verified by you",
  contested: "Contested",
  conflict: "Answer conflict",
  unknown: "No answer",
};

export const VERIFICATION_HELP: Record<Verification, string> = {
  verified: "Answer keys from two or more independent sources agree, and the community vote does not dispute them.",
  source_key: "Provided by a single third-party source and not contradicted, but not independently verified or officially endorsed.",
  user_verified: "You resolved this answer in the review queue.",
  contested: "A key exists, but evidence disputes it (a dissenting original key, a nearly tied community vote, or the source's own explanation or duplicate copy). Feedback is provisional.",
  conflict: "Sources publish different answers. Feedback is provisional until resolved.",
  unknown: "No source provides an answer.",
};

/** Answer keys published by a source. "source_key" is the generic kind written by the ingestion pipeline. */
const KEY_KINDS = new Set(["pdf_key", "examprepper_answer", "source_key"]);

/**
 * Evidence from an offline answer audit that disputes a key without being a key itself: the source's explanation
 * argues for other options, the source prints the same question again with another key, or a reviewer flagged it.
 */
export const DISSENT_KINDS = new Set(["explanation_key", "duplicate_key", "audit_flag"]);

/** Which source published a key: the sourceKey prefix ("pdf-2027:12" -> "pdf-2027"), else the legacy kind. */
function keySource(c: ClaimInput): string {
  if (c.sourceKey && c.sourceKey.includes(":")) return c.sourceKey.slice(0, c.sourceKey.lastIndexOf(":"));
  return c.kind === "pdf_key" ? "pdf" : c.kind === "examprepper_answer" ? "examprepper" : (c.sourceKey ?? c.kind);
}

const SOURCE_TITLE: Record<string, string> = { pdf: "PDF", examprepper: "ExamPrepper" };
const sourceTitle = (s: string) => SOURCE_TITLE[s] ?? s;

export function isGradable(status: string, gradeContested = false): boolean {
  if (status === "verified" || status === "source_key" || status === "user_verified") return true;
  return gradeContested && status === "contested";
}

const fmt = (l: string[]) => (l.length ? sortedLabels(l).join(", ") : "-");

export function computeVerification(claims: ClaimInput[]): VerificationResult {
  const override = claims.find((c) => c.kind === "user_override" && c.labels.length);
  const community = claims.find((c) => c.kind === "community_vote" && !c.unmappable && c.labels.length);
  const etKey = claims.find((c) => c.kind === "examtopics_key" && !c.unmappable && c.labels.length);
  const keys = claims.filter((c) => KEY_KINDS.has(c.kind) && !c.incomplete && !c.unmappable && c.labels.length);
  const partialKeys = claims.filter((c) => KEY_KINDS.has(c.kind) && c.incomplete && c.labels.length);
  const dissents = claims.filter((c) => DISSENT_KINDS.has(c.kind) && !c.unmappable && c.labels.length);

  if (override) {
    return { status: "user_verified", correct: sortedLabels(override.labels), provisional: sortedLabels(override.labels), note: "Resolved manually in the review queue." };
  }
  if (!keys.length) {
    const completes = partialKeys.length ? dissents.find((d) => d.kind === "explanation_key" && partialKeys.every((p) => p.labels.every((l) => d.labels.includes(l)))) : undefined;
    if (completes) {
      return { status: "contested", correct: null, provisional: sortedLabels(completes.labels), note: `The source's key (${fmt(partialKeys[0].labels)}) is incomplete for this multi-select question; its explanation names ${fmt(completes.labels)}.` };
    }
    const fallback = community ?? etKey ?? partialKeys[0];
    if (!fallback) return { status: "unknown", correct: null, provisional: null, note: "No source provides an answer key." };
    return { status: "contested", correct: null, provisional: sortedLabels(fallback.labels), note: "No complete answer key; only weaker claims exist." };
  }

  const sigs = [...new Set(keys.map((k) => labelSig(k.labels)))];
  const communityTop = community ? labelSig(community.labels) : null;
  if (sigs.length > 1) {
    const preferred = communityTop && sigs.includes(communityTop) ? community!.labels : keys.find((k) => k.kind === "examprepper_answer")?.labels ?? keys[0].labels;
    const parts = keys.map((k) => `${sourceTitle(keySource(k))}: ${fmt(k.labels)}`);
    if (community) parts.push(`community ${community.percent ?? "?"}%: ${fmt(community.labels)}`);
    return { status: "conflict", correct: null, provisional: sortedLabels(preferred), note: `Sources disagree (${parts.join("; ")}).` };
  }

  const agreed = sortedLabels(keys[0].labels);
  const agreedSig = labelSig(agreed);
  for (const p of partialKeys) {
    if (!sortedLabels(p.labels).every((l) => agreed.includes(l))) {
      return { status: "conflict", correct: null, provisional: agreed, note: `Partial key (${fmt(p.labels)}) is not contained in ${fmt(agreed)}.` };
    }
  }
  for (const d of dissents) {
    if (d.kind === "audit_flag") {
      return { status: "contested", correct: null, provisional: agreed, note: `An answer audit found the source's key (${fmt(agreed)}) questionable or self-contradictory.` };
    }
    if (labelSig(d.labels) === agreedSig) continue;
    const note =
      d.kind === "explanation_key"
        ? `The source's own explanation argues for ${fmt(d.labels)}, not its printed key (${fmt(agreed)}).`
        : `The source prints this question again with a different key (${fmt(d.labels)} in this question's option order, instead of ${fmt(agreed)}).`;
    return { status: "contested", correct: null, provisional: agreed, note };
  }
  if (etKey && labelSig(etKey.labels) !== agreedSig) {
    return { status: "contested", correct: null, provisional: agreed, note: `ExamTopics' original key (${fmt(etKey.labels)}) differs from the published answer (${fmt(agreed)}).` };
  }
  if (community) {
    const dist = [...(community.distribution ?? [])].sort((a, b) => b.percent - a.percent);
    const top = community.percent ?? dist[0]?.percent ?? 0;
    const second = dist[1]?.percent ?? 0;
    if (communityTop !== agreedSig && top >= 50) {
      return { status: "contested", correct: null, provisional: agreed, note: `Community majority (${top}%) chose ${fmt(community.labels)}, not ${fmt(agreed)}.` };
    }
    if (top <= 55 && second >= 30) {
      return { status: "contested", correct: null, provisional: agreed, note: `Community vote is nearly tied (${top}% vs ${second}%).` };
    }
  }
  const rank = (s: string) => (s === "pdf" ? 0 : s === "examprepper" ? 1 : 2);
  const sources = [...new Set(keys.map(keySource))].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
  const partialNote = partialKeys.length ? ` ${partialKeys.some((p) => keySource(p) === "pdf") ? "The PDF" : "A source"} lists an incomplete key for this multi-select question.` : "";
  const agree = community ? `; community ${community.percent}% agree` : "";
  if (sources.length >= 2) {
    const names = sources.length === 2 ? sources.map(sourceTitle).join(" and ") : `${sources.length} sources (${sources.map(sourceTitle).join(", ")})`;
    return { status: "verified", correct: agreed, provisional: agreed, note: `${names} keys agree on ${fmt(agreed)}${agree}.${partialNote}` };
  }
  const only = sources[0] === "pdf" ? "the PDF" : sourceTitle(sources[0]);
  return { status: "source_key", correct: agreed, provisional: agreed, note: `Only ${only} provides a key (${fmt(agreed)})${agree}.${partialNote}` };
}
