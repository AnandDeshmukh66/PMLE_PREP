# PDE answer verification report

Source: CertyIQ "Professional Data Engineer" question bank PDF (third-party, not affiliated with or endorsed by Google). Every answer key and explanation is the source's claim. Nothing in this bank is Google-verified, and no answer was changed to an AI-generated one.

This report separates three kinds of statement: **source facts** (printed keys, explanations and duplicate copies in the PDF), **review conclusions** (judgements from the local AI-assisted review in Cursor, which are not source facts and not human verification) and **approved decisions** (recorded in `pde_manual_overrides.json`, approved by the human reviewer on 2026-11-28).

## How answers are represented

- **Source key (unverified), 452 questions:** the printed key is the only key. Learners can practise and are graded against it, and the UI labels it as an unverified third-party key.
- **Contested, 17 questions:** the source contradicts itself or its key cannot be relied on. Learners still practise, but get provisional feedback only. These answers count towards accuracy only if the learner turns on contested grading. The printed key is always kept as the source's claim; provisional feedback is shown separately.

## Explanation versus key

- The explanation explicitly states the keyed option(s): **341**, of which 5 were found by review because the automated detector missed the wording (Q338, Q342, Q449, Q453, Q455; listed in `explanation_claim_reviews`). These reviewed claims are metadata only and never become answer keys.
- The explanation makes no explicit letter claim: **126**. A pattern scan found none that names a letter different from its key; Q418 contradicts its key by naming the option's text, not its letter.
- An explicit statement differs from the key (automated detection): **2** (Q231, Q413). Each one has a review decision.

## Contested questions

For duplicate copies, *printed* is the partner's key as printed on its own page, and *here* is the same option re-lettered into this question's option order. The two differ whenever the copies list their options in a different order.

