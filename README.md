# Cert 66

**Turn the questions you miss into your next study session.**

Cert 66 is a study portal for Google Cloud certification candidates. Instead of cross-referencing a PDF, an answer key and a spreadsheet of mistakes, you can practise a question, see the reasoning and come back to the concept you missed. [Get started →](#getting-started)

## Available certifications

Published in the shared catalog, checked 11 December 2026:

- **Professional Machine Learning Engineer (PMLE) · v2026** — 339 questions, 6 exam domains and 149 theory concepts.
- **Professional Data Engineer (PDE) · v2026** — 469 questions, 5 exam domains and 67 theory concepts.

## How to study

- **Start with the blueprint.** Browse questions by exam domain and objective, then practise a single concept. The theory checklist shows what you’ve covered beyond the questions you’ve answered.
- **Read the reasoning.** Review explanations and, where a question uses one, its diagram or exhibit. Answer labels distinguish agreement between sources from a single-source key or a disputed answer.
- **Test under time pressure.** Switch from practice with feedback to a timed mock drawn by domain weight. Afterwards, use your domain accuracy and incorrect-answer list to decide what to practise next.
- **Keep a useful revision list.** Bookmark a good example, mark a question to retry, or flag confusing wording and add a personal note. Each has a place to return to; there’s no need to remember a PDF page number.

**Shared questions, personal history.** Learners can read the published bank, not edit it. Attempts, notes and progress are saved to PostgreSQL under the signed-in account. Use the same email against the same database on another device to pick up saved work. Pending offline edits stay in the original browser. A new content version starts fresh; earlier results remain in history.

**Under the hood:** Next.js App Router, React, TypeScript and Tailwind CSS, with server actions and route handlers backed by Prisma. Admins can inspect coverage and quality; new banks are published outside the app. Email sign-in doesn’t verify mailbox ownership, so protect a [shared deployment](docs/DEPLOYMENT.md) with company access controls.

## Getting started

**Prerequisites:** Git, npm 8+ and Python 3.12+ with `venv` and pip. Use Node **24.12 or later on the 24.x line** with its bundled npm for the simplest setup. The [locked dependencies](package-lock.json) accept stable Node **20.x from 20.19**, **22.x from 22.13**, or **24 and later** on macOS. npm enforces package engine requirements during installation. If your Mac’s `python3` is older than 3.12, use `python3.12` in the command below.

**Database access:** The [template](.env.example) sets the learner role, database endpoint and sign-in domain. If it already has a working learner credential, there is nothing to enter. The committed copy has a password placeholder: you’ll need a restricted learner credential from the administrator for the final connection check.

Paste this into Bash or Zsh from the **parent directory** where you want the clone. The first line stops before creating anything if a database URL is already set in your shell; in that case, use a clean terminal so both setup and the app read `.env`.

```bash
test -z "${DATABASE_URL:-}${DIRECT_URL:-}" &&
mkdir PMLE_PREP &&
git clone https://github.com/AnandDeshmukh66/PMLE_PREP.git PMLE_PREP &&
cd ./PMLE_PREP &&
(umask 077; cp -n .env.example .env) &&
npm install --include=dev --engine-strict &&
python3 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
npm run db:check
```

### What the last step checks

Setup copies the template as-is before installing Node dependencies, so Prisma can generate the right client. It never replaces an existing directory or `.env`. If the final check fails because the placeholder is still present, set the administrator-supplied `DATABASE_URL` **only in the ignored `.env`** and retry `npm run db:check` from the clone. No reinstall or export is needed. Leave admin settings and `DIRECT_URL` unset.

[`db:check`](scripts/db-check.mjs) validates the database provider and can regenerate **local** Prisma files. It reports the target and sign-in domains, then reads active certifications whose **current version is published**, listing each version label and its stored question count. It fails on a connection or query error or an empty catalog. It doesn’t test progress writes, migrate, seed or publish. **Don’t run `npm run setup` against the shared database.** Use a separate database branch for development: signing in and practising *do* write data.

### Troubleshooting

- **Wrong target or missing certification?** Shell variables and `.env.local` take precedence over `.env`. Confirm the reported target with the administrator before starting the app. A passing check means at least one bank is published, not necessarily both.
- **Rebuilding a question bank?** The five pins in [requirements.txt](requirements.txt) cover the Python tools. The `ingest:python` and `pde:bank` [npm scripts](package.json) look for `../.venv/bin/python`, outside the clone. Use `.venv/bin/python` to run their Python entry points instead. Neither rebuild is needed to study.

### Start studying

Stay in the same terminal. Start the server, open **<http://localhost:3000>**, sign in with your company email and choose a certification.

```bash
npm run dev
```
