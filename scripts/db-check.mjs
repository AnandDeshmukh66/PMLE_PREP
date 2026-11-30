#!/usr/bin/env node
/**
 * Non-destructive, read-only startup check for first-time setup (`npm run db:check`).
 * Verifies .env configuration, ensures the Prisma client matches DATABASE_URL,
 * and confirms the shared question bank is reachable in Neon PostgreSQL.
 * Never prints passwords or connection strings, and never writes to the database.
 */
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function loadDotEnv() {
  for (const name of [".env.local", ".env"]) {
    const file = path.join(root, name);
    if (!fs.existsSync(file)) continue;
    for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
      const m = /^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/.exec(line);
      if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
    }
  }
}

function describeSafe(url) {
  if (/^file:/i.test(url)) return `SQLite (${url.slice(5)})`;
  try {
    const u = new URL(url);
    return `PostgreSQL ${u.hostname}${u.pathname} (schema ${u.searchParams.get("schema") ?? "public"}, ${u.hostname.includes("-pooler") ? "pooled" : "direct"})`;
  } catch {
    return "invalid URL";
  }
}

loadDotEnv();

const ensure = spawnSync(process.execPath, [path.join(root, "scripts", "db.mjs"), "ensure"], { stdio: "inherit", cwd: root, env: process.env });
if ((ensure.status ?? 1) !== 0) process.exit(ensure.status ?? 1);

const url = (process.env.DATABASE_URL ?? "").trim();
if (/^postgres(ql)?:\/\//i.test(url) && !process.env.DIRECT_URL) process.env.DIRECT_URL = url;

console.log(`[check] Database target: ${describeSafe(url)}`);
const domains = (process.env.ALLOWED_EMAIL_DOMAINS ?? "").trim();
console.log(`[check] Allowed sign-in domains: ${domains || "(not set — add ALLOWED_EMAIL_DOMAINS=\"66degrees.com\" in .env)"}`);

const { PrismaClient } = await import("@prisma/client");
const prisma = new PrismaClient();

try {
  const certs = await prisma.certification.findMany({
    where: { status: "active", currentVersion: { status: "published" } },
    select: {
      code: true,
      name: true,
      currentVersion: { select: { label: true, questionCount: true } },
    },
    orderBy: [{ createdAt: "asc" }, { code: "asc" }],
  });
  if (!certs.length) {
    console.error("[check] Connected to the database, but no published certifications were found.");
    process.exit(1);
  }
  console.log("[check] Connected! Published certifications available:");
  for (const c of certs) {
    console.log(`        - ${c.code} (${c.name}) · v${c.currentVersion.label} · ${c.currentVersion.questionCount} questions`);
  }
  console.log("[check] Setup looks good. Run `npm run dev` and open http://localhost:3000.");
} catch (err) {
  console.error("[check] Could not connect to the database.");
  console.error(`[check] Details: ${err instanceof Error ? err.message.split("\n")[0] : String(err)}`);
  console.error("[check] Troubleshooting:");
  console.error("        1. Check that DATABASE_URL in .env matches the value from the administrator.");
  console.error("        2. Make sure you are connected to the internet (and not blocked by a firewall/VPN on port 5432).");
  console.error("        3. If Neon just woke up from sleep, run `npm run db:check` again in a few seconds.");
  process.exit(1);
} finally {
  await prisma.$disconnect();
}