| Question | Printed key (source) | Provisional feedback | Source facts | Review conclusion (AI-assisted) | Approved decision |
|---|---|---|---|---|---|
| Q231 | C | C, D | the stem's '(Choose N)' asks for more answers than the printed key lists; the explanation argues for C, D | The stem says '(Choose two.)' but the printed key lists only C. The source's explanation states that options C and D are the correct choices. The key is incomplete, so the question is graded provisionally (C, D) rather than against the one-letter key. | Provisional C, D (explanation); printed key C kept. |
| Q245 | C | C | Q460 (p. 422) prints the same question with key C (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q460; both kept contested. |
| Q320 | B, D | B, D | Q444 (p. 405) prints the same question with key A (printed), which is B here | The copies disagree on the number of answers (2 here versus 1 in Q444), not on a different single answer: Q444's single key is option B here, one of this copy's keys. | Duplicate conflict with Q444 (two answers versus one); provisional B, D kept; no answer-count instruction added. |
| Q328 | A | A | Q438 (p. 398) prints the same question with key B (printed), which is B here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q438; both kept contested. |
| Q338 | C | C | Q449 (p. 410) prints the same question with key C (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q449; both kept contested. |
| Q340 | B | B | Q442 (p. 403) prints the same question with key C (printed), which is C here; Q454 (p. 416) prints the same question with key B (printed), which is C here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflicts with Q442 and Q454; all three kept contested. |
| Q342 | D | D | Q453 (p. 414) prints the same question with key A (printed), which is C here; Q455 (p. 417) prints the same question with key A (printed), which is C here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflicts with Q453 and Q455; all three kept contested. |
| Q413 | B | B | the explanation's statements about the options conflict with the key | A 'NOT true' question whose key (B) assumes Bigtable IAM could not be granted per table. The source's explanation states the opposite ('IAM does allow control at table level', 'Option A is correct') while still keying B, so it contradicts itself; Bigtable now supports table-level IAM, which makes the premise of the key outdated. Kept for practice with provisional feedback only. | No definitive answer: the explanation identifies several potentially false statements. |
| Q418 | A | A | the explanation argues for C | The key is A (field promotion) but the source's explanation opens with 'The preferred method ... is Salting' (C) and argues for it. Bigtable's schema-design guidance recommends field promotion over salting for time series, so the key is plausible, but the source contradicts itself and the question is not graded authoritatively. | Printed key A versus explanation C left unresolved without authoritative evidence. |
| Q438 | B | B | Q328 (p. 309) prints the same question with key A (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q328; both kept contested. |
| Q442 | C | C | Q340 (p. 320) prints the same question with key B (printed), which is A here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q340; all three kept contested. |
| Q444 | A | A | Q320 (p. 302) prints the same question with key B, D (printed), which is A, C here | The copies disagree on the number of answers (1 here versus 2 in Q320), not on a different single answer: this copy's single key A is one of Q320's keys (A, C here). | Duplicate conflict with Q320 (one answer versus two); provisional A kept. |
| Q449 | C | C | Q338 (p. 319) prints the same question with key C (printed), which is A here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q338; both kept contested. |
| Q453 | A | A | Q342 (p. 322) prints the same question with key D (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q342; all three kept contested. |
| Q454 | B | B | Q340 (p. 320) prints the same question with key B (printed), which is A here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q340; all three kept contested. |
| Q455 | A | A | Q342 (p. 322) prints the same question with key D (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q342; all three kept contested. |
| Q460 | C | C | Q245 (p. 235) prints the same question with key C (printed), which is D here | The source prints the same question elsewhere with a different key; neither copy is graded authoritatively. | Duplicate conflict with Q245; both kept contested. |

Review conclusions about Q413 and Q418 that refer to current Bigtable behaviour come from the reviewer's general knowledge, not from the source, and were not used to choose an answer.
- Q231 approved decision: Keep contested and unscored. Provisional feedback C, D from the source's explanation; the printed key C is preserved.
- Q413 approved decision: Keep contested and unscored. No definitive answer is selected, because the source's explanation identifies several potentially false statements.
- Q418 approved decision: Keep contested and unscored. The disagreement between the printed key A and the explanation's C is not resolved without authoritative evidence.

## Duplicate candidates (all kept as separate questions)

- Candidate pairs: **38** (21 identical, 17 near-identical), covering 70 questions. Every pair is stored as `pending`, so all 469 questions stay available to learners; reviewers see the pairs in Exam Coverage & Quality.
- Case-study questions: Flowlogistic [34, 35, 36, 37, 83], MJTelco [38, 39, 40, 41, 80, 81, 82]. The shared case-study text is removed before comparison, and no case-study pair was produced (0).
- Pairs whose copies are keyed differently: **8** (Q245/Q460, Q320/Q444, Q328/Q438, Q338/Q449, Q340/Q442, Q340/Q454, Q342/Q453, Q342/Q455). Both copies of each are contested, and each copy records every conflicting partner as a separate `duplicate_key` claim.

| Pair | First's printed key | Second's printed key | Second's key in the first's option order | First's key in the second's option order |
|---|---|---|---|---|
| Q245 / Q460 | C | C | D | D |
| Q320 / Q444 | B, D | A | B | A, C |
| Q328 / Q438 | A | B | B | D |
| Q338 / Q449 | C | C | D | A |
| Q340 / Q442 | B | C | C | A |
| Q340 / Q454 | B | B | C | A |
| Q342 / Q453 | D | A | C | D |
| Q342 / Q455 | D | A | C | D |

## Source anomalies and corrections

Every correction is listed in `data/pde/normalized/pde_manual_overrides.json` with its original text, which the extraction keeps unchanged; the bank carries both the original and the corrected text in each corrected question's raw record (`raw.correction_details`, plus the untouched `raw_text`). All 20 corrections were approved by the human reviewer on 2026-11-28 as editorial normalisation. Every page of the PDF has an embedded text layer, so "text extraction error" means an error in that embedded text, not output from a local OCR step.

- **Q88 (options restored from explanation; evidence in the same question):** The question block (PDF page 89) prints only a garbled option A that merges fragments of options A, B and D, so the printed key D is not among the options. The source's own explanation (pages 89-90) repeats all four options in full as '1. A. ... 4. D. ...'. The options are taken from that listing. Two print artifacts are normalised: the broken glyph in 'try¦ catch' is restored as the ellipsis 'try… catch', and the line-wrap duplicate 'Pub/Sub PubSub' in option C is reduced to 'Pub/Sub'. The answer key D is unchanged and agrees with the explanation (dead-letter side output).
- **Q224 (option label corrected; evidence in the same question):** The source prints the third option as 'G.' between B and D, and its key and explanation also say 'G'. The letter is a sequence typo: the option is the third of four. It is relabelled C in the options, the answer key and the four 'G' references in the explanation, so learners see A-D consistently. The option text is unchanged.
- **Q236 (source typo corrected; evidence in the same question):** Option A omits the region letter ('in region Create'); options B, C and D all read 'in region A.' and option A itself later refers to 'when Region A is down'. Only the missing 'A.' is restored; the key C is unaffected.
- **Q434 (pdf text corrected; evidence in the same question):** Embedded PDF text extraction error in the BigQuery view name; the source's own explanation names INFORMATION_SCHEMA.JOBS.
- **Q453 (pdf text corrected; relies on sibling copy Q342; not independently verified):** Embedded PDF text extraction errors in BigQuery ML syntax and a feature name. The same question appears cleanly as Q342 ('TRANSFORM clause within the CREATE MODEL statement', 'average_transaction_amount_last_24_hours', 'time-window').
- **Q455 (pdf text corrected; relies on sibling copy Q342, Q453; not independently verified):** Same embedded PDF text extraction errors as Q453, of which Q455 is a verbatim repeat in the source; the clean wording is in Q342.
- **Q454 (pdf text corrected; relies on sibling copy Q442, Q340; not independently verified):** Heavy embedded PDF text extraction damage to region names and commands, plus an exam-simulator artifact ('Mark this item for later review.') fused into option D. The same question appears cleanly as Q442 (and Q340), whose wording is used for exactly these tokens; the option order of Q454 is unchanged.
- **Q464 (pdf text corrected; relies on sibling copy Q120; not independently verified):** Embedded PDF text extraction errors in the Cloud Monitoring metric names subscription/num_undelivered_messages and instance/storage/used_bytes, and a dropped 'are'. The same question appears cleanly as Q120.
- **Q120 (source typo corrected; evidence in the same question):** The source prints a space inside the metric names in four places; the same names appear unbroken elsewhere in the same options.
- **Q340 (pdf text corrected; relies on sibling copy Q442; not independently verified):** Embedded PDF text extraction error in the region name; the stem and the other options say us-central1.
- **Q442 (pdf text corrected; evidence in the same question):** Stray period inside the region name; the options say us-east1.
- **Q218 (pdf text corrected; evidence in the same question):** The digit 1 of 'Region1' is misread as an apostrophe; the stem names Region2 and Region3 alongside it.
- **Q428 (pdf text corrected; relies on sibling copy Q322; not independently verified):** Embedded PDF text extraction error; the same question appears cleanly as Q322.
- **Q430 (pdf text corrected; relies on sibling copy Q333; not independently verified):** Embedded PDF text extraction error and a stray space in a function name; the same question appears cleanly as Q333.
- **Q435 (pdf text corrected; spelling used throughout the source):** The capital I of 'IoT' is misread as a lowercase l.
- **Q439 (pdf text corrected; relies on sibling copy Q334; not independently verified):** The capital I of 'AI' is misread as a lowercase l; the same question appears cleanly as Q334.
- **Q37 (source typo corrected; evidence in the same question):** Misspelled product name.
- **Q244 (source typo corrected; documented product name):** Misspelled IAM role name (roles/bigquery.jobUser).
- **Q387 (source typo corrected; evidence in the same question):** Misspelled product name.
- **Q436 (pdf text corrected; documented product name):** The embedded PDF text splits the BigQuery ML function name and garbled it in option D.

The 8 sibling-copy corrections (Q453, Q455, Q454, Q464, Q340, Q428, Q430, Q439) take their wording from another copy of the same question in the same PDF. They are approved as normalisation but are not independent source confirmation of the original wording.

### Presentation corrections

- **Q444 (explanation marker corrected):** Presentation correction only. The source marks option A with the incorrect-option marker while the same paragraph says 'This option is correct' and the explanation opens with option A as the correct answer. Only the marker is changed; the original explanation is kept in the occurrence's raw record (raw.explanation_original). Change: '❌Option A: Create a materialized view' -> '✅Option A: Create a materialized view'.

## Exhibit review

- **Q9:** Stem exhibit is the failing SQL statement with its syntax error; the explanation exhibit is the documentation excerpt on _TABLE_SUFFIX. Both are rendered where they appear.
- **Q15:** Flagged in planning as a possible visual reference. The stem's 'exhibit' is a verb ('do not exhibit strong consistency'); no exhibit is referenced or missing.
- **Q44:** Options A and B are index configurations printed as images; they are rendered inside the options.
- **Q243:** All four options are SQL queries printed as images, and the 'Explanation:' section is an image only. That image repeats option A's query (SELECT * EXCEPT(feature1), IFNULL(feature1, 0) AS feature1_cleaned), consistent with the key A. Rendered as the source explanation.

## Legacy and outdated services

Rules: `data/pde/normalized/pde_legacy_rules.json`. These tags are informational: the question keeps its key, and the badge tells learners that a product name or recommendation may have changed.

- Status counts: current 371, deprecated_feature 9, possibly_outdated 15, renamed_service 36, renamed_terminology 38

| Question | Status | Terms |
|---|---|---|
| Q4 | renamed service | Data Studio |
| Q5 | renamed service | Stackdriver |
| Q10 | renamed service | Stackdriver |
| Q13 | renamed service | Cloud Datastore |
| Q16 | renamed service | Stackdriver |
| Q22 | deprecated feature | Cloud Datalab |
| Q23 | renamed service | Cloud Datastore |
| Q25 | renamed service | Stackdriver |
| Q33 | renamed service | Stackdriver |
| Q39 | renamed service | Cloud Datastore, Data Studio |
| Q40 | renamed service | Data Studio |
| Q44 | renamed service | Cloud Datastore |
| Q45 | possibly outdated | App Engine Cron Service |
| Q46 | renamed service | Cloud Datastore |
| Q47 | renamed service | Cloud Datastore |
| Q53 | possibly outdated | BigQuery legacy SQL |
| Q55 | possibly outdated | BigQuery legacy SQL |
| Q56 | possibly outdated | BigQuery legacy SQL |
| Q59 | renamed service | Cloud Datastore |
| Q65 | possibly outdated | Cloud Dataprep |
| Q68 | renamed service | Stackdriver |
| Q71 | renamed service | Cloud ML Engine |
| Q74 | renamed service | Cloud Datastore |
| Q80 | renamed service | Cloud Datastore |
| Q85 | deprecated feature | BigQuery flat-rate pricing |
| Q90 | renamed service | Stackdriver |
| Q97 | possibly outdated | Cloud Dataprep |
| Q104 | possibly outdated | App Engine Cron Service, Cloud Dataprep |
| Q106 | renamed service | Stackdriver |
| Q108 | renamed service | Stackdriver |
| Q111 | deprecated feature | Cloud Datalab |
| Q113 | renamed service | AutoML Vision / Natural Language / Tables |
| Q114 | possibly outdated | Cloud Dataprep |
| Q120 | renamed service | Stackdriver |
| Q122 | deprecated feature | Cloud Datastore, Cloud Source Repositories |
| Q126 | renamed service | AutoML Vision / Natural Language / Tables |
| Q141 | renamed service | Stackdriver |
| Q145 | possibly outdated | Cloud Dataprep |
| Q148 | deprecated feature | Cloud Datalab |
| Q152 | renamed service | Cloud Datastore |
| Q159 | renamed service | Cloud Datastore |
| Q160 | renamed service | Cloud Datastore |
| Q186 | possibly outdated | Cloud Dataprep |
| Q199 | renamed service | Data Studio |
| Q217 | deprecated feature | Data Catalog |
| Q222 | possibly outdated | Cloud Dataprep |
| Q259 | possibly outdated | Cloud Dataprep |
| Q269 | deprecated feature | Data Catalog |
| Q272 | deprecated feature | Data Catalog |
| Q288 | possibly outdated | Cloud Dataprep |
| Q297 | deprecated feature | Data Catalog |
| Q357 | possibly outdated | BigQuery legacy SQL |
| Q367 | renamed service | Cloud ML Engine |
| Q368 | renamed service | Cloud ML Engine |
| Q371 | renamed service | Cloud ML Engine |
| Q387 | renamed service | Dataflow SDK |
| Q389 | renamed service | Dataflow SDK |
| Q392 | renamed service | Dataflow SDK |
| Q400 | renamed service | Cloud Datastore |
| Q463 | possibly outdated | Cloud Dataprep |

## Gate

PASS: no open audit problems.
