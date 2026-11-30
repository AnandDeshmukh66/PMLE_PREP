# PMLE Prep

A study portal for Google Cloud certification exam preparation — practise questions, get instant feedback, run timed mock exams, and track your readiness without scrolling through giant PDFs.

## Available certifications

- **Professional Machine Learning Engineer (PMLE)** — 339 questions mapped to the 2026 exam guide, with 149 theory concepts.
- **Professional Data Engineer (PDE)** — 469 questions mapped to the 2026 exam guide, with 67 theory concepts.

## Main features

- **Dashboard:** overall progress, domain readiness, weak areas, and "continue where you left off".
- **Practice:** focused sessions by domain, topic, incorrect answers, unattempted questions, or weak areas.
- **Mock Examination:** timed exam-style tests weighted to match the official exam blueprint.
- **Questions & Review:** browse all questions, write personal notes, bookmark, flag, and review your **Marked for Review**, **Flagged**, **Incorrect**, and **Bookmarks** lists.
- **Theory Checklist & Study Plan:** concept checklist and a day-by-day schedule based on your exam date.
- **Exam Blueprint & Analytics:** domain weights, accuracy trends, and revision priorities.
- **Settings:** study preferences and personal JSON backup/restore (**Download My Backup**).

---

## Prerequisites

- [Node.js](https://nodejs.org/) **20.9 or newer** (includes `npm`)
- [Git](https://git-scm.com/)
- An internet connection (to reach the central Neon PostgreSQL database)
- The `DATABASE_URL` value provided privately by the administrator

Check your installed versions:

```bash
node -v
npm -v
```

---

## 1. Clone and install

```bash
git clone https://github.com/AnandDeshmukh66/PMLE_PREP.git
cd PMLE_PREP
npm install
```

## 2. Configure your environment

Create your local `.env` file from the template:

```bash
cp .env.example .env
```

Open `.env` in any text editor and fill in the required values:

1. **`DATABASE_URL`** — paste the restricted PostgreSQL connection string sent to you privately by the administrator.
2. **`ALLOWED_EMAIL_DOMAINS`** — keep this set to `"66degrees.com"`.

Leave all administrator settings (`DIRECT_URL`, `ADMIN_EMAILS`, `ADMIN_ACCESS_CODE`) blank or commented out.

> **Keep `.env` private:** `.env` is ignored by Git and must **never** be committed or shared.

## 3. Database setup

- **Central database:** All certifications, questions, and user progress are stored in a central **Neon PostgreSQL** cloud database.
- **No migrations or seeding needed:** The shared PMLE and PDE question banks are already loaded in Neon. **Do not run `npm run setup` or `npm run db:migrate`** — those are for administrators only.
- **No local SQLite database is used:** Your progress is saved directly to Neon, not to a local file on your machine.

Verify your configuration and connection (read-only check):

```bash
npm run db:check
```

You should see a confirmation that both **PMLE** and **PDE** are reachable.

## 4. Run the application

Start the local server:

```bash
npm run dev
```

Open **<http://localhost:3000>** in your browser.

*(Note: `npm run dev` automatically checks that the Prisma client matches your `.env` before starting.)*

## 5. First-time login

1. Open **<http://localhost:3000>**.
2. Enter your **`@66degrees.com`** company email address (no password required) and click **Continue**.
3. Your personal account is created automatically on first sign-in.
4. Choose **PMLE** or **PDE** from the certification home page and start practising.

The next time you open the app — even after restarting your computer or recloning the repository — sign in with the same `@66degrees.com` email to restore your progress.

---

## Important notes

- **Separate progress per user:** Your answers, mock scores, bookmarks, flags, notes, theory progress, study plan, and settings are stored under your own account and never affect anyone else.
- **Shared read-only question bank:** Everyone studies from the same PMLE and PDE question bank. Learners cannot edit or delete shared questions, answers, or exam versions.
- **Cloud persistence:** Progress autosaves to Neon PostgreSQL as you work. If your internet briefly drops, unsent changes wait safely in your browser and sync once reconnected.
- **No admin access for learners:** Administrator-only views and database tools are disabled for ordinary learner accounts.

### Troubleshooting

- **`DATABASE_URL is not set`:** Make sure you copied `.env.example` to `.env` and pasted the `DATABASE_URL` from the administrator (with no `#` comment at the start of the line).
- **First request is slow or times out:** Neon pauses its database compute when idle and takes 1–2 seconds to wake up. Wait a moment and refresh the page or re-run `npm run db:check`.
- **Cannot connect to database:** Check your internet connection and verify that your VPN or corporate firewall is not blocking outbound PostgreSQL connections (port `5432`).
- **Prisma client mismatch error:** Run `npm run db:generate` and then `npm run dev` again.
- **Sign-in rejected:** Make sure `ALLOWED_EMAIL_DOMAINS="66degrees.com"` is set in `.env` and you are entering a valid `@66degrees.com` address.

---

All the best for your certification exam!
