# PDE human review packet

> **Historical snapshot (2026-11-28).** This packet describes the bank *before* the approved decisions were implemented, and is kept unchanged as the record they were made from. Since then, the labels it uses have been renamed: `semantically_reviewed` → `ai_semantic_review`, `manually_verified` → `ai_targeted_review`, and the issue `ocr_text_corrected` → `pdf_text_corrected`. Current state: `docs/implementation-plans/professional-data-engineer-human-review-implementation.md`.

A read-only export for human review of the Professional Data Engineer (PDE) question bank. Producing it changed no application code, question data, mappings, answer keys, overrides, reports or databases, and it used no network or production (Neon) access. It records what the sources say and what still needs a human decision. It does not settle any answer or mapping.

## Sources and method

- Question source: `data/raw/pdf/professional-data-engineer.pdf` (469 questions). Every page has an embedded text layer, and every question has `extraction_method` `pdf_text`. Where earlier reports say "OCR", they mean errors in that embedded text layer, not output from a local OCR step.
- Exam guide: `data/raw/guide/pde_exam_guide.pdf`, as extracted to `data/pde/normalized/pde_exam_guide.json` and carried in `pde_bank.json` → `taxonomy`. Guide wording below is quoted from that taxonomy.
- Bank records: `data/pde/processed/pde_bank.json` (`sources`, `duplicate_pairs`, `concepts`).
- Review files: `data/pde/normalized/pde_manual_overrides.json`, `pde_duplicate_candidates.json`, `pde_legacy_rules.json`, `pde_answer_audit.json`; `data/pde/mapped/pde_mapping_candidates.jsonl`, `pde_semantic_review.tsv`, `pde_mapping_pass3.tsv`, `pde_mapping_audit.tsv`, `pde_domain_mappings.jsonl`; `data/pde/reports/pde_answer_verification_report.md`, `pde_mapping_report.md`.
- An independent check for this packet: the question PDF was re-parsed with PyMuPDF, using text blocks sorted by position on the page. For every question, the `Question: N` header page and the letters on the printed `Answer:` line were compared with the bank. All 469 header pages match. All printed keys match the bank's `answer_primary`, with two documented exceptions. Q224: the PDF prints `G` for a four-option question, and the bank stores `C` under override `pde-q224-label`. Q231: the PDF prints `C`, and the bank grades it provisionally against C, D under the `answer_reviews` entry. Page numbers below are 1-based PDF page indexes, given as the header page through the page where the question's text ends.
- Option-order mappings between duplicate copies were computed by matching option texts with difflib. They match every stored `answers_agree` value for the 38 pairs.

Labels used in this packet:

- **Source fact:** text or values taken directly from the PDF or a bank record.
- **Cursor's earlier conclusion:** a judgement recorded during the earlier AI-assisted review in Cursor (overrides `reviewer`: "Local review in Cursor (AI-assisted, no external services); pending human sign-off"). No human has verified any of these.
- **Unresolved:** what a human still needs to decide, and the evidence that would help. These are notes written for this packet and do not resolve anything.

## Part A — The 17 contested questions

The bank marks 17 questions as contested. Eight duplicate pairs have conflicting keys, covering 14 questions; the other three are Q231, Q413 and Q418, which have `answer_reviews` entries. Contested questions are kept for practice but are not graded authoritatively.

### A.1 Reconciliation of the duplicate-key cross-references

In the bank, a `duplicate_key` claim on question X holds the partner's printed key **re-lettered into X's own option order**. The answer report's phrase "same question QY keyed Z" prints that re-lettered value Z, not QY's printed key. The table checks each conflicting pair against the PDF.

| Pair | Option mapping (first → second) | First's printed key | Second's printed key | Second's key in first's letters | First's key in second's letters | Same answer? |
|---|---|---|---|---|---|---|
| Q245 / Q460 | A→B, B→A, C→D, D→C | C (p. 235) | C (p. 422) | D | D | no |
| Q320 / Q444 | A→B, B→A, C→D, D→C | B, D (p. 302) | A (p. 405) | B | A, C | no |
| Q328 / Q438 | A→D, B→B, C→A, D→C | A (p. 310) | B (p. 398) | B | D | no |
| Q338 / Q449 | A→B, B→D, C→A, D→C | C (p. 319) | C (p. 410) | D | A | no |
| Q340 / Q442 | A→D, B→A, C→C, D→B | B (p. 321) | C (p. 403) | C | A | no |
| Q340 / Q454 | A→D, B→A, C→B, D→C | B (p. 321) | B (p. 416) | C | A | no |
| Q342 / Q453 | A→B, B→C, C→A, D→D | D (p. 323) | A (p. 415) | C | D | no |
| Q342 / Q455 | A→B, B→C, C→A, D→D | D (p. 323) | A (p. 417) | C | D | no |

For context, the related pairs that agree: Q442 / Q454 and Q453 / Q455 both agree once options are re-lettered. So Q340 conflicts with two copies that agree with each other, and Q342 does the same.

Each bank `duplicate_key` claim checked against the partner's printed key, re-lettered:

| Question | Claim stored in bank | From | Partner's printed key | Partner's key in this question's letters | Claim correct? |
|---|---|---|---|---|---|
| Q245 | D | Q460 | C | D | yes |
| Q320 | B | Q444 | A | B | yes |
| Q328 | B | Q438 | B | B | yes |
| Q338 | D | Q449 | C | D | yes |
| Q340 | C | Q442 | C | C | yes |
| Q342 | C | Q453 | A | C | yes |
| Q438 | D | Q328 | A | D | yes |
| Q442 | A | Q340 | B | A | yes |
| Q444 | A, C | Q320 | B, D | A, C | yes |
| Q449 | A | Q338 | C | A | yes |
| Q453 | D | Q342 | D | D | yes |
| Q454 | A | Q340 | B | A | yes |
| Q455 | D | Q342 | D | D | yes |
| Q460 | D | Q245 | C | D | yes |

Conflicting relationships with **no** `duplicate_key` claim in the bank: Q340 has no claim from Q454, Q342 has no claim from Q455. In each case the question already carries one claim from another conflicting copy, so its contested status does not change. The second relationship is still missing from the record.

### A.2 Mismatches between the answer verification report and the source records

The rows below come from the contested table in `pde_answer_verification_report.md`, compared with the partner's printed key in the PDF.

| Report row | Report text | Partner's printed key (PDF) | Partner's key in the row question's letters | Mismatch with printed key? |
|---|---|---|---|---|
| Q245 | same question Q460 keyed D | C | D | yes |
| Q320 | same question Q444 keyed B | A | B | yes |
| Q328 | same question Q438 keyed B | B | B | no |
| Q338 | same question Q449 keyed D | C | D | yes |
| Q340 | same question Q442 keyed C | C | C | no |
| Q342 | same question Q453 keyed C | A | C | yes |
| Q438 | same question Q328 keyed D | A | D | yes |
| Q442 | same question Q340 keyed A | B | A | yes |
| Q444 | same question Q320 keyed A, C | B, D | A, C | yes |
| Q449 | same question Q338 keyed A | C | A | yes |
| Q453 | same question Q342 keyed D | D | D | no |
| Q454 | same question Q340 keyed A | B | A | yes |
| Q455 | same question Q342 keyed D | D | D | no |
| Q460 | same question Q245 keyed D | C | D | yes |

Mismatches found (10 rows: Q245, Q320, Q338, Q342, Q438, Q442, Q444, Q449, Q454, Q460):

1. In the rows listed above, the letter after "keyed" is the partner's key re-lettered into the row question's option order, not the key printed on the partner's page. The re-lettered value is correct in every row (last column), but the wording reads as the partner's own key. A reviewer checking the PDF would see a different letter.
2. The Q340 row cites only Q442, although Q454 also conflicts with Q340. The Q342 row cites only Q453, although Q455 also conflicts with Q342. The Q454 and Q455 rows do cite Q340 and Q342.
3. The Q320 and Q444 rows describe a "different key". In fact Q444's single key (A) is the same option as one of Q320's two keys (B): materialized view. The copies disagree on how many answers there are (two against one), not on a different single answer.
4. Q413 row: the report says the explanation "states the opposite" of the key. Read literally, the explanation calls option B's statement incorrect, which supports B as the NOT-true answer, but also implies that A and C are untrue statements. See the Q413 entry below. The report also says "Bigtable now supports table-level IAM". That is Cursor's outside knowledge, not a source fact.
5. Q418 row: the report says "Bigtable's schema-design guidance recommends field promotion over salting for time series". That is Cursor's outside knowledge, not a source fact, and this packet does not check it.
6. The report counts 131 explanations as having no explicit claim (`no_explicit_claim`). Several of those state the key plainly: Q338 ("Correct option: C"), Q449 ("Correct Answer – Option C"), Q453 and Q455 ("Option A: Correct"), and Q342, which argues for D. In every case found, the stated letter matches the printed key. So the 336 / 131 / 2 split undercounts agreement but hides no further contradictions. A pattern scan of all 131 found no explanation that names a letter different from its key.

### A.3 Question-by-question

#### Q231 — `pdf:231`, PDF pp. 222–223

**Source fact: stem and options** (multi-select in the bank; instruction in stem: yes — (Choose two.))

~~~~text
You recently deployed several data processing jobs into your Cloud Composer 2 environment. You notice that some tasks are failing in Apache Airflow. On the monitoring dashboard, you see an increase in the total workers memory usage, and there were worker pod evictions. You need to resolve these errors. What should you do? (Choose two.)

A. Increase the directed acyclic graph (DAG) file parsing interval.
B. Increase the Cloud Composer 2 environment size from medium to large.
C. Increase the maximum number of workers and reduce worker concurrency.
D. Increase the memory available to the Airflow workers.
E. Increase the memory available to the Airflow triggerer.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 222. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Here's a detailed justification for why options C and D are the correct choices, and why the others are incorrect:
The Problem: The core issue is that Airflow workers are running out of memory, leading to task failures and pod evictions. This indicates that the current worker resources are insufficient to handle the processing load.
Correct Options:
C. Increase the maximum number of workers and reduce worker concurrency. Increasing the maximum number of workers allows Airflow to parallelize tasks more effectively, spreading the load. Reducing worker concurrency (the number of tasks each worker can handle simultaneously) also alleviates memory pressure on individual workers. This combination allows for handling the processing load more efficiently by using more, less-burdened workers, rather than fewer overloaded ones. This approach addresses the core issue of memory exhaustion and pod eviction.
D. Increase the memory available to the Airflow workers. Directly increasing the memory available to the workers provides more space for processing data, reducing the chance of memory-related failures. This directly tackles the symptom of memory shortage, giving each worker more breathing room. This is a straightforward solution when workers are simply running out of available memory.
Incorrect Options:
A. Increase the directed acyclic graph (DAG) file parsing interval. DAG parsing frequency affects how often Airflow reads and processes DAG files. It does not directly impact memory usage of the tasks being executed by the workers, and therefore, it won't address the issue of memory shortage.
B. Increase the Cloud Composer 2 environment size from medium to large. While a larger environment might provide more resources, it's a more expensive and less focused solution than the specific needs indicate. Upgrading the entire environment is not targeted to address the specific issue of worker memory shortage, and would be a large, broad solution that would have additional implications like cost. Increasing worker resources or reducing concurrency is a more precise action.
E. Increase the memory available to the Airflow triggerer. The triggerer is responsible for scheduling and triggering tasks, but it is not involved in actual data processing. Increasing triggerer memory would not directly solve the worker memory issue.
In summary: The core problem is related to worker resource constraints, specifically memory. The recommended actions (C and D) directly address this by increasing the number of workers, lowering concurrency and increasing memory, enabling a better processing environment for Airflow workers. Increasing DAG parsing intervals or triggerer memory are not related to the issue, and increasing the whole environment size is too broad of a solution.
Authoritative Links:
Cloud Composer Scaling: https://cloud.google.com/composer/docs/concepts/scaling
Airflow Worker Configuration: https://airflow.apache.org/docs/apache-airflow/stable/configurations-ref.html#worker
Kubernetes Pod Eviction: https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/
~~~~

**Text corrections applied:** none.

**Duplicate relationships:** none.

**Cursor's earlier conclusion:** explanation claim detected as C, D / `differs`. Issues: choose_count_mismatch, explanation_contradicts_key. `answer_reviews` rationale: "The stem says '(Choose two.)' but the printed key lists only C. The source's explanation states that options C and D are the correct choices. The key is incomplete, so the question is graded provisionally (C, D) rather than against the one-letter key."

**Unresolved: why it is contested:** The stem asks for two answers ("(Choose two.)"), but the printed key has one letter (C). The source explanation names C and D as the correct choices. The printed key and the source's own explanation do not agree on the size of the answer.

**Unresolved: evidence still needed:** Confirmation of the intended second answer. The source gives no second key letter, so D rests only on the explanation. Needed: an authoritative reference on resolving Cloud Composer 2 worker memory pressure and pod evictions, or a corrected key from the publisher, plus a human decision on whether {C, D} is the intended pair.

#### Q245 — `pdf:245`, PDF pp. 235–236

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You are developing a model to identify the factors that lead to sales conversions for your customers. You have completed processing your data. You want to continue through the model development lifecycle. What should you do next?

A. Use your model to run predictions on fresh customer input data.
B. Monitor your model performance, and make any adjustments needed.
C. Delineate what data will be used for testing and what will be used for training the model.
D. Test and evaluate your model on your curated data to determine how well the model performs.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 235. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
The correct answer is C. Delineate what data will be used for testing and what will be used for training the model.
Here's the justification:
Before a model can be trained and evaluated, it is crucial to establish a clear separation of data into training and testing sets. This is a fundamental step in any machine learning project.
Training Data: This dataset is used to teach the model the underlying patterns and relationships in the data, enabling it to learn how to make accurate predictions.
Testing Data: This separate dataset is used to assess the model's generalization performance on unseen data, preventing overfitting (where the model performs well on the training data but poorly on new data).
Option A (Running predictions) is premature without evaluating model performance. Option B (Monitoring performance) is necessary after the model is deployed. Option D (Testing and evaluation) is the step following data delineation. The split into training and testing datasets precedes both testing and evaluation, and therefore comes before either of them. It ensures that the model is validated on data it hasn't seen during training.
This process of delineating data promotes robust model development by:
1. Preventing Overfitting: by testing with data not used for training.
2. Ensuring Generalization: ensuring the model can perform on new data it hasn't encountered.
3. Providing an Unbiased Performance Evaluation: the testing dataset provides a true gauge of model performance.
This step is fundamental to the iterative process of model development and aligns with established machine learning best practices.
Authoritative Links:
Google Cloud AI Platform Documentation: https://cloud.google.com/ai-platform/docs - Review sections on data preparation and model training.
Machine Learning Crash Course by Google: https://developers.google.com/machine-learning/crash-course/ - Look into sections on data splitting and model validation.
Stanford Machine Learning Course: https://www.coursera.org/learn/machine-learning - Review lessons on model selection and evaluation.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q245's letters | Option mapping (Q245 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q460 | fuzzy | p. 422 | C | D | A→B, B→A, C→D, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as C / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested:** Q245 and Q460 have the same scenario with options in a different order. Q245's printed key C is "Delineate what data will be used for testing and ... training". Q460's printed key C is "Test and evaluate your model ...", which is Q245's D. Each copy's explanation argues for its own key, and Q460's explanation says delineation "should already be done during the data preparation stage".

**Unresolved: evidence still needed:** A source that settles which lifecycle step comes after "You have completed processing your data": data splitting or evaluation. The source has a self-consistent explanation for each answer, so neither copy can confirm the other. Needed: the official lifecycle description the question was written from, and a human decision, which may be that the question is ambiguous.

#### Q460 — `pdf:460`, PDF p. 422

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You developing a model to identify the factors that lead to sales conversions for your customers. You have completed processing your data. You want to continue through the model development lifecycle. What should you do next?

A. Monitor your model performance, and make any adjustments needed.
B. Use your model to run predictions on fresh customer input data.
C. Test and evaluate your model on your curated data to determine how well the model performs.
D. Delineate what data will be used for testing and what will be used for training the model.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 422. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
C. Test and evaluate your model on your curated data to determine how well the model performs. ✅Once data processing is complete, the next step in the model development lifecycle is to evaluate the model using validation/test data. This helps you quantify accuracy, precision, recall, AUC, or other metrics to determine whether the model is ready for deployment or needs improvement. You should not proceed to prediction, monitoring, or training adjustments until you have confidence in the model's performance.A. Monitor your model performance, and make any adjustments needed. ❌This step happens after deployment, not immediately after data processing. Monitoring is part of the post-deployment lifecycle when a live model is running in production and requires retraining or drift detection.B. Use your model to run predictions on fresh customer input data. ❌You should never run a model on fresh production data until after it has been evaluated and validated. Running predictions before evaluation is risky and may produce incorrect or misleading results.D. Delineate what data will be used for testing and what will be used for training the model. ❌This should already be done during the data preparation stage. If you are "continuing after data processing," the data splits should already exist. You normally split data into train, validation, and test before training.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q460's letters | Option mapping (Q460 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q245 | fuzzy | pp. 235–236 | C | D | A→B, B→A, C→D, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as C / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested, and evidence still needed:** see Q245; the same conflict applies.

#### Q320 — `pdf:320`, PDF p. 302

**Source fact: stem and options** (multi-select in the bank; instruction in stem: none)

~~~~text
Your company uses Looker Studio connected to BigQuery for reporting. Users are experiencing slow dashboard load times due to complex queries on a large table. The queries involve aggregations and filtering on several columns. You need to optimize query performance to decrease the dashboard load times. What should you do?

A. Configure Looker Studio to use a shorter data refresh interval to ensure fresh data is always displayed.
B. Create a materialized view in BigQuery that pre-calculates the aggregations and filters used in the Looker Studio dashboards.
C. Implement row-level security in BigQuery to restrict data access and reduce the amount of data processed by the queries.
D. Use BigQuery BI Engine to accelerate query performance by caching frequently accessed data.
~~~~

**Source fact: printed key:** `Answer: BD` on PDF p. 302. Bank `answer_primary`: B, D.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Why option B is best
A materialized view in BigQuery stores the result of a complex aggregation/query once, then serves subsequent reads from that pre-computed table.
This eliminates the need to recompute the same heavy GROUP BY / FILTER logic on every dashboard refresh, reducing CPU and I/O dramatically.
The view can be refreshed on a schedule that matches the reporting cadence, giving near-real-time performance without impacting the operational transactional tables.
Why option D is best
BigQuery BI Engine is an in-memory columnar store that caches the most-accessed query results and accelerates interactive analytics.
When Looker Studio repeatedly queries the same aggregated data, the engine can serve results from its cache or from the optimized columnar layout, cutting latency to sub-second levels.
It works transparently with existing BigQuery tables, requiring no schema changes or additional pipelines.
Why option A is less suitable
Shortening the data-refresh interval only changes how often Looker Studio pulls fresh data; it does not address the underlying expensive query that must still be executed each refresh.
It may even increase load by forcing more frequent runs of the same heavy query.
Why option C is less suitable
Row-level security restricts which rows a user can see but does not reduce the amount of data the query engine must scan or aggregate.
The performance bottleneck remains the complex aggregation, so security alone cannot improve dashboard load times.
Conclusion
Implementing a materialized view (B) to pre-compute the needed aggregations and using BigQuery BI Engine (D) to cache and accelerate repeated queries together directly target the root cause of slow dashboard loads, delivering the most efficient and scalable solution.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q320's letters | Option mapping (Q320 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q444 | exact | pp. 405–406 | A | B | A→B, B→A, C→D, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as B, D / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested:** Q320 and Q444 have the same stem and the same four options in a different order. Q320 is keyed B and D (materialized view and BI Engine), and its explanation argues for both. Q444 is keyed A only, which is Q320's B, the materialized view. Its explanation argues for A but marks A with ❌ while calling it correct. Neither stem has a "(Choose N)" instruction. Q320 is multi-select only because its printed key has two letters. The copies disagree on how many answers there are, not on a different single answer.

**Unresolved: evidence still needed:** Whether the original question is single-answer or multi-answer. If single-answer: materialized view or BI Engine. Needed: the original question wording (a "(Choose two.)" instruction, if one exists) or a publisher correction, and a human decision on how many answers Q320 should take.

#### Q444 — `pdf:444`, PDF pp. 405–406

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your company uses Looker Studio connected to BigQuery for reporting. Users are experiencing slow dashboard load times due to complex queries on a large table. The queries involve aggregations and filtering on several columns. You need to optimize query performance to decrease the dashboard load times.
What should you do?

A. Create a materialized view in BigQuery that pre-calculates the aggregations and filters used in the Looker Studio dashboards.
B. Configure Looker Studio to use a shorter data refresh interval to ensure fresh data is always displayed.
C. Use BigQuery BI Engine to accelerate query performance by caching frequently accessed data.
D. Implement row-level security in BigQuery to restrict data access and reduce the amount of data processed by the queries
~~~~

**Source fact: printed key:** `Answer: A` on PDF p. 405. Bank `answer_primary`: A.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
A. Create a materialized view in BigQuery that pre-calculates the aggregations and filters used in the Looker Studio dashboards.
Explanation of the Correct Answer
The problem describes slow dashboard load times in Looker Studio due to complex queries involving aggregations and filtering on a large BigQuery table. The most effective solution to optimize query performance in this scenario is to pre-calculate these aggregations and filters. A materialized view in
BigQuery serves this exact purpose. By creating a materialized view, the heavy computational work of aggregating and filtering the data is performed once during the view's refresh cycle, rather than every time a dashboard query runs. Looker Studio can then query this pre-computed, smaller, and optimized materialized view, drastically reducing query execution time and improving dashboard load times. This approach directly addresses the core issue of complex, recurring computations.
Analysis of Each Option
❌Option A: Create a materialized view in BigQuery that pre-calculates the aggregations and filters used in the Looker Studio dashboards.
This option is correct. Materialized views are designed to store the pre-computed results of queries, including aggregations and filters. When Looker Studio queries the materialized view, it retrieves the pre-calculated data, which is much faster than running the complex query against the large base table every time. This directly solves the problem of slow queries involving aggregations and filtering.
❌Option B: Configure Looker Studio to use a shorter data refresh interval to ensure fresh data is always displayed.
A shorter data refresh interval means Looker Studio will query BigQuery more frequently. If the underlying queries are already slow, increasing the frequency of these slow queries will worsen performance, not improve it. This option would exacerbate the problem.
❌Option C: Use BigQuery BI Engine to accelerate query performance by caching frequently accessed data.
BigQuery BI Engine is an excellent tool for accelerating query performance by caching data in memory. It can certainly help improve dashboard load times. However, for complex queries involving specific aggregations and filters that are consistently used, a materialized view (Option A) offers a more direct and often more significant performance improvement by pre-computing the results entirely. While BI Engine would be beneficial, a materialized view directly addresses the pre-computation of the complex operations mentioned.
❌Option D: Implement row-level security in BigQuery to restrict data access and reduce the amount of data processed by the queries
Row-level security (RLS) is a security feature that restricts which rows a user can see. While it reduces the data visible to a user, it doesn't fundamentally optimize the underlying query's computational cost for aggregations across the entire dataset. The query might still need to process a large amount of data before applying the RLS filter. Its primary purpose is data access control, not performance optimization for complex aggregations.
Key Takeaways
For recurring, complex queries involving aggregations and filtering on large datasets, especially when used by dashboards, materialized views are a highly effective optimization strategy. They pre-compute the results, reducing the computational burden at query time. While caching solutions like BI Engine can help, pre-computation directly addresses the complexity of the queries themselves.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q444's letters | Option mapping (Q444 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q320 | exact | p. 302 | B, D | A, C | A→B, B→A, C→D, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as A / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested, and evidence still needed:** see Q320; the same conflict applies.

#### Q328 — `pdf:328`, PDF pp. 309–310

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You need to load a dataset with multiple terabytes of clickstream data into BigQuery. The data arrives each day as compressed JSON files in a Cloud Storage bucket. You need a low-cost, programmatic, and scalable solution to load the data into BigQuery. What should you do?

A. Create an external table in BigQuery pointing to the Cloud Storage bucket and run the INSERT INTO ... SELECT * FROM external_table command.
B. Use the BigQuery Data Transfer Service from Cloud Storage.
C. Create a Cloud Run function to run a Python script to read and parse each JSON file, and use the BigQuery streaming insert API.
D. Use Cloud Data Fusion to create a pipeline to load the JSON files into BigQuery.
~~~~

**Source fact: printed key:** `Answer: A` on PDF p. 310. Bank `answer_primary`: A.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Why option A is the best choice
Native BigQuery integration – An external table can read directly from Cloud Storage, automatically handling compression (e.g., gzip/JSON-L) and schema inference, so no custom code or additional services are required. Scalable & low-cost – The external table reads data on-demand; you pay only for the bytes scanned when you issue the INSERT INTO ... SELECT * FROM external_table query, which is cheaper than provisioning separate compute resources.
Programmatic & fully managed – No need to manage clusters, containers, or custom pipelines; the load operation can be scheduled (e.g., Cloud Scheduler) or triggered by a Cloud Function, keeping the solution fully serverless.
Performance-optimized – BigQuery can parallelize reads across the distributed storage layer, delivering fast ingestion even for multi-terabyte datasets.
Why the other options are less suitable
B – BigQuery Data Transfer Service – This service is designed for copying data from supported sources (e.g., Cloud SQL, other BigQuery datasets) into BigQuery, but it does not ingest raw files from Cloud Storage; it expects a predefined schema and does not handle arbitrary JSON streams efficiently.
C – Cloud Run + streaming insert API – Streaming inserts are intended for low-volume, real-time event ingestion. Loading terabytes of daily JSON files would require millions of API calls, incurring high cost, throttling risks, and complex error-handling logic.
D – Cloud Data Fusion – While capable of orchestrating JSON parsing, Data Fusion adds operational overhead (cluster provisioning, pipeline maintenance) and licensing costs, making it unnecessarily expensive for a simple, low-cost ingestion pattern that can be achieved with native external tables.
Thus, creating an external table and inserting from it provides the most cost-effective, scalable, and fully managed solution for loading large, daily-arriving JSON clickstream files into BigQuery.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q328's letters | Option mapping (Q328 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q438 | exact | pp. 398–399 | B | B | A→D, B→B, C→A, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as A / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested:** Q328 and Q438 have the same stem with options in a different order. Q328's key A is the external table plus INSERT INTO ... SELECT, which is Q438's D. Q438's key B is BigQuery Data Transfer Service from Cloud Storage, which is also Q328's B. Each explanation argues for its own key. Q328's explanation also states that the Data Transfer Service "does not ingest raw files from Cloud Storage", and Q438's explanation states the opposite.

**Unresolved: evidence still needed:** Current BigQuery documentation on (a) Data Transfer Service for Cloud Storage and (b) the cost of an external-table INSERT ... SELECT compared with batch load jobs for multi-terabyte daily JSON. Then a human decision. The two explanations make conflicting factual claims, and this packet does not check them.

#### Q438 — `pdf:438`, PDF pp. 398–399

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You need to load a dataset with multiple terabytes of clickstream data into BigQuery. The data arrives each day as compressed JSON files in a Cloud Storage bucket. You need a low-cost, programmatic, and scalable solution to load the data into BigQuery.
What should you do?

A. Create a Cloud Run function to run a Python script to read and parse each JSON file, and use the BigQuery streaming insert API.
B. Use the BigQuery Data Transfer Service from Cloud Storage.
C. Use Cloud Data Fusion to create a pipeline to load the JSON files into BigQuery.
D. Create an external table in BigQuery pointing to the Cloud Storage bucket and run the INSERT INTO ... SELECT * FROM external_table command.
~~~~

**Source fact: printed key:** `Answer: B` on PDF p. 398. Bank `answer_primary`: B.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
B. Use the BigQuery Data Transfer Service from Cloud Storage.
Explanation of the Correct Answer
The problem requires a low-cost, programmatic, and scalable solution to load multiple terabytes of daily clickstream data, stored as compressed JSON files in Cloud Storage, into BigQuery. The BigQuery Data Transfer Service from Cloud Storage is specifically designed for this use case. It allows for scheduled, recurring transfers of data from Cloud Storage to BigQuery, leveraging BigQuery's highly optimized and free batch loading capabilities. This makes it very scalable and cost-effective for large, frequent data loads.
Analysis of Each Option
❌Option A: Create a Cloud Run function to run a Python script to read and parse each JSON file, and use the BigQuery streaming insert API.
While programmatic and scalable for certain use cases, processing terabytes of data daily with custom Python scripts on Cloud Run and using streaming inserts can be inefficient and costly. Streaming inserts are better suited for real-time, smaller data volumes. The overhead of parsing and individual inserts for such a large volume would likely incur significant compute and network costs, making it less cost-effective than native batch loading.
✅Option B: Use the BigQuery Data Transfer Service from Cloud Storage.
This option is the most suitable. The BigQuery Data Transfer Service is built for large-scale, recurring data transfers from Cloud Storage to BigQuery. It is programmatic (can be configured via API, gcloud, or console), highly scalable as it uses BigQuery's optimized ingestion mechanisms, and cost-effective because BigQuery's batch loading is free, and the service itself has a low operational cost. It efficiently handles compressed JSON files.
❌Option C: Use Cloud Data Fusion to create a pipeline to load the JSON files into BigQuery.
Cloud Data Fusion is a powerful ETL tool for complex data transformations and orchestrations. While scalable, it is often overkill and more expensive for a straightforward data loading task like this, as it provisions and manages Dataproc clusters. For simply loading compressed JSON files, it would not be the most cost-effective solution.
❌Option D: Create an external table in BigQuery pointing to the Cloud Storage bucket and run the INSERT
INTO ... SELECT * FROM external_table command.
This approach is programmatic and scalable. However, querying an external table incurs query costs for every read, including during the INSERT INTO operation. For terabytes of daily data, these query costs would accumulate rapidly, making it significantly more expensive than BigQuery's free native batch loading. Additionally, external tables might have performance limitations compared to direct ingestion for very large and frequent loads.
Key Takeaways
For large-scale, recurring batch data loads from Cloud Storage to BigQuery, especially when cost-effectiveness and scalability are critical, the BigQuery Data Transfer Service is the recommended solution. It leverages BigQuery's native, optimized, and free batch ingestion capabilities, making it superior to custom scripting, expensive ETL tools, or external tables that incur query costs.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q438's letters | Option mapping (Q438 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q328 | exact | pp. 309–310 | A | D | A→C, B→B, C→D, D→A | no |

**Cursor's earlier conclusion:** explanation claim detected as B / `agrees`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested, and evidence still needed:** see Q328; the same conflict applies.

#### Q338 — `pdf:338`, PDF p. 319

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your organization stores highly personal data in BigQuery and needs to comply with strict data privacy regulations. You need to ensure that sensitive data values are rendered unreadable whenever an employee leaves the organization. What should you do?

A. Use column-level access controls with policy tags and revoke viewer permissions when employees leave the organization.
B. Use dynamic data masking and revoke viewer permissions when employees leave the organization.
C. Use customer-managed encryption keys (CMEK) and delete keys when employees leave the organization.
D. Use AEAD functions and delete keys when employees leave the organization.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 319. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Correct option: C – Use customer-managed encryption keys (CMEK) and delete keys when employees leave the organization.
Why it works:
CMEK stores the data-encryption keys (DEKs) that protect BigQuery columns in a Cloud KMS key that you control.
When an employee's access is revoked, you can disable or destroy the associated Cloud KMS key; all data encrypted with that key becomes unrecoverable, rendering the stored values unreadable instantly.
This approach directly ties data confidentiality to key lifecycle management, satisfying strict privacy regulations that require "unreadable on departure."
Why the other options are less suitable:
A – Column-level access controls with policy tags: Revoking viewer permissions stops queries, but existing encrypted data remains accessible to any user who still holds the underlying DEKs; it does not make the data itself unreadable.
B – Dynamic data masking: Masking only obscures results for unauthorized viewers; it does not alter the underlying ciphertext, so a departing employee who still possesses the DEK could still decrypt the raw values. D – AEAD functions and delete keys: While AEAD provides authenticated encryption, Google Cloud's AEAD APIs rely on underlying keys that are managed by the service; deleting those keys does not guarantee that all encrypted columns are protected, and it is not the recommended mechanism for enforcing data-at-rest confidentiality in BigQuery.
Thus, leveraging customer-managed encryption keys and securely deleting them upon employee off-boarding is the only option that guarantees the data becomes permanently unreadable in accordance with regulatory requirements.
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q338's letters | Option mapping (Q338 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q449 | exact | pp. 410–411 | C | D | A→B, B→D, C→A, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested:** Q338 and Q449 have the same stem with options in a different order. Q338's key C is CMEK with keys deleted, which is Q449's A. Q449's key C is AEAD functions with keys deleted, which is Q338's D. Q338's explanation says it is CMEK. Q449's explanation argues that AEAD is more granular ("CMEK affects all users").

**Unresolved: evidence still needed:** Documentation on BigQuery AEAD encryption functions (crypto-deletion of individual keysets) compared with CMEK key destruction (scope of what becomes unreadable), read against the stem's requirement "whenever an employee leaves". Then a human decision.

#### Q449 — `pdf:449`, PDF pp. 410–411

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your organization stores highly personal data in BigQuery and needs to comply with strict data privacy regulations. You need to ensure that sensitive data values are rendered unreadable whenever an employee leaves the organization. What should you do?

A. Use customer-managed encryption keys (CMEK) and delete keys when employees leave the organization.
B. Use column-level access controls with policy tags and revoke viewer permissions when employees leave the organization.
C. Use AEAD functions and delete keys when employees leave the organization.
D. Use dynamic data masking and revoke viewer permissions when employees leave the organization.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 410. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
- The problem requires rendering sensitive data unreadable when an employee leaves the organization. AEAD functions in BigQuery allow encryption and decryption at the row or column level using a key. Deleting the key makes the data unreadable without affecting other data. This directly addresses the problem statement.
- AEAD (Authenticated Encryption with Associated Data) functions provide a granular way to encrypt specific sensitive data.
### Analysis of Each Option
- Option A: Customer-managed encryption keys (CMEK) provide control over encryption keys used to protect data at rest. Deleting the key would make the data unreadable, but it would affect all users, not just those who have left the organization.
- Option B: Policy tags are used to classify data and control access. Revoking viewer permissions would prevent access, but it wouldn't render the data unreadable. Users with the correct permissions could still see the raw data.
- Option C: AEAD functions in BigQuery allow you to encrypt and decrypt data at the row or column level using a key. If you delete the key, the data becomes unreadable without affecting other data.
- Option D: Data masking transforms data values based on predefined rules. Revoking viewer permissions doesn't directly relate to the masking rules. While masking can protect data, it doesn't inherently make it unreadable if the masking rule is removed or changed.
### Key Takeaways
- AEAD functions offer a granular way to encrypt specific sensitive data.
- Deleting the key used to encrypt the data when an employee leaves effectively renders that data unreadable to anyone without the key.
- CMEK affects all users, while AEAD functions can target specific data.
### Correct Answer
- Option C: Use AEAD functions and delete keys when employees leave the organization
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q449's letters | Option mapping (Q449 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q338 | exact | p. 319 | C | A | A→C, B→A, C→D, D→B | no |

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested, and evidence still needed:** see Q338; the same conflict applies.

#### Q340 — `pdf:340`, PDF pp. 320–321

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?

A. Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1.
B. Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1.
C. Configure BigQuery cross-region dataset replication from us-central1 to us-east1.
D. Take daily BigQuery table snapshots in us-central1.
~~~~

**Source fact: printed key:** `Answer: B` on PDF p. 321. Bank `answer_primary`: B.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Why option B is the best choice
It satisfies the 24-hour RPO by exporting the data once per day, which is the most frequent cadence among the listed options without introducing extra services.
The export can be automated (e.g., Cloud Scheduler + Cloud Functions) so that the RTO of 4 hours is achievable: the CSV file is staged in a multi-regional Cloud Storage bucket and then loaded into the replica dataset in us-east1 within minutes.
Cost-wise it only uses BigQuery export, Cloud Storage, and bq load, all of which are covered by the standard free tier and have predictable per-GB pricing, keeping overall expense minimal.
It avoids the overhead of maintaining a separate streaming pipeline (Pub/Sub + continuous queries) or paying for cross-region dataset replication, which is not a native feature for BigQuery.
Why the other options are less suitable
Option A – Continuous queries + Pub/Sub: Introduces additional managed services, custom code, and operational complexity. It also incurs higher egress and Pub/Sub costs, and the pipeline would need to guarantee exactly-once delivery to meet the 4-hour RTO, making it unnecessarily heavyweight for a daily RPO.
Option C – BigQuery cross-region dataset replication: Replication is not generally available for BigQuery datasets across regions; it is limited to specific use-cases (e.g., shared-mode tables) and would require a paid replication service. Moreover, it does not meet the "minimum cost and complexity" requirement.
Option D – Daily snapshots: Snapshots are stored in the same region and cannot be used to restore a dataset in another region. To achieve a DR copy in us-east1, you would still need to copy the snapshot, effectively replicating the steps of option B but with added steps and no built-in cross-region support, leading to higher complexity.
Implementation sketch for option B
1. Use a scheduled Cloud Function or Cloud Scheduler job to run bq extract from each production table in us-central1 to a multi-regional Cloud Storage bucket (e.g., gs://dr-bucket/central/).
2. The export creates a daily CSV (or Avro) file; enable versioning on the bucket to retain the latest file.
3. In us-east1, create a replica BigQuery dataset. When an outage is declared, trigger a Cloud Function that runs bq load from the latest CSV in the bucket into the target tables, which typically completes within minutes, well inside the 4-hour RTO.
References
Exporting BigQuery data to Cloud Storage: https://cloud.google.com/bigquery/docs/exporting-data
Loading data into BigQuery from Cloud Storage: https://cloud.google.com/bigquery/docs/loading-data-into-bigquery
~~~~

**Text corrections applied (override file; Cursor's earlier conclusion that these are source text errors):**

- `pde-q340-ocr` (ocr_text_corrected). Rationale: OCR misread of the region name; the stem and the other options say us-central1. Evidence cited: Q340 stem; Q442 option C.
  - In `option:C`: original `ns-central1` → corrected `us-central1` (original found in PDF text: yes)

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q340's letters | Option mapping (Q340 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q442 | exact | pp. 403–404 | C | C | A→D, B→A, C→C, D→B | no |
| Q454 | exact | pp. 416–417 | B | C | A→D, B→A, C→B, D→C | no |

**Cursor's earlier conclusion:** explanation claim detected as B / `agrees`. Issues: inconsistent_duplicate_key, ocr_text_corrected.

**Unresolved: why it is contested:** There are three copies. Q340's key B is the manual daily CSV export plus bq load. Q442's key C and Q454's key B are both cross-region dataset replication, which is Q340's C. Q442 and Q454 agree with each other. Q340's explanation states that cross-region replication "is not generally available for BigQuery datasets"; the other two explanations rely on it. The text corrections to Q340 and Q454 cite Q442's wording as evidence, so their corrected wording is not independent of Q442.

**Unresolved: evidence still needed:** Current BigQuery documentation on cross-region dataset replication (availability, RPO/RTO behaviour, cost) to test Q340's factual claim, then a human decision. Two copies against one is not, on its own, evidence of correctness.

#### Q442 — `pdf:442`, PDF pp. 403–404

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum.
What should you do?

A. Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1.
B. Take daily BigQuery table snapshots in us-central1.
C. Configure BigQuery cross-region dataset replication from us-central1 to us-east1.
D. Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1.
~~~~

**Source fact: printed key:** `Answer: C` on PDF p. 403. Bank `answer_primary`: C.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
C. Configure BigQuery cross-region dataset replication from us-central1 to us-eastl.
Explanation of the Correct Answer
BigQuery cross-region dataset replication is the most suitable solution for this scenario. It is a managed service designed specifically for disaster recovery and business continuity for BigQuery datasets across different regions. This feature automatically and asynchronously replicates data from a source dataset in one region (us-central1) to a destination dataset in another region (us-east1). This ensures that a copy of the data is available in the target region with a low Recovery Point Objective (RPO) and a very fast Recovery Time Objective (RTO), as the replicated data is immediately queryable in the event of an outage in the primary region. It balances cost-effectiveness with minimal complexity, as it's a built-in BigQuery feature.
Analysis of Each Option
❌Option A: Manually exporting data daily to a CSV file in a multi-regional Cloud Storage bucket and then using bq load to restore to us-east1 meets the 24-hour RPO but is unlikely to meet the 4-hour RTO. The manual steps involved in exporting, storing, and then loading, especially during a disaster, introduce significant human latency and potential for errors, making a 4-hour RTO very challenging. This approach also adds considerable operational complexity and potential for data consistency issues.
❌Option B: Taking daily BigQuery table snapshots in us-central1 does not provide cross-region disaster recovery. If us-central1 experiences an outage, the snapshots stored within that region would also be unavailable. This option fails to address the core requirement of restoring data to us-east1 in case of a us-
central1 outage.
✅Option C: Configuring BigQuery cross-region dataset replication from us-central1 to us-east1 is the ideal solution. This managed service provides continuous, asynchronous replication, ensuring a low RPO (well within 24 hours). In a disaster scenario, the replicated dataset in us-east1 is immediately available, allowing for a very fast RTO (easily within 4 hours) without any manual data movement or loading. It offers a good balance of cost and minimal complexity.
❌Option D: Setting up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-
central1 to us-east1 would achieve a very low RPO and RTO. However, this approach involves building and maintaining a custom streaming pipeline, which significantly increases complexity and cost. It requires multiple services (Pub/Sub, potentially Dataflow/Cloud Functions, BigQuery streaming inserts) and considerable development and operational overhead, which goes against the requirement to keep costs and complexity to a minimum.
Key Takeaways
1. For disaster recovery with specific RPO/RTO requirements, especially across regions, managed services are often the most cost-effective and least complex solutions.
2. BigQuery cross-region dataset replication is designed for this exact use case, offering automated data redundancy with low RPO and RTO.
3. Manual processes or custom-built streaming solutions, while sometimes viable, typically introduce higher operational complexity, greater risk, and potentially higher costs compared to managed replication features.
~~~~

**Text corrections applied (override file; Cursor's earlier conclusion that these are source text errors):**

- `pde-q442-ocr` (ocr_text_corrected). Rationale: Stray period inside the region name; the options say us-east1. Evidence cited: Q442 options A, C, D.
  - In `stem`: original `us-east.1` → corrected `us-east1` (original found in PDF text: yes)

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q442's letters | Option mapping (Q442 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q340 | exact | pp. 320–321 | B | A | A→B, B→D, C→C, D→A | no |
| Q454 | exact | pp. 416–417 | B | C | A→A, B→C, C→B, D→D | yes |

**Cursor's earlier conclusion:** explanation claim detected as C / `agrees`. Issues: inconsistent_duplicate_key, ocr_text_corrected.

**Unresolved: why it is contested, and evidence still needed:** see Q340; the same conflict applies.

#### Q454 — `pdf:454`, PDF pp. 416–417

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?

A. Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1.
B. Configure BigQuery cross-region dataset replication from us-central1 to us-east1.
C. Take daily BigQuery table snapshots in us-central1.
D. Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1.
~~~~

**Source fact: printed key:** `Answer: B` on PDF p. 416. Bank `answer_primary`: B.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
- Option B is the correct answer because it leverages BigQuery's built-in cross-region dataset replication feature. This ensures that data is automatically copied from `us-central1` to `us-east1`, providing a low
Recovery Point Objective (RPO) and a reasonable Recovery Time Objective (RTO). The automated nature of this solution minimizes complexity and operational overhead, making it ideal for disaster recovery.
- BigQuery cross-region replication is a managed service, meaning Google handles the underlying infrastructure and maintenance. This reduces the burden on the company's IT staff.
### Analysis of Each Option
- Option A: This option is incorrect because manually exporting data to a CSV file and loading it into BigQuery is a slow and labor-intensive process. It would likely exceed the 4-hour RTO and requires manual intervention, increasing the risk of failure.
- Option B: This option is correct because BigQuery cross-region dataset replication automates the process of copying data to a different region. This ensures a low RPO and a reasonable RTO, while also minimizing complexity.
- Option C: This option is incorrect because taking snapshots in the same region (`us-central1`) does not protect against a regional outage. If `us-central1` is unavailable, the snapshots will also be inaccessible.
- Option D: This option is incorrect because setting up continuous queries and Pub/Sub is complex and costly. It requires significant data engineering effort to ensure data consistency and manage the infrastructure.
### Key Takeaways
- BigQuery cross-region replication is a powerful feature for disaster recovery, providing automated data replication with low RPO and RTO.
- When evaluating disaster recovery solutions, consider the RPO, RTO, cost, and complexity of each option.
- Avoid manual processes and solutions that do not protect against regional outages.
### Correct Answer
- Option B: Configure BigQuery cross-region dataset replication from us-central1 to us-east1.
~~~~

**Text corrections applied (override file; Cursor's earlier conclusion that these are source text errors):**

- `pde-q454-ocr` (ocr_text_corrected). Rationale: Heavy OCR damage to region names and commands, plus an exam-simulator artifact ('Mark this item for later review.') fused into option D. The same question appears cleanly as Q442 (and Q340), whose wording is used for exactly these tokens; the option order of Q454 is unchanged. Evidence cited: Q442 options: 'use bq load to restore to us-east1', 'Configure BigQuery cross-region dataset replication from us-central1 to us-east1.', 'Take daily BigQuery table snapshots in us-central1.', 'stream data changes from BigQuery tables in us-central1 to us-east1.'
  - In `stem`: original `us-cenLral1` → corrected `us-central1` (original found in PDF text: yes)
  - In `stem`: original `us-eastI` → corrected `us-east1` (original found in PDF text: yes)
  - In `stem`: original `us-cent rall` → corrected `us-central1` (original found in PDF text: yes)
  - In `option:A`: original `bq 1cad` → corrected `bq load` (original found in PDF text: yes)
  - In `option:B`: original `us-central I to us-easel.` → corrected `us-central1 to us-east1.` (original found in PDF text: yes)
  - In `option:C`: original `n-nant.ral)` → corrected `us-central1.` (original found in PDF text: yes)
  - In `option:D`: original `BigQuery lables in us-controll to us-casc1.Mark this item for later review.` → corrected `BigQuery tables in us-central1 to us-east1.` (original found in PDF text: yes)

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q454's letters | Option mapping (Q454 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q340 | exact | pp. 320–321 | B | A | A→B, B→C, C→D, D→A | no |
| Q442 | exact | pp. 403–404 | C | B | A→A, B→C, C→B, D→D | yes |

**Cursor's earlier conclusion:** explanation claim detected as B / `agrees`. Issues: inconsistent_duplicate_key, ocr_text_corrected.

**Unresolved: why it is contested, and evidence still needed:** see Q340; the same conflict applies.

#### Q342 — `pdf:342`, PDF pp. 322–323

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?

A. Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving.
B. Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery.
C. Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations.
D. Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving.
~~~~

**Source fact: printed key:** `Answer: D` on PDF p. 323. Bank `answer_primary`: D.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Analysis
Option D directly satisfies the requirement of producing engineered features that are automatically available for both training and inference. By pre-computing the aggregations in a separate BigQuery table, the feature values are materialized and can be joined consistently when the model is trained or scored, eliminating the need for runtime calculations or manual feature pipelines. This approach leverages BigQuery's scalability and ensures that the same version of each feature is used throughout the model lifecycle.
In contrast, options A and C rely on real-time processing or in-query transformations that can drift between training and serving, potentially causing feature inconsistency. Option B introduces unnecessary data movement and extra processing stages (export → Dataflow → re-import), adding complexity and latency while still requiring custom code to maintain feature consistency. Therefore, materializing the features in a dedicated BigQuery table (Option D) provides the most reliable, cost-effective, and maintainable solution.
References
BigQuery ML documentation on using external feature tables: https://cloud.google.com/bigquery-ml/docs/feature-tables
Best practices for feature engineering in BigQuery: https://cloud.google.com/bigquery/docs/feature-engineering-best-practices
~~~~

**Text corrections applied:** none.

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q342's letters | Option mapping (Q342 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q453 | exact | pp. 414–416 | A | C | A→B, B→C, C→A, D→D | no |
| Q455 | exact | pp. 417–418 | A | C | A→B, B→C, C→A, D→D | no |

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: inconsistent_duplicate_key.

**Unresolved: why it is contested:** There are three copies. Q342's key D is a separate table of pre-computed features joined at training and serving. Q453 and Q455 are keyed A, the TRANSFORM clause, which is Q342's C. Q453 and Q455 agree, and Q455 repeats Q453 verbatim. Q342's explanation argues for D and states that the TRANSFORM clause "can drift between training and serving". The Q453/Q455 explanations argue for TRANSFORM as the way to keep features consistent. The text corrections to Q453 and Q455 were taken from Q342's wording.

**Unresolved: evidence still needed:** BigQuery ML documentation on the TRANSFORM clause: whether it supports the windowed aggregations described (average over the last 24 hours, time since the last transaction) and applies them automatically at prediction. Then a human decision.

#### Q453 — `pdf:453`, PDF pp. 414–416

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?

A. Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations.
B. Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving.
C. Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery.
D. Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving.
~~~~

**Source fact: printed key:** `Answer: A` on PDF p. 415. Bank `answer_primary`: A.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
- The `TRANSFORM` clause in BigQuery ML is designed for feature engineering within the model definition. It allows defining SQL expressions to create new features directly from the input data. This ensures the same transformations are automatically applied during both training and prediction, maintaining consistency. BigQuery SQL supports window functions and other aggregation functions needed for time-window calculations.
- The `TRANSFORM` clause is the most efficient, consistent, and automated way to prepare features for a BigQuery ML model. It leverages BigQuery's built-in capabilities and avoids unnecessary data movement and external dependencies.
- Example:
```sql
CREATE OR REPLACE MODEL
`your_project.your_dataset.fraud_model` OPTIONS(model_type='logistic_reg') AS
SELECT
*,
AVG(transaction_amount) OVER (ORDER BY transaction_time RANGE BETWEEN INTERVAL 24 HOUR PRECEDING AND CURRENT ROW) AS avg_transaction_amount_last_24_hours,
TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), MAX(transaction_time) OVER (), MINUTE) AS time_since_last_transaction
FROM
`your_project.your_dataset.transactions`
```
### Analysis of Each Option
- Option A: Correct. The `TRANSFORM` clause in BigQuery ML is specifically designed for feature engineering within the model definition. It allows you to define SQL expressions to create new features directly from the input data. This ensures that the same transformations are automatically applied during both training and prediction, maintaining consistency.
- Option B: Incorrect. While viable, this approach introduces extra complexity and latency. It requires setting up and managing a Cloud Run function, a feature store, and triggers. This adds overhead compared to using BigQuery's built-in capabilities. Also, maintaining consistency between the Cloud Run function's logic and the model's expectations can be challenging.
- Option C: Incorrect. This is the least efficient option. It involves exporting data, running a Dataflow job (which adds complexity and cost), and re-importing the data. This introduces significant overhead and is unnecessary when BigQuery ML can handle the feature engineering directly.
- Option D: Incorrect. This approach can work, but it requires managing a separate table and ensuring that the pre-computed features are kept up-to-date. It also adds complexity to the model training and serving queries, as you need to perform the join. The `TRANSFORM` clause provides a more streamlined and integrated solution.
### Key Takeaways
- The `TRANSFORM` clause in BigQuery ML is a powerful tool for feature engineering within the model definition.
- It ensures consistency between training and prediction by applying the same transformations automatically.
- It is more efficient and less complex than using external services like Cloud Run or Dataflow for feature engineering.
- Avoid unnecessary data movement and external dependencies when BigQuery ML can handle the feature engineering directly.
### Correct Answer
- Option A: Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations.
~~~~

**Text corrections applied (override file; Cursor's earlier conclusion that these are source text errors):**

- `pde-q453-ocr` (ocr_text_corrected). Rationale: OCR misreads of BigQuery ML syntax and a feature name. The same question appears cleanly as Q342 ('TRANSFORM clause within the CREATE MODEL statement', 'average_transaction_amount_last_24_hours', 'time-window'). Evidence cited: Q342 and the Q453 explanation ('The `TRANSFORM` clause in BigQuery ML').
  - In `stem`: original `average_transaction_anount_last_24_hours` → corrected `average_transaction_amount_last_24_hours` (original found in PDF text: yes)
  - In `stem`: original `timewindow` → corrected `time-window` (original found in PDF text: yes)
  - In `option:A`: original `TRANSTORM clause within the CELEATL MODEL` → corrected `TRANSFORM clause within the CREATE MODEL` (original found in PDF text: yes)
  - In `option:B`: original `implement a` → corrected `Implement a` (original found in PDF text: yes)

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q453's letters | Option mapping (Q453 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q342 | exact | pp. 322–323 | D | D | A→C, B→A, C→B, D→D | no |
| Q455 | exact | pp. 417–418 | A | A | A→A, B→B, C→C, D→D | yes |

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: inconsistent_duplicate_key, ocr_text_corrected.

**Unresolved: why it is contested, and evidence still needed:** see Q342; the same conflict applies.

#### Q455 — `pdf:455`, PDF pp. 417–418

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?

A. Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations.
B. Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving.
C. Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery.
D. Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving.
~~~~

**Source fact: printed key:** `Answer: A` on PDF p. 417. Bank `answer_primary`: A.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
- The `TRANSFORM` clause in BigQuery ML is designed for feature engineering within the model definition. It allows defining SQL expressions to create new features directly from the input data. This ensures the same transformations are automatically applied during both training and prediction, maintaining consistency. BigQuery SQL supports window functions and other aggregation functions needed for time-window calculations.
- The `TRANSFORM` clause is the most efficient, consistent, and automated way to prepare features for a BigQuery ML model. It leverages BigQuery's built-in capabilities and avoids unnecessary data movement and external dependencies.
- Example:
```sql
CREATE OR REPLACE MODEL
`your_project.your_dataset.fraud_model` OPTIONS(model_type='logistic_reg') AS
SELECT
*,
AVG(transaction_amount) OVER (ORDER BY transaction_time RANGE BETWEEN INTERVAL 24 HOUR PRECEDING AND CURRENT ROW) AS avg_transaction_amount_last_24_hours,
TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), MAX(transaction_time) OVER (), MINUTE) AS time_since_last_transaction
FROM
`your_project.your_dataset.transactions`
```
### Analysis of Each Option
- Option A: Correct. The `TRANSFORM` clause in BigQuery ML is specifically designed for feature engineering within the model definition. It allows you to define SQL expressions to create new features directly from the input data. This ensures that the same transformations are automatically applied during both training and prediction, maintaining consistency.
- Option B: Incorrect. While viable, this approach introduces extra complexity and latency. It requires setting up and managing a Cloud Run function, a feature store, and triggers. This adds overhead compared to using BigQuery's built-in capabilities. Also, maintaining consistency between the Cloud Run function's logic and the model's expectations can be challenging.
- Option C: Incorrect. This is the least efficient option. It involves exporting data, running a Dataflow job (which adds complexity and cost), and re-importing the data. This introduces significant overhead and is unnecessary when BigQuery ML can handle the feature engineering directly.
- Option D: Incorrect. This approach can work, but it requires managing a separate table and ensuring that the pre-computed features are kept up-to-date. It also adds complexity to the model training and serving queries, as you need to perform the join. The `TRANSFORM` clause provides a more streamlined and integrated solution.
### Key Takeaways
- The `TRANSFORM` clause in BigQuery ML is a powerful tool for feature engineering within the model definition.
- It ensures consistency between training and prediction by applying the same transformations automatically.
- It is more efficient and less complex than using external services like Cloud Run or Dataflow for feature engineering.
- Avoid unnecessary data movement and external dependencies when BigQuery ML can handle the feature engineering directly.
### Correct Answer
- Option A: Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations.
~~~~

**Text corrections applied (override file; Cursor's earlier conclusion that these are source text errors):**

- `pde-q455-ocr` (ocr_text_corrected). Rationale: Same OCR misreads as Q453, of which Q455 is a verbatim repeat in the source; the clean wording is in Q342. Evidence cited: Q342, Q453.
  - In `stem`: original `average_transaction_anount_last_24_hours` → corrected `average_transaction_amount_last_24_hours` (original found in PDF text: yes)
  - In `stem`: original `timewindow` → corrected `time-window` (original found in PDF text: yes)
  - In `option:A`: original `TRANSTORM clause within the CELEATL MODEL` → corrected `TRANSFORM clause within the CREATE MODEL` (original found in PDF text: yes)
  - In `option:B`: original `implement a` → corrected `Implement a` (original found in PDF text: yes)

**Source fact: duplicate relationships:**

| Partner | Stage | Partner pages | Partner's printed key | Partner's key in Q455's letters | Option mapping (Q455 → partner) | Agrees? |
|---|---|---|---|---|---|---|
| Q342 | exact | pp. 322–323 | D | D | A→C, B→A, C→B, D→D | no |
| Q453 | exact | pp. 414–416 | A | A | A→A, B→B, C→C, D→D | yes |

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: inconsistent_duplicate_key, ocr_text_corrected.

**Unresolved: why it is contested, and evidence still needed:** see Q342; the same conflict applies.

#### Q413 — `pdf:413`, PDF p. 376

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Which of the following statements is NOT true regarding Bigtable access roles?

A. Using IAM roles, you cannot give a user access to only one table in a project, rather than all tables in a project.
B. To give a user access to only one table in a project, grant the user the Bigtable Editor role for that table.
C. You can configure access control only at the project level.
D. To give a user access to only one table in a project, you must configure access through your application.
~~~~

**Source fact: printed key:** `Answer: B` on PDF p. 376. Bank `answer_primary`: B.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
Option B is incorrect. Bigtable access control using IAM allows for granular permission management, down to the table level. You can grant users specific roles for individual tables, not just at the project level. While the Bigtable Editor role provides broad access, you can use more restricted roles, like the Bigtable Data Reader or Bigtable Data Writer, directly on a specific table to control access. Option A is correct; IAM does allow control at table level. Option C is incorrect because IAM configuration is not limited to the project level. Option D is a correct technique since you can control access through the application and its code using, for instance, service accounts. Granting the Bigtable Editor role at the table level provides edit access not just read access. Therefore, the statement in option B is incorrect and violates the principle of least privilege by granting unnecessary broad privileges. The correct approach would be to use the appropriate data-level roles for specific tables and not the editor role for only read access.
Authoritative links:
IAM roles for Bigtable: https://cloud.google.com/bigtable/docs/access-control#roles
Bigtable IAM Granular Control: https://cloud.google.com/bigtable/docs/access-control#table-level-permissions
IAM overview: https://cloud.google.com/iam/docs/overview
~~~~

**Text corrections applied:** none.

**Duplicate relationships:** none.

**Cursor's earlier conclusion:** explanation claim detected as A / `differs`. Issues: answer_audit_flag. `answer_reviews` rationale: "A 'NOT true' question whose key (B) assumes Bigtable IAM could not be granted per table. The source's explanation states the opposite ('IAM does allow control at table level', 'Option A is correct') while still keying B, so it contradicts itself; Bigtable now supports table-level IAM, which makes the premise of the key outdated. Kept for practice with provisional feedback only."

**Unresolved: why it is contested:** This is a "NOT true" question keyed B. The explanation says "Option B is incorrect", which supports B as the false statement, "Option A is correct; IAM does allow control at table level", "Option C is incorrect" and "Option D is a correct technique". Read literally, the explanation calls the statements in B and C untrue. It also contradicts A's statement ("you cannot give a user access to only one table"). So by the source's own reasoning, more than one option may be a NOT-true statement. Cursor's earlier review described the explanation as contradicting the key. This packet reads the explanation as supporting B but implying that several options qualify, so that review conclusion is itself disputed.

**Unresolved: evidence still needed:** Current Cloud Bigtable access-control documentation (table-level IAM) to decide which statements are false today, and a human decision on whether the question has exactly one defensible answer or should be retired.

#### Q418 — `pdf:418`, PDF pp. 379–380

**Source fact: stem and options** (single answer in the bank; instruction in stem: none)

~~~~text
Which is the preferred method to use to avoid hotspotting in time series data in Bigtable?

A. Field promotion
B. Randomization
C. Salting
D. Hashing
~~~~

**Source fact: printed key:** `Answer: A` on PDF p. 380. Bank `answer_primary`: A.

**Source fact: full explanation** (as stored in the bank, extracted from the PDF text layer and reflowed; this packet did not compare it with the PDF word for word):

~~~~text
The preferred method to avoid hotspotting in time series data in Bigtable is Salting.
Hotspotting in Bigtable occurs when a disproportionate amount of read or write requests are directed to a single node or a small range of nodes in the cluster. This usually happens when the row keys are sequential or have a common prefix, which is typical in time series data where data is often written chronologically. This leads to imbalanced load distribution and can degrade performance.
1. Salting involves adding a random prefix to the row key. This distributes the writes across multiple nodes in the Bigtable cluster because the prefixes ensure that rows with similar timestamps get scattered. The random prefix will break up the sequential nature of the timestamps and allow for more balanced distribution across the nodes. When reading data, you'll need to scan across all possible salt values.
2. Field promotion is a technique used in schema design and data modeling but doesn't directly address the hotspotting problem in Bigtable.
3. Randomization (if implying completely random row keys) can distribute writes but makes efficient querying of time ranges virtually impossible because you can't predict where the data for a specific time range will reside.
4. Hashing can be useful for distributing keys, but its effectiveness depends on the hash function and the distribution of the input keys. In the context of time series data, if the hash function is not carefully chosen, it can still lead to some hotspotting. Salting is simpler and easier to implement, therefore the preferred method. It's a common and well-understood technique for mitigating hotspotting in Bigtable. The prefix ensures the data is spread across the nodes, even with sequential input, without sacrificing too much in the ability to query.
Therefore, salting is the most appropriate method to avoid hotspotting in time-series data in Bigtable because it effectively distributes writes across multiple nodes while still allowing for reasonable querying using range scans.
Further reading:
1. Designing your schema - Google Cloud Bigtable
2. Key Visualizer - Google Cloud Bigtable
~~~~

**Text corrections applied:** none.

**Duplicate relationships:** none.

**Cursor's earlier conclusion:** explanation claim detected as (none) / `no_explicit_claim`. Issues: explanation_contradicts_key. `answer_reviews` rationale: "The key is A (field promotion) but the source's explanation opens with 'The preferred method ... is Salting' (C) and argues for it. Bigtable's schema-design guidance recommends field promotion over salting for time series, so the key is plausible, but the source contradicts itself and the question is not graded authoritatively."

**Unresolved: why it is contested:** The printed key is A (field promotion). The explanation opens with "The preferred method to avoid hotspotting in time series data in Bigtable is Salting" (C) and argues against field promotion. The explanation contradicts the key. Cursor's earlier rationale added an outside claim that Bigtable's schema-design guidance prefers field promotion. That claim is not from the source, and this packet does not check it.

**Unresolved: evidence still needed:** The current Cloud Bigtable schema-design guidance for time-series row keys, then a human decision between the printed key and the explanation.

## Part B — The 24 low-confidence mappings

All 24 have `confidence` low (`confidence_value` 0.45), `needs_review` true and provenance `manually_verified`. That provenance means Cursor's Pass 3 targeted these questions. In every case Pass 3 recorded "confirm" with low confidence, keeping the Pass 2 objective. Algorithmic candidates come from Pass 1 (`pde_mapping_candidates.jsonl`): score = keyword score + TF-IDF.

| Q | Final primary | Pass 1 top candidate | Final = Pass 1 top? | Pass 1 margin |
|---|---|---|---|---|
| Q22 | 4.2 | 4.2 (5.41) | yes | 1.76 |
| Q78 | 2.2 | 5.5 (4.28) | no | 1.25 |
| Q113 | 4.2 | 5.3 (4.0) | no | 2.99 |
| Q174 | 4.2 | 5.4 (1.03) | no | 0.6 |
| Q181 | 2.1 | 3.1 (2.2) | no | 1.1 |
| Q192 | 4.2 | 4.2 (1.41) | yes | 1.26 |
| Q357 | 3.2 | 5.4 (1.52) | no | 0.2 |
| Q367 | 4.2 | 4.2 (4.53) | yes | 2.83 |
| Q368 | 4.2 | 4.2 (8.16) | yes | 8.02 |
| Q369 | 4.2 | 4.2 (4.74) | yes | 4.65 |
| Q371 | 4.2 | 4.2 (7.4) | yes | 6.42 |
| Q385 | 2.3 | 2.2 (2.59) | no | 1.3 |
| Q386 | 2.2 | 2.2 (5.51) | yes | 2.22 |
| Q394 | 2.2 | 4.3 (3.86) | no | 2.18 |
| Q399 | 5.1 | 5.1 (3.25) | yes | 0.81 |
| Q402 | 2.1 | 5.1 (3.1) | no | 0.83 |
| Q403 | 2.2 | 2.2 (4.94) | yes | 3.76 |
| Q405 | 5.1 | 5.1 (2.21) | yes | 0.75 |
| Q407 | 5.1 | 5.4 (3.47) | no | 1.93 |
| Q408 | 2.2 | 5.1 (3.14) | no | 1.63 |
| Q409 | 5.1 | 5.1 (3.06) | yes | 0.75 |
| Q410 | 2.1 | 5.1 (2.96) | no | 1.32 |
| Q411 | 3.1 | 3.1 (2.98) | yes | 1.91 |
| Q426 | 3.1 | 3.1 (3.56) | yes | 2.22 |

### Q22 — PDF pp. 21–22

**Source fact: stem and options** (printed key D):

~~~~text
Your company has hired a new data scientist who wants to perform complicated analyses across very large datasets stored in Google Cloud Storage and in a
Cassandra cluster on Google Compute Engine. The scientist primarily wants to create labelled data sets for machine learning projects, along with some visualization tasks. She reports that her laptop is not powerful enough to perform her tasks and it is slowing her down. You want to help her perform her tasks.
What should you do?

A. Run a local version of Jupiter on the laptop.
B. Grant the user access to Google Cloud Shell.
C. Host a visualization tool on a VM on Google Compute Engine.
D. Deploy Google Cloud Datalab to a virtual machine (VM) on Google Compute Engine.
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: 1.3 Designing for flexibility and portability
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Notebook environment for data science (Datalab, retired)
- Rationale: "Notebook environment for data science (Datalab, retired). Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Also touches 1.3 Designing for flexibility and portability. Review note: Datalab is retired; the remaining skill is a cloud notebook for ML data preparation, a weak fit to the current guide."
- Pass 2 row: `22\|4.2.1\|1.3\|medium\|Notebook environment for data science (Datalab, retired)`
- Pass 3 row: `22\|confirm\|\|low\|Datalab is retired; the remaining skill is a cloud notebook for ML data preparation, a weak fit to the current guide.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 5.41 (5.0 + 0.034) | label, machine learning, vertex ai | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 4.1 | 3.65 (3.4 + 0.021) | visualiz | Preparing data for visualization | Connecting to tools |
| 3 | 5.5 | 0.84 (0.8 + 0.004) | replicat | Maintaining awareness of failures and mitigating impact | Data replication and failover (e.g., Cloud SQL, Redis clusters) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Cloud Datalab is retired, and no consideration in the guide covers providing an analysis or notebook environment. The main alternatives are 4.1 (visualization; Pass 1 second at 3.65) and the current secondary 1.3. What separates them: whether the skill tested is preparing labelled ML datasets (4.2), visualisation (4.1) or choosing a portable compute environment (1.3). Alternatively, mark it as outside the current guide.

### Q78 — PDF pp. 76–77

**Source fact: stem and options** (printed key A):

~~~~text
You are responsible for writing your company's ETL pipelines to run on an Apache Hadoop cluster. The pipeline will require some checkpointing and splitting pipelines. Which method should you use to write the pipelines?

A. PigLatin using Pig
B. HiveQL using Hive
C. Java using MapReduce
D. Python using MapReduce
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.2 Building the pipelines
- Primary consideration (`pde-2.2-2`): "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing processing services / Pig for checkpointed Hadoop ETL
- Rationale: "Pig for checkpointed Hadoop ETL. Tests "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)" (2.2 Building the pipelines). Review note: Choosing Pig for checkpointed, splitting ETL on Hadoop is a processing-tool choice; the skill is dated, so confidence stays low."
- Pass 2 row: `78\|2.2.2\|\|low\|Pig for checkpointed Hadoop ETL`
- Pass 3 row: `78\|confirm\|\|\|Choosing Pig for checkpointed, splitting ETL on Hadoop is a processing-tool choice; the skill is dated, so confidence stays low.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.5 | 4.28 (4.2 + 0.007) | checkpoint | Maintaining awareness of failures and mitigating impact | Designing system for fault tolerance and managing restarts |
| 2 | 2.1 | 3.03 (2.8 + 0.019) | etl | Planning the data pipelines | Defining data transformation and orchestration logic |
| 3 | 2.2 | 1.68 (1.4 + 0.024) | hadoop | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |

**Guide wording, primary objective 2.2 Building the pipelines (all considerations):**

1. Data cleansing
2. Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)
3. Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment
4. Data acquisition and import
5. Integrating with new data sources

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Pass 1 ranked 5.5 first, but only on the keyword "checkpoint", and 2.1 second on "ETL". The final primary, 2.2, came third. What separates them: whether the question is choosing a tool in the Hadoop ecosystem (2.2 "Identifying the services") or designing transformation logic (2.1). Pig is not named in the guide.

### Q113 — PDF pp. 113–114

**Source fact: stem and options** (printed key C):

~~~~text
You are a retailer that wants to integrate your online sales capabilities with different in-home assistants, such as Google Home. You need to interpret customer voice commands and issue an order to the backend systems. Which solutions should you choose?

A. Speech-to-Text API
B. Cloud Natural Language API
C. Dialogflow Enterprise Edition
D. AutoML Natural Language
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Dialogflow for voice ordering
- Rationale: "Dialogflow for voice ordering. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: Dialogflow for voice ordering is conversational AI, outside the data engineer guide except as a pre-built ML service."
- Pass 2 row: `113\|4.2.1\|\|low\|Dialogflow for voice ordering`
- Pass 3 row: `113\|confirm\|\|low\|Dialogflow for voice ordering is conversational AI, outside the data engineer guide except as a pre-built ML service.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.3 | 4.0 (3.6 + 0.033) | enterprise edition | Organizing workloads based on business requirements | Capacity management (e.g., BigQuery Editions and reservations) |
| 2 | 2.2 | 1.01 (0.8 + 0.018) | trigger | Building the pipelines | Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment |
| 3 | 4.2 | 0.51 (0.4 + 0.009) | model | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Conversational AI (Dialogflow) is not named in the guide. Pass 1 ranked 5.3 first only because "Enterprise Edition" matched an edition keyword. 4.2 is a fallback for pre-built ML services. What separates them: a decision whether pre-built AI APIs belong under 4.2 or are out of scope.

### Q174 — PDF pp. 167–168

**Source fact: stem and options** (printed key A):

~~~~text
You work for a large financial institution that is planning to use Dialogflow to create a chatbot for the company's mobile app. You have reviewed old chat logs and tagged each conversation for intent based on each customer's stated intention for contacting customer service. About 70% of customer requests are simple requests that are solved within 10 intents. The remaining 30% of inquiries require much longer, more complicated requests. Which intents should you automate first?

A. Automate the 10 intents that cover 70% of the requests so that live agents can handle more complicated requests.
B. Automate the more complicated requests first because those require more of the agents' time.
C. Automate a blend of the shortest and longest intents to be representative of all intents.
D. Automate intents in places where common words such as 'payment' appear only once so the software isn't confused.
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Prioritizing chatbot intents in Dialogflow
- Rationale: "Prioritizing chatbot intents in Dialogflow. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: Prioritising chatbot intents is conversational-AI design, outside the data engineer guide."
- Pass 2 row: `174\|4.2.1\|\|low\|Prioritizing chatbot intents in Dialogflow`
- Pass 3 row: `174\|confirm\|\|low\|Prioritising chatbot intents is conversational-AI design, outside the data engineer guide.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.4 | 1.03 (1.0 + 0.002) | logs | Monitoring and troubleshooting processes | Observability of data processes (e.g., Cloud Monitoring, Cloud Logging, BigQuery admin panel) |
| 2 | 4.2 | 0.43 (0.4 + 0.003) | model | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 3 | 3.1 | 0.11 (0.0 + 0.009) | — | Selecting storage systems | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Choosing which chatbot intents to automate first is not covered by any consideration. Pass 1 found almost nothing (top score 1.03, for "logs"). The question is a candidate for "outside the current guide" rather than a choice between objectives.

### Q181 — PDF p. 174

**Source fact: stem and options** (printed key D):

~~~~text
You need to give new website users a globally unique identifier (GUID) using a service that takes in data points and returns a GUID. This data is sourced from both internal and external systems via HTTP calls that you will make via microservices within your pipeline. There will be tens of thousands of messages per second and that can be multi-threaded. and you worry about the backpressure on the system. How should you design your pipeline to minimize that backpressure?

A. Call out to the service via HTTP.
B. Create the pipeline statically in the class definition.
C. Create a new object in the startBundle method of DoFn.
D. Batch the job into ten-second increments.
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.1 Planning the data pipelines
- Primary consideration (`pde-2.1-2`): "Defining data transformation and orchestration logic"
- Secondary objectives: 5.1 Optimizing resources
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Defining transformation and orchestration logic / Batching calls to an external identifier service
- Rationale: "Batching calls to an external identifier service. Tests "Defining data transformation and orchestration logic" (2.1 Planning the data pipelines). Also touches 5.1 Optimizing resources. Review note: Batching calls to an external service to limit backpressure is pipeline processing logic; the scenario is vague, so confidence stays low."
- Pass 2 row: `181\|2.1.2\|5.1\|low\|Batching calls to an external identifier service`
- Pass 3 row: `181\|confirm\|\|low\|Batching calls to an external service to limit backpressure is pipeline processing logic; the scenario is vague, so confidence stays low.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 3.1 | 2.2 (2.0 + 0.017) | globally | Selecting storage systems | Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore) |
| 2 | 2.1 | 1.1 (1.0 + 0.008) | source | Planning the data pipelines | Defining data sources and sinks |
| 3 | 2.2 | 0.54 (0.4 + 0.012) | aggregat | Building the pipelines | Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment |

**Guide wording, primary objective 2.1 Planning the data pipelines (all considerations):**

1. Defining data sources and sinks
2. Defining data transformation and orchestration logic
3. Networking fundamentals
4. Data encryption

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** The scenario is about making tens of thousands of HTTP calls to an external GUID service from within a pipeline (option C mentions a DoFn and startBundle). Pass 1 ranked 3.1 first only on "globally". The real choice is between 2.1 (transformation logic), 2.2 (building pipelines with Dataflow or Beam) and the current secondary 5.1. What separates them: whether the skill is Beam implementation detail (2.2) or pipeline design (2.1).

### Q192 — PDF pp. 184–185

**Source fact: stem and options** (printed key D):

~~~~text
You are implementing a chatbot to help an online retailer streamline their customer service. The chatbot must be able to respond to both text and voice inquiries.
You are looking for a low-code or no-cade option, and you want to be able to easily train the chatbot to provide answers to keywords. What should you do?

A. Use the Cloud Speech-to-Text API to build a Python application in App Engine.
B. Use the Cloud Speech-to-Text API to build a Python application in a Compute Engine instance.
C. Use Dialogflow for simple queries and the Cloud Speech-to-Text API for complex queries.
D. Use Dialogflow to implement the chatbot, defining the intents based on the most common queries collected.
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Dialogflow chatbot defined by intents
- Rationale: "Dialogflow chatbot defined by intents. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: A Dialogflow chatbot is conversational AI, outside the data engineer guide."
- Pass 2 row: `192\|4.2.1\|\|low\|Dialogflow chatbot defined by intents`
- Pass 3 row: `192\|confirm\|\|low\|A Dialogflow chatbot is conversational AI, outside the data engineer guide.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 1.41 (1.2 + 0.018) | feature, machine learning | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 2.1 | 0.15 (0.0 + 0.013) | — | Planning the data pipelines | (no keyword matched a consideration; TF-IDF only) |
| 3 | 2.3 | 0.13 (0.0 + 0.011) | — | Deploying and operationalizing the pipelines | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Same issue as Q174: a Dialogflow chatbot is not covered by the guide. Pass 1 agrees with 4.2, but weakly (1.41, from "feature" and "machine learning"). 4.2 is a fallback.

### Q357 — PDF p. 335

**Source fact: stem and options** (printed key D):

~~~~text
Which of the following statements about Legacy SQL and Standard SQL is not true?

A. Standard SQL is the preferred query language for BigQuery.
B. If you write a query in Legacy SQL, it might generate an error if you try to run it with Standard SQL.
C. One difference between the two query languages is how you specify fully-qualified table names (i.e. table names that include their associated project name).
D. You need to set a query language for each dataset and the default is Standard SQL.
~~~~

**Cursor's mapping:**

- Primary domain: Section 3: Storing the data
- Primary objective: 3.2 Planning for using a data warehouse
- Primary consideration (`pde-3.2-1`): "Designing the data model"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Designing the warehouse data model / Legacy SQL versus standard SQL
- Rationale: "Legacy SQL versus standard SQL. Tests "Designing the data model" (3.2 Planning for using a data warehouse). Review note: Legacy versus standard SQL syntax is a dated query-language detail, a weak fit to the current guide."
- Pass 2 row: `357\|3.2.1\|\|low\|Legacy SQL versus standard SQL`
- Pass 3 row: `357\|confirm\|\|\|Legacy versus standard SQL syntax is a dated query-language detail, a weak fit to the current guide.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.4 | 1.52 (1.4 + 0.01) | error | Monitoring and troubleshooting processes | Troubleshooting error messages, billing issues, and quotas |
| 2 | 1.1 | 1.32 (1.08 + 0.02) | complian, dataset level | Designing for security and compliance | Designing the project, dataset, and table architecture to ensure proper data governance |
| 3 | 4.2 | 0.54 (0.4 + 0.012) | feature | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |

**Guide wording, primary objective 3.2 Planning for using a data warehouse (all considerations):**

1. Designing the data model
2. Deciding the degree of data normalization
3. Mapping business requirements
4. Defining architecture to support data access patterns

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Legacy SQL versus GoogleSQL is about the query dialect, not data modelling. Pass 1's scores were weak and close (5.4 at 1.52, 1.1 at 1.32, margin 0.2), and the final 3.2 was not among them. What separates them: whether dialect knowledge belongs to warehouse planning (3.2), analysis preparation (4.1) or neither. Option D's "set a query language for each dataset" also needs a fact check, separate from the mapping.

### Q367 — PDF pp. 342–343

**Source fact: stem and options** (printed key C):

~~~~text
The CUSTOM tier for Cloud Machine Learning Engine allows you to specify the number of which types of cluster nodes?

A. Workers
B. Masters, workers, and parameter servers
C. Workers and parameter servers
D. Parameter servers
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: 5.1 Optimizing resources
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Custom scale tier in Cloud ML Engine
- Rationale: "Custom scale tier in Cloud ML Engine. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Also touches 5.1 Optimizing resources. Review note: Custom scale tiers of Cloud ML Engine (now Vertex AI) are retired product details."
- Pass 2 row: `367\|4.2.1\|5.1\|low\|Custom scale tier in Cloud ML Engine`
- Pass 3 row: `367\|confirm\|\|low\|Custom scale tiers of Cloud ML Engine (now Vertex AI) are retired product details.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 4.53 (4.0 + 0.044) | machine learning, model, vertex ai | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 5.1 | 1.7 (1.5 + 0.017) | workers | Optimizing resources | Ensuring that enough resources are available for business-critical data processes |
| 3 | 1.1 | 0.13 (0.0 + 0.011) | — | Designing for security and compliance | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a retired-product detail (Cloud ML Engine scale tiers). 4.2 is the closest objective, but the 4.2 consideration is about preparing data for ML. What separates them: a decision whether ML-platform configuration counts under 4.2 or is out of scope.

### Q368 — PDF p. 343

**Source fact: stem and options** (printed key C):

~~~~text
Which software libraries are supported by Cloud Machine Learning Engine?

A. Theano and TensorFlow
B. Theano and Torch
C. TensorFlow
D. TensorFlow and Torch
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Libraries supported by Cloud ML Engine
- Rationale: "Libraries supported by Cloud ML Engine. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: Libraries supported by Cloud ML Engine (now Vertex AI) are retired product details."
- Pass 2 row: `368\|4.2.1\|\|low\|Libraries supported by Cloud ML Engine`
- Pass 3 row: `368\|confirm\|\|low\|Libraries supported by Cloud ML Engine (now Vertex AI) are retired product details.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 8.16 (7.0 + 0.096) | machine learning, model, tensorflow, vertex ai | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 2.2 | 0.14 (0.0 + 0.011) | — | Building the pipelines | (no keyword matched a consideration; TF-IDF only) |
| 3 | 2.1 | 0.12 (0.0 + 0.01) | — | Planning the data pipelines | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a retired-product detail (libraries supported by Cloud ML Engine). Pass 1 strongly prefers 4.2 (8.16, margin 8.02). The uncertainty is about relevance to the guide, not which objective.

### Q369 — PDF p. 344

**Source fact: stem and options** (printed key B):

~~~~text
Which TensorFlow function can you use to configure a categorical column if you don't know all of the possible values for that column?

A. categorical_column_with_vocabulary_list
B. categorical_column_with_hash_bucket
C. categorical_column_with_unknown_values
D. sparse_column_with_keys
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / TensorFlow categorical columns with hash buckets
- Rationale: "TensorFlow categorical columns with hash buckets. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: A TensorFlow feature-column API detail rather than a data engineering skill."
- Pass 2 row: `369\|4.2.1\|\|low\|TensorFlow categorical columns with hash buckets`
- Pass 3 row: `369\|confirm\|\|low\|A TensorFlow feature-column API detail rather than a data engineering skill.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 4.74 (4.4 + 0.029) | feature, machine learning, model, tensorflow | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 1.2 | 0.09 (0.0 + 0.007) | — | Designing for reliability and fidelity | (no keyword matched a consideration; TF-IDF only) |
| 3 | 4.1 | 0.09 (0.0 + 0.008) | — | Preparing data for visualization | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a TensorFlow feature-column API detail. Pass 1 strongly prefers 4.2 (4.74). The uncertainty is about relevance to a data-engineering guide, not which objective.

### Q371 — PDF pp. 345–346

**Source fact: stem and options** (printed key A):

~~~~text
To run a TensorFlow training job on your own computer using Cloud Machine Learning Engine, what would your command start with?

A. gcloud ml-engine local train
B. gcloud ml-engine jobs submit training
C. gcloud ml-engine jobs submit training local
D. You can't run a TensorFlow program on your own computer using Cloud ML Engine .
~~~~

**Cursor's mapping:**

- Primary domain: Section 4: Preparing and using data for analysis
- Primary objective: 4.2 Preparing data for AI and ML
- Primary consideration (`pde-4.2-1`): "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Feature engineering, training and serving with BigQuery ML / Local training with the ml-engine CLI
- Rationale: "Local training with the ml-engine CLI. Tests "Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)" (4.2 Preparing data for AI and ML). Review note: The ml-engine CLI is retired (now Vertex AI)."
- Pass 2 row: `371\|4.2.1\|\|low\|Local training with the ml-engine CLI`
- Pass 3 row: `371\|confirm\|\|low\|The ml-engine CLI is retired (now Vertex AI).`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.2 | 7.4 (6.6 + 0.066) | machine learning, model, tensorflow | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |
| 2 | 5.4 | 0.98 (0.8 + 0.015) | debug | Monitoring and troubleshooting processes | Troubleshooting error messages, billing issues, and quotas |
| 3 | 2.3 | 0.28 (0.0 + 0.023) | — | Deploying and operationalizing the pipelines | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 4.2 Preparing data for AI and ML (all considerations):**

1. Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML)
2. Preparing unstructured data for embeddings and retrieval-augmented generation (RAG)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a retired CLI detail (gcloud ml-engine local train). Pass 1 prefers 4.2 (7.4). The uncertainty is about relevance, not which objective.

### Q385 — PDF pp. 356–357

**Source fact: stem and options** (printed key B):

~~~~text
Which Java SDK class can you use to run your Dataflow programs locally?

A. LocalRunner
B. DirectPipelineRunner
C. MachineRunner
D. LocalPipelineRunner
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.3 Deploying and operationalizing the pipelines
- Primary consideration (`pde-2.3-2`): "CI/CD (Continuous Integration and Continuous Deployment)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: CI/CD for data pipelines / Running Dataflow programs locally
- Rationale: "Running Dataflow programs locally. Tests "CI/CD (Continuous Integration and Continuous Deployment)" (2.3 Deploying and operationalizing the pipelines). Review note: DirectPipelineRunner is a retired Dataflow SDK class (now DirectRunner in Apache Beam)."
- Pass 2 row: `385\|2.3.2\|\|low\|Running Dataflow programs locally`
- Pass 3 row: `385\|confirm\|\|low\|DirectPipelineRunner is a retired Dataflow SDK class (now DirectRunner in Apache Beam).`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 2.2 | 2.59 (2.2 + 0.033) | apache beam, dataflow, managed service | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 2 | 2.3 | 1.29 (0.8 + 0.041) | unit test | Deploying and operationalizing the pipelines | CI/CD (Continuous Integration and Continuous Deployment) |
| 3 | 5.4 | 0.9 (0.8 + 0.008) | debug | Monitoring and troubleshooting processes | Troubleshooting error messages, billing issues, and quotas |

**Guide wording, primary objective 2.3 Deploying and operationalizing the pipelines (all considerations):**

1. Job automation and orchestration (e.g., Cloud Composer and Workflows)
2. CI/CD (Continuous Integration and Continuous Deployment)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Pass 1 ranked 2.2 first (Dataflow or Beam terms) and the final 2.3 CI/CD second, from "unit test". What separates them: whether running a pipeline locally is a testing practice (2.3 CI/CD) or SDK knowledge (2.2). DirectPipelineRunner is a retired class name.

### Q386 — PDF p. 357

**Source fact: stem and options** (printed key D):

~~~~text
The Dataflow SDKs have been recently transitioned into which Apache service?

A. Apache Spark
B. Apache Hadoop
C. Apache Kafka
D. Apache Beam
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.2 Building the pipelines
- Primary consideration (`pde-2.2-2`): "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing processing services / Dataflow SDK transition to Apache Beam
- Rationale: "Dataflow SDK transition to Apache Beam. Tests "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)" (2.2 Building the pipelines). Review note: A historical fact about the Dataflow SDK becoming Apache Beam."
- Pass 2 row: `386\|2.2.2\|\|low\|Dataflow SDK transition to Apache Beam`
- Pass 3 row: `386\|confirm\|\|low\|A historical fact about the Dataflow SDK becoming Apache Beam.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 2.2 | 5.51 (4.34 + 0.097) | apache beam, dataflow, hadoop, kafka, spark, streaming | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 2 | 1.3 | 3.29 (2.28 + 0.084) | flexib, open-source, portab | Designing for flexibility and portability | Designing for data and application portability (e.g., multi-cloud and data residency requirements) |
| 3 | 2.1 | 0.7 (0.4 + 0.025) | source | Planning the data pipelines | Defining data sources and sinks |

**Guide wording, primary objective 2.2 Building the pipelines (all considerations):**

1. Data cleansing
2. Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)
3. Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment
4. Data acquisition and import
5. Integrating with new data sources

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a historical fact (the Dataflow SDK became Apache Beam). The alternatives are 2.2 (services, including Apache Beam) and 1.3 (open source and portability; Pass 1 second at 3.29). What separates them: whether the fact is about choosing a service or about portability.

### Q394 — PDF pp. 363–364

**Source fact: stem and options** (printed key D):

~~~~text
Which of the following is not true about Dataflow pipelines?

A. Pipelines are a set of operations
B. Pipelines represent a data processing job
C. Pipelines represent a directed graph of steps
D. Pipelines can share data between instances
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.2 Building the pipelines
- Primary consideration (`pde-2.2-2`): "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing processing services / Properties of Dataflow pipelines
- Rationale: "Properties of Dataflow pipelines. Tests "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)" (2.2 Building the pipelines). Review note: A loosely worded statement about Dataflow pipeline properties."
- Pass 2 row: `394\|2.2.2\|\|low\|Properties of Dataflow pipelines`
- Pass 3 row: `394\|confirm\|\|low\|A loosely worded statement about Dataflow pipeline properties.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 4.3 | 3.86 (3.2 + 0.055) | share, sharing | Sharing data | Defining rules to share data |
| 2 | 2.2 | 1.68 (1.4 + 0.023) | dataflow | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 3 | 5.5 | 1.51 (1.2 + 0.025) | fault toleran | Maintaining awareness of failures and mitigating impact | Designing system for fault tolerance and managing restarts |

**Guide wording, primary objective 2.2 Building the pipelines (all considerations):**

1. Data cleansing
2. Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)
3. Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment
4. Data acquisition and import
5. Integrating with new data sources

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Pass 1 ranked 4.3 first only because of the word "share" in option D, a false keyword signal. The alternatives are 2.2 and 5.5. The statement tests the Beam pipeline model. What separates them is the Beam pipeline-concepts reading (2.2) versus fault tolerance (5.5).

### Q399 — PDF pp. 366–367

**Source fact: stem and options** (printed key A):

~~~~text
When creating a new Cloud Dataproc cluster with the projects.regions.clusters.create operation, these four values are required: project, region, name, and ____.

A. zone
B. node
C. label
D. type
~~~~

**Cursor's mapping:**

- Primary domain: Section 5: Maintaining and automating data workloads
- Primary objective: 5.1 Optimizing resources
- Primary consideration (`pde-5.1-3`): "Deciding between persistent or job-based data clusters (e.g., Dataproc)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Persistent versus job-based clusters / Required parameters for creating a Dataproc cluster
- Rationale: "Required parameters for creating a Dataproc cluster. Tests "Deciding between persistent or job-based data clusters (e.g., Dataproc)" (5.1 Optimizing resources). Review note: Required parameters of a Dataproc API call are a product detail."
- Pass 2 row: `399\|5.1.3\|\|low\|Required parameters for creating a Dataproc cluster`
- Pass 3 row: `399\|confirm\|\|low\|Required parameters of a Dataproc API call are a product detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 3.25 (2.8 + 0.037) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 5.5 | 2.44 (1.6 + 0.07) | high availability, resilien | Maintaining awareness of failures and mitigating impact | Designing system for fault tolerance and managing restarts |
| 3 | 2.2 | 1.56 (1.4 + 0.013) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |

**Guide wording, primary objective 5.1 Optimizing resources (all considerations):**

1. Minimizing costs per required business need for data
2. Ensuring that enough resources are available for business-critical data processes
3. Deciding between persistent or job-based data clusters (e.g., Dataproc)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a Dataproc API parameter detail. 5.1 (persistent or job-based clusters) does not cover API fields. The alternatives are 2.2 (Dataproc as a service) and 5.5. Pass 1's margin was small (0.81).

### Q402 — PDF pp. 368–369

**Source fact: stem and options** (printed key C):

~~~~text
When using Cloud Dataproc clusters, you can access the YARN web interface by configuring a browser to connect through a ____ proxy.

A. HTTPS
B. VPN
C. SOCKS
D. HTTP
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.1 Planning the data pipelines
- Primary consideration (`pde-2.1-3`): "Networking fundamentals"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Networking fundamentals for pipelines / SOCKS proxy to reach the YARN web interface
- Rationale: "SOCKS proxy to reach the YARN web interface. Tests "Networking fundamentals" (2.1 Planning the data pipelines). Review note: SOCKS proxy access to cluster web interfaces is a networking detail."
- Pass 2 row: `402\|2.1.3\|\|low\|SOCKS proxy to reach the YARN web interface`
- Pass 3 row: `402\|confirm\|\|low\|SOCKS proxy access to cluster web interfaces is a networking detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 3.1 (2.8 + 0.025) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 2.1 | 2.27 (1.8 + 0.039) | network, vpn | Planning the data pipelines | Networking fundamentals |
| 3 | 2.2 | 1.45 (1.4 + 0.005) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |

**Guide wording, primary objective 2.1 Planning the data pipelines (all considerations):**

1. Defining data sources and sinks
2. Defining data transformation and orchestration logic
3. Networking fundamentals
4. Data encryption

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Pass 1 ranked 5.1 first on "Dataproc cluster", and 2.1 "Networking fundamentals" second on "VPN". What separates them: whether reaching cluster web interfaces through a SOCKS proxy is networking (2.1), cluster operations (5.1) or access security (1.1).

### Q403 — PDF pp. 369–370

**Source fact: stem and options** (printed key B):

~~~~text
Cloud Dataproc is a managed Apache Hadoop and Apache _____ service.

A. Blaze
B. Spark
C. Fire
D. Ignite
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.2 Building the pipelines
- Primary consideration (`pde-2.2-2`): "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing processing services / Dataproc as managed Hadoop and Spark
- Rationale: "Dataproc as managed Hadoop and Spark. Tests "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)" (2.2 Building the pipelines). Review note: Dataproc runs Hadoop and Spark: a product definition."
- Pass 2 row: `403\|2.2.2\|\|low\|Dataproc as managed Hadoop and Spark`
- Pass 3 row: `403\|confirm\|\|low\|Dataproc runs Hadoop and Spark: a product definition.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 2.2 | 4.94 (4.4 + 0.045) | dataproc, hadoop, managed service, spark | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 2 | 1.3 | 1.18 (0.8 + 0.032) | open-source | Designing for flexibility and portability | Designing for data and application portability (e.g., multi-cloud and data residency requirements) |
| 3 | 4.2 | 0.97 (0.8 + 0.014) | machine learning | Preparing data for AI and ML | Preparing data for feature engineering, training and serving machine learning models (e.g., BigQueryML) |

**Guide wording, primary objective 2.2 Building the pipelines (all considerations):**

1. Data cleansing
2. Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)
3. Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment
4. Data acquisition and import
5. Integrating with new data sources

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a product definition (Dataproc runs Hadoop and Spark). Pass 1 agrees with 2.2 (4.94, margin 3.76). The uncertainty is about relevance, not which objective.

### Q405 — PDF pp. 370–371

**Source fact: stem and options** (printed key B):

~~~~text
Dataproc clusters contain many configuration files. To update these files, you will need to use the --properties option. The format for the option is: file_prefix:property=_____.

A. details
B. value
C. null
D. id
~~~~

**Cursor's mapping:**

- Primary domain: Section 5: Maintaining and automating data workloads
- Primary objective: 5.1 Optimizing resources
- Primary consideration (`pde-5.1-3`): "Deciding between persistent or job-based data clusters (e.g., Dataproc)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Persistent versus job-based clusters / Cluster properties format in Dataproc
- Rationale: "Cluster properties format in Dataproc. Tests "Deciding between persistent or job-based data clusters (e.g., Dataproc)" (5.1 Optimizing resources). Review note: The format of cluster properties is a product detail."
- Pass 2 row: `405\|5.1.3\|\|low\|Cluster properties format in Dataproc`
- Pass 3 row: `405\|confirm\|\|low\|The format of cluster properties is a product detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 2.21 (2.0 + 0.017) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 2.2 | 1.46 (1.4 + 0.005) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 3 | 3.2 | 0.84 (0.8 + 0.003) | struct | Planning for using a data warehouse | Designing the data model |

**Guide wording, primary objective 5.1 Optimizing resources (all considerations):**

1. Minimizing costs per required business need for data
2. Ensuring that enough resources are available for business-critical data processes
3. Deciding between persistent or job-based data clusters (e.g., Dataproc)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a cluster-properties syntax detail. 5.1 is about choosing persistent or job-based clusters, not configuration syntax. 2.2 is the alternative. Pass 1's margin was small (0.75).

### Q407 — PDF p. 372

**Source fact: stem and options** (printed key B):

~~~~text
Cloud Dataproc charges you only for what you really use with _____ billing.

A. month-by-month
B. minute-by-minute
C. week-by-week
D. hour-by-hour
~~~~

**Cursor's mapping:**

- Primary domain: Section 5: Maintaining and automating data workloads
- Primary objective: 5.1 Optimizing resources
- Primary consideration (`pde-5.1-1`): "Minimizing costs per required business need for data"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Minimizing cost for the business need / Dataproc per-minute billing
- Rationale: "Dataproc per-minute billing. Tests "Minimizing costs per required business need for data" (5.1 Optimizing resources). Review note: Per-minute (now per-second) Dataproc billing is a dated pricing detail."
- Pass 2 row: `407\|5.1.1\|\|low\|Dataproc per-minute billing`
- Pass 3 row: `407\|confirm\|\|low\|Per-minute (now per-second) Dataproc billing is a dated pricing detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.4 | 3.47 (3.08 + 0.032) | billing, utilization | Monitoring and troubleshooting processes | Troubleshooting error messages, billing issues, and quotas |
| 2 | 2.2 | 1.54 (1.4 + 0.012) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 3 | 5.1 | 1.07 (0.8 + 0.022) | cost | Optimizing resources | Minimizing costs per required business need for data |

**Guide wording, primary objective 5.1 Optimizing resources (all considerations):**

1. Minimizing costs per required business need for data
2. Ensuring that enough resources are available for business-critical data processes
3. Deciding between persistent or job-based data clusters (e.g., Dataproc)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** Pass 1 ranked 5.4 first because "billing" matches "Troubleshooting error messages, billing issues, and quotas". The final primary is 5.1 "Minimizing costs". What separates them: whether billing granularity is a cost-minimisation fact (5.1) or a billing-troubleshooting one (5.4). The per-minute fact is dated.

### Q408 — PDF pp. 372–373

**Source fact: stem and options** (printed key C):

~~~~text
The YARN ResourceManager and the HDFS NameNode interfaces are available on a Cloud Dataproc cluster ____.

A. application node
B. conditional node
C. master node
D. worker node
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.2 Building the pipelines
- Primary consideration (`pde-2.2-2`): "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing processing services / Where Dataproc web interfaces run
- Rationale: "Where Dataproc web interfaces run. Tests "Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)" (2.2 Building the pipelines). Review note: Where Dataproc web interfaces run is a product detail."
- Pass 2 row: `408\|2.2.2\|\|low\|Where Dataproc web interfaces run`
- Pass 3 row: `408\|confirm\|\|low\|Where Dataproc web interfaces run is a product detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 3.14 (2.8 + 0.028) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 2.2 | 1.51 (1.4 + 0.009) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 3 | 1.3 | 1.07 (0.8 + 0.022) | metadata | Designing for flexibility and portability | Data staging, cataloging, profiling, and discovery (data governance) |

**Guide wording, primary objective 2.2 Building the pipelines (all considerations):**

1. Data cleansing
2. Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka)
3. Transformations: Batch; Streaming (e.g., windowing, late arriving data); Processing logic; AI data enrichment
4. Data acquisition and import
5. Integrating with new data sources

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a Dataproc architecture detail. Pass 1 ranked 5.1 first, and the final 2.2 second. What separates them: product knowledge (2.2) versus cluster operations (5.1).

### Q409 — PDF pp. 373–374

**Source fact: stem and options** (printed key C):

~~~~text
Which of these is NOT a way to customize the software on Dataproc cluster instances?

A. Set initialization actions
B. Modify configuration files using cluster properties
C. Configure the cluster using Cloud Deployment Manager
D. Log into the master node and make changes from there
~~~~

**Cursor's mapping:**

- Primary domain: Section 5: Maintaining and automating data workloads
- Primary objective: 5.1 Optimizing resources
- Primary consideration (`pde-5.1-3`): "Deciding between persistent or job-based data clusters (e.g., Dataproc)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Persistent versus job-based clusters / Customizing software on Dataproc clusters
- Rationale: "Customizing software on Dataproc clusters. Tests "Deciding between persistent or job-based data clusters (e.g., Dataproc)" (5.1 Optimizing resources). Review note: Ways to customise cluster software are a product detail."
- Pass 2 row: `409\|5.1.3\|\|low\|Customizing software on Dataproc clusters`
- Pass 3 row: `409\|confirm\|\|low\|Ways to customise cluster software are a product detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 3.06 (2.8 + 0.022) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 2.2 | 2.31 (2.2 + 0.009) | dataproc, hadoop, spark | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |
| 3 | 5.4 | 1.14 (0.91 + 0.019) | log, troubleshoot | Monitoring and troubleshooting processes | Troubleshooting error messages, billing issues, and quotas |

**Guide wording, primary objective 5.1 Optimizing resources (all considerations):**

1. Minimizing costs per required business need for data
2. Ensuring that enough resources are available for business-critical data processes
3. Deciding between persistent or job-based data clusters (e.g., Dataproc)

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This asks how to customise cluster software. 5.1 covers persistent or job-based cluster choice, so the fit is loose. The alternatives are 2.2 and 5.4. Pass 1's margin was small (0.75).

### Q410 — PDF p. 374

**Source fact: stem and options** (printed key C):

~~~~text
In order to securely transfer web traffic data from your computer's web browser to the Cloud Dataproc cluster you should use a(n) _____.

A. VPN connection
B. Special browser
C. SSH tunnel
D. FTP connection
~~~~

**Cursor's mapping:**

- Primary domain: Section 2: Ingesting and processing the data
- Primary objective: 2.1 Planning the data pipelines
- Primary consideration (`pde-2.1-3`): "Networking fundamentals"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Networking fundamentals for pipelines / SSH tunnel to Dataproc web interfaces
- Rationale: "SSH tunnel to Dataproc web interfaces. Tests "Networking fundamentals" (2.1 Planning the data pipelines). Review note: SSH tunnelling to cluster web interfaces is a networking detail."
- Pass 2 row: `410\|2.1.3\|\|low\|SSH tunnel to Dataproc web interfaces`
- Pass 3 row: `410\|confirm\|\|low\|SSH tunnelling to cluster web interfaces is a networking detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 5.1 | 2.96 (2.8 + 0.013) | dataproc cluster | Optimizing resources | Deciding between persistent or job-based data clusters (e.g., Dataproc) |
| 2 | 1.4 | 1.64 (1.4 + 0.02) | transfer | Designing data migrations | Planning migration and validation to Google Cloud (e.g., BigQuery Data Transfer Service, Database Migration Service, Transfer Appliance, Google Cloud networking, Datastream) |
| 3 | 2.2 | 1.5 (1.4 + 0.008) | dataproc | Building the pipelines | Identifying the services (e.g., Dataflow, Apache Beam, Dataproc, Cloud Data Fusion, BigQuery, Pub/Sub, Apache Spark, Hadoop ecosystem, and Apache Kafka) |

**Guide wording, primary objective 2.1 Planning the data pipelines (all considerations):**

1. Defining data sources and sinks
2. Defining data transformation and orchestration logic
3. Networking fundamentals
4. Data encryption

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This asks how to secure browser access to cluster interfaces (SSH tunnel). Pass 1 ranked 5.1 first, then 1.4, with 2.1 "Networking fundamentals" not in its top three. 1.1 (security) is a plausible alternative. What separates them: whether the point is networking (2.1) or secure access (1.1).

### Q411 — PDF p. 375

**Source fact: stem and options** (printed key A):

~~~~text
All Google Cloud Bigtable client requests go through a front-end server ______ they are sent to a Cloud Bigtable node.

A. before
B. after
C. only if
D. once
~~~~

**Cursor's mapping:**

- Primary domain: Section 3: Storing the data
- Primary objective: 3.1 Selecting storage systems
- Primary consideration (`pde-3.1-2`): "Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing managed storage services / Bigtable request routing through front-end servers
- Rationale: "Bigtable request routing through front-end servers. Tests "Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)" (3.1 Selecting storage systems). Review note: Bigtable request routing through front-end servers is an architecture detail."
- Pass 2 row: `411\|3.1.2\|\|low\|Bigtable request routing through front-end servers`
- Pass 3 row: `411\|confirm\|\|low\|Bigtable request routing through front-end servers is an architecture detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 3.1 | 2.98 (2.8 + 0.015) | bigtable | Selecting storage systems | Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore) |
| 2 | 5.5 | 1.07 (0.8 + 0.023) | high availability | Maintaining awareness of failures and mitigating impact | Designing system for fault tolerance and managing restarts |
| 3 | 5.4 | 0.9 (0.8 + 0.009) | utilization | Monitoring and troubleshooting processes | Monitoring planned usage |

**Guide wording, primary objective 3.1 Selecting storage systems (all considerations):**

1. Analyzing data access patterns
2. Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)
3. Planning for storage costs and performance
4. Lifecycle management of data

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a Bigtable internal-architecture detail. 3.1 is about choosing a storage service, so the fit is loose. Pass 1 agrees with 3.1. The uncertainty is about relevance.

### Q426 — PDF pp. 385–386

**Source fact: stem and options** (printed key B):

~~~~text
What is the HBase Shell for Cloud Bigtable?

A. The HBase shell is a GUI based interface that performs administrative tasks, such as creating and deleting tables.
B. The HBase shell is a command-line tool that performs administrative tasks, such as creating and deleting tables.
C. The HBase shell is a hypervisor based shell that performs administrative tasks, such as creating and deleting new virtualized instances.
D. The HBase shell is a command-line tool that performs only user account management functions to grant access to Cloud Bigtable instances.
~~~~

**Cursor's mapping:**

- Primary domain: Section 3: Storing the data
- Primary objective: 3.1 Selecting storage systems
- Primary consideration (`pde-3.1-2`): "Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)"
- Secondary objectives: none
- Confidence: low (0.45); provenance `manually_verified`; alignment 0.45 (weak)
- Topic / subtopic: Choosing managed storage services / HBase shell for Bigtable administration
- Rationale: "HBase shell for Bigtable administration. Tests "Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)" (3.1 Selecting storage systems). Review note: The HBase shell for Bigtable administration is a tooling detail."
- Pass 2 row: `426\|3.1.2\|\|low\|HBase shell for Bigtable administration`
- Pass 3 row: `426\|confirm\|\|low\|The HBase shell for Bigtable administration is a tooling detail.`

**Pass 1 algorithmic candidates (top 3), with the exact guide wording of each candidate's top consideration:**

| Rank | Objective | Score (keyword + TF-IDF) | Matched terms | Guide objective | Top consideration (guide wording) |
|---|---|---|---|---|---|
| 1 | 3.1 | 3.56 (3.4 + 0.013) | bigtable | Selecting storage systems | Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore) |
| 2 | 3.2 | 1.34 (1.2 + 0.012) | schema, struct | Planning for using a data warehouse | Designing the data model |
| 3 | 1.1 | 0.21 (0.0 + 0.017) | — | Designing for security and compliance | (no keyword matched a consideration; TF-IDF only) |

**Guide wording, primary objective 3.1 Selecting storage systems (all considerations):**

1. Analyzing data access patterns
2. Choosing managed services (e.g., BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore, Memorystore)
3. Planning for storage costs and performance
4. Lifecycle management of data

**Unresolved: why the mapping is uncertain, and what would distinguish the alternatives:** This is a Bigtable tooling detail (the HBase shell). Pass 1 agrees with 3.1, with 3.2 second on schema terms. The uncertainty is about relevance, not which objective.

## Part C — The 38 duplicate candidate pairs

Thresholds (`pde_duplicate_candidates.json`): stem ratio ≥ 88, option similarity ≥ 80, cosine ≥ 0.85. Every pair has `decision` pending. All 76 records are kept as separate questions. `pde_bank.json` → `duplicate_pairs` is identical to the normalized file. Every pair has four options on each side. Merging is not recommended for any pair here. Each needs a human to read both full questions, including explanations, which differ between copies even when stems match.

### C.1 Exact pairs (21)

| Pair | Score | Stem ratio | Option similarity | Cosine | Keys (printed) | First's key in second's letters | Option order differs? | Keys agree? |
|---|---|---|---|---|---|---|---|---|
| Q320 / Q444 | 100.0 | 100.0 | 100.0 | 0.972 | B, D / A | A, C | yes | **NO — conflict** |
| Q321 / Q432 | 100.0 | 100.0 | 100.0 | 0.986 | B / D | D | yes | yes |
| Q322 / Q428 | 100.0 | 100.0 | 100.0 | 0.978 | B / A | A | yes | yes |
| Q325 / Q437 | 100.0 | 100.0 | 100.0 | 0.987 | A / D | D | yes | yes |
| Q326 / Q440 | 100.0 | 100.0 | 100.0 | 0.956 | A / C | C | yes | yes |
| Q327 / Q429 | 100.0 | 100.0 | 100.0 | 0.98 | C / B | B | yes | yes |
| Q328 / Q438 | 100.0 | 100.0 | 100.0 | 0.984 | A / B | D | yes | **NO — conflict** |
| Q332 / Q448 | 100.0 | 100.0 | 100.0 | 0.982 | D / B | B | yes | yes |
| Q333 / Q430 | 100.0 | 100.0 | 100.0 | 0.983 | D / D | D | yes | yes |
| Q334 / Q439 | 100.0 | 100.0 | 100.0 | 0.983 | D / B | B | yes | yes |
| Q337 / Q443 | 100.0 | 100.0 | 100.0 | 0.969 | A / D | D | yes | yes |
| Q338 / Q449 | 100.0 | 100.0 | 100.0 | 1.0 | C / C | A | yes | **NO — conflict** |
| Q340 / Q442 | 100.0 | 100.0 | 100.0 | 0.98 | B / C | A | yes | **NO — conflict** |
| Q340 / Q454 | 100.0 | 100.0 | 100.0 | 0.987 | B / B | A | yes | **NO — conflict** |
| Q342 / Q453 | 100.0 | 100.0 | 100.0 | 0.989 | D / A | D | yes | **NO — conflict** |
| Q342 / Q455 | 100.0 | 100.0 | 100.0 | 0.989 | D / A | D | yes | **NO — conflict** |
| Q346 / Q441 | 100.0 | 100.0 | 100.0 | 0.968 | B / D | D | yes | yes |
| Q348 / Q433 | 100.0 | 100.0 | 100.0 | 0.981 | C / D | D | yes | yes |
| Q349 / Q451 | 100.0 | 100.0 | 100.0 | 1.0 | D / D | D | no | yes |
| Q442 / Q454 | 100.0 | 100.0 | 100.0 | 0.986 | C / B | B | yes | yes |
| Q453 / Q455 | 100.0 | 100.0 | 100.0 | 1.0 | A / A | A | no | yes |

#### Q320 (PDF p. 302) / Q444 (PDF pp. 405–406) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q320 stem:

~~~~text
Your company uses Looker Studio connected to BigQuery for reporting. Users are experiencing slow dashboard load times due to complex queries on a large table. The queries involve aggregations and filtering on several columns. You need to optimize query performance to decrease the dashboard load times. What should you do?
~~~~

Q444 stem:

~~~~text
Your company uses Looker Studio connected to BigQuery for reporting. Users are experiencing slow dashboard load times due to complex queries on a large table. The queries involve aggregations and filtering on several columns. You need to optimize query performance to decrease the dashboard load times.
What should you do?
~~~~

| Q320 option | Q320 text | Matching Q444 option | Text similarity | Q444 text (shown if not identical) |
|---|---|---|---|---|
| A | Configure Looker Studio to use a shorter data refresh interval to ensure fresh data is always displayed. | B | 1.0 |  |
| B | Create a materialized view in BigQuery that pre-calculates the aggregations and filters used in the Looker Studio dashboards. | A | 1.0 |  |
| C | Implement row-level security in BigQuery to restrict data access and reduce the amount of data processed by the queries. | D | 1.0 |  |
| D | Use BigQuery BI Engine to accelerate query performance by caching frequently accessed data. | C | 1.0 |  |

Printed keys: Q320 B, D (p. 302); Q444 A (p. 405). Q320's key in Q444's letters: A, C.

#### Q321 (PDF pp. 303–304) / Q432 (PDF pp. 390–392) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q321 stem:

~~~~text
Your company has data assets across multiple Cloud Storage buckets and BigQuery datasets containing raw and processed data. The requirement is to establish a unified data governance framework that allows for centralized metadata discovery, data quality monitoring, and consistent security policy application across these various data stores without physically moving or duplicating the data. You need to implement a solution to achieve this federated governance. What should you do?
~~~~

Q432 stem:

~~~~text
Your company has data assets across multiple Cloud Storage buckets and BigQuery datasets containing raw and processed data. The requirement is to establish a unified data governance framework that allows for centralized metadata discovery, data quality monitoring, and consistent security policy application across these various data stores without physically moving or duplicating the data. You need to implement a solution to achieve this federated governance.
What should you do?
~~~~

| Q321 option | Q321 text | Matching Q432 option | Text similarity | Q432 text (shown if not identical) |
|---|---|---|---|---|
| A | 1. Export metadata out of Dataplex Universal Catalog by running a metadata export job. 2. Implement Dataproc Metastore to manage table schemas and Apache Hive metastore for metadata discovery. 3. Manage security using a combination of BigQuery row-level security and Cloud Storage policies. | B | 1.0 |  |
| B | 1. Use Dataplex to organize the BigQuery datasets and Cloud Storage buckets into lakes and zones. 2. Use Dataplex for automated metadata discovery, centralized security policy management, data profiling, and data quality tasks. | D | 1.0 |  |
| C | 1. Deploy a centralized Cloud SQL database to store metadata extracted from BigQuery and Cloud Storage using custom scripts. 2. Integrate the database with Looker Studio for data discovery and visualization. 3. Implement a custom policy engine using Cloud Run functions triggered by changes in IAM policies to enforce consistent security across projects. | A | 1.0 |  |
| D | 1. Create a Looker Studio dashboard on BigQuery INFORMATION_SCHEMA views to visualize and monitor data quality. 2. Manage security using IAM policies at the project level, supplemented by BigQuery authorized views for granular access control. | C | 1.0 |  |

Printed keys: Q321 B (p. 303); Q432 D (p. 391). Q321's key in Q432's letters: D.

#### Q322 (PDF pp. 304–305) / Q428 (PDF pp. 386–387) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q322 stem:

~~~~text
Your company is planning to migrate a large on-premises data warehouse to BigQuery. The data is currently stored in a proprietary, vendor-specific format. You need to perform a batch migration of this data to BigQuery. What should you do?
~~~~

Q428 stem:

~~~~text
Your company is planning to migrate a large on-premises data warehouse to BigQuery. The data is currently stored in a proprietary, vendor-specific format. You need to perform a batch migration of this data to BigQuery.
What should you do?
~~~~

| Q322 option | Q322 text | Matching Q428 option | Text similarity | Q428 text (shown if not identical) |
|---|---|---|---|---|
| A | Use the bq command-line tool to load the data directly from the on-premises data warehouse. | D | 1.0 |  |
| B | Export the data to CSV files, upload the files to Cloud Storage, then load the files into BigQuery. | A | 1.0 |  |
| C | Use the BigQuery Data Transfer Service. | C | 1.0 |  |
| D | Use Datastream to replicate the data in real time. | B | 1.0 |  |

Printed keys: Q322 B (p. 304); Q428 A (p. 386). Q322's key in Q428's letters: A.

#### Q325 (PDF pp. 307–308) / Q437 (PDF pp. 396–398) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q325 stem:

~~~~text
Your large e-commerce company uses BigQuery for its data warehousing needs. They have two primary types of workloads:
•Analyst dashboards: Interactive queries run by business analysts throughout the day, requiring low latency for real-time insights.
•ETL jobs: Large, complex batch queries that load and transform data overnight. These jobs are cost-sensitive and can tolerate longer execution times, and they do not have the same performance requirements as the dashboards. Analysts are reporting inconsistent performance of their dashboards, particularly during peak business hours. You need to ensure reliable performance for both workload types while optimizing costs. What should you do?
~~~~

Q437 stem:

~~~~text
Your large e-commerce company uses BigQuery for its data warehousing needs. They have two primary types of workloads:
Analyst dashboards: Interactive queries run by business analysts throughout the day, requiring low latency for real-time insights.
ETL jobs: Large, complex batch queries that load and transform data overnight. These jobs are cost-sensitive and can tolerate longer execution times, and they do not have the same performance requirements as the dashboards.
Analysts are reporting inconsistent performance of their dashboards, particularly during peak business hours. You need to ensure reliable performance for both workload types while optimizing costs.
What should you do?
~~~~

| Q325 option | Q325 text | Matching Q437 option | Text similarity | Q437 text (shown if not identical) |
|---|---|---|---|---|
| A | Use BigQuery editions to create an autoscaling reservation with dedicated slots for analyst dashboards, while running ETL jobs with a separate reservation or using the on-demand billing model. | D | 1.0 |  |
| B | Implement a custom autoscaling solution using Cloud Run functions to dynamically adjust available BigQuery slots based on time of day. | B | 1.0 |  |
| C | Migrate all ETL jobs to Cloud SQL to reduce BigQuery's workload. | C | 1.0 |  |
| D | Run all analyst dashboard queries as interactive queries and configure ETL jobs to run as batch queries. | A | 1.0 |  |

Printed keys: Q325 A (p. 307); Q437 D (p. 396). Q325's key in Q437's letters: D.

#### Q326 (PDF p. 308) / Q440 (PDF pp. 400–401) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q326 stem:

~~~~text
Your team runs a complex analytical query daily that processes terabytes of data. Recently, after running for 20 minutes, the query fails with a "Resources exceeded" error. You need to resolve this issue. What should you do?
~~~~

Q440 stem:

~~~~text
Your team runs a complex analytical query daily that processes terabytes of data. Recently, after running for 20 minutes, the query fails with a "Resources exceeded" error. You need to resolve this issue.
What should you do?
~~~~

| Q326 option | Q326 text | Matching Q440 option | Text similarity | Q440 text (shown if not identical) |
|---|---|---|---|---|
| A | Move from BigQuery on-demand to slot reservations. | C | 1.0 |  |
| B | Analyze the SQL syntax for errors. | D | 1.0 |  |
| C | Increase the maximum table size limit. | B | 1.0 |  |
| D | Increase your project's BigQuery API request quota. | A | 1.0 |  |

Printed keys: Q326 A (p. 308); Q440 C (p. 400). Q326's key in Q440's letters: C.

#### Q327 (PDF p. 309) / Q429 (PDF pp. 387–388) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q327 stem:

~~~~text
Your company wants to implement a Retrieval-Augmented Generation (RAG) system to allow employees to query an extensive knowledge base of internal documents, such as policy manuals and project reports. You need to prepare this unstructured text for embedding to be used in the RAG system. What should you do to ensure the system can retrieve the most relevant information?
~~~~

Q429 stem:

~~~~text
Your company wants to implement a Retrieval-Augmented Generation (RAG) system to allow employees to query an extensive knowledge base of internal documents, such as policy manuals and project reports. You need to prepare this unstructured text for embedding to be used in the RAG system.
What should you do to ensure the system can retrieve the most relevant information?
~~~~

| Q327 option | Q327 text | Matching Q429 option | Text similarity | Q429 text (shown if not identical) |
|---|---|---|---|---|
| A | Use Cloud Data Loss Prevention (Cloud DLP) to scan and redact sensitive information within the documents before processing. | C | 1.0 |  |
| B | Store the documents as compressed files in a traditional relational database to enable more efficient storage and retrieval. | A | 1.0 |  |
| C | Convert the unstructured documents into high-dimensional numerical vectors that capture the semantic meaning and relationships of the text. | B | 1.0 |  |
| D | Index each word from the documents into a search engine to enable keyword-based search. | D | 1.0 |  |

Printed keys: Q327 C (p. 309); Q429 B (p. 387). Q327's key in Q429's letters: B.

#### Q328 (PDF pp. 309–310) / Q438 (PDF pp. 398–399) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q328 stem:

~~~~text
You need to load a dataset with multiple terabytes of clickstream data into BigQuery. The data arrives each day as compressed JSON files in a Cloud Storage bucket. You need a low-cost, programmatic, and scalable solution to load the data into BigQuery. What should you do?
~~~~

Q438 stem:

~~~~text
You need to load a dataset with multiple terabytes of clickstream data into BigQuery. The data arrives each day as compressed JSON files in a Cloud Storage bucket. You need a low-cost, programmatic, and scalable solution to load the data into BigQuery.
What should you do?
~~~~

| Q328 option | Q328 text | Matching Q438 option | Text similarity | Q438 text (shown if not identical) |
|---|---|---|---|---|
| A | Create an external table in BigQuery pointing to the Cloud Storage bucket and run the INSERT INTO ... SELECT * FROM external_table command. | D | 1.0 |  |
| B | Use the BigQuery Data Transfer Service from Cloud Storage. | B | 1.0 |  |
| C | Create a Cloud Run function to run a Python script to read and parse each JSON file, and use the BigQuery streaming insert API. | A | 1.0 |  |
| D | Use Cloud Data Fusion to create a pipeline to load the JSON files into BigQuery. | C | 1.0 |  |

Printed keys: Q328 A (p. 310); Q438 B (p. 398). Q328's key in Q438's letters: D.

#### Q332 (PDF pp. 313–314) / Q448 (PDF pp. 409–410) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q332 stem:

~~~~text
You are designing BigQuery tables for large volumes of clickstream event data. Your data analyst team will most frequently query by specific event date ranges and filter by the user ID UUID. You want to optimize table structure for query cost and performance. What should you do?
~~~~

Q448 stem:

~~~~text
You are designing BigQuery tables for large volumes of clickstream event data. Your data analyst team will most frequently query by specific event date ranges and filter by the user ID UUID. You want to optimize table structure for query cost and performance. What should you do?
~~~~

| Q332 option | Q332 text | Matching Q448 option | Text similarity | Q448 text (shown if not identical) |
|---|---|---|---|---|
| A | Partition the table by the user ID column and cluster the table by the event date column. | D | 1.0 |  |
| B | Create an ingestion-time partitioned table and cluster it by the user ID column. | C | 1.0 |  |
| C | Cluster the table by both the event date and the user ID columns. | A | 1.0 |  |
| D | Partition the table by the event date column and cluster the table by user ID column. | B | 1.0 |  |

Printed keys: Q332 D (p. 313); Q448 B (p. 409). Q332's key in Q448's letters: B.

#### Q333 (PDF pp. 314–315) / Q430 (PDF pp. 388–389) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q333 stem:

~~~~text
You are building a Dataflow pipeline to ingest customer feedback. Before loading to your data warehouse, you must validate email addresses and enrich unstructured comment strings with a generative AI sentiment classification. Invalid records need to be routed for manual review. How should you implement this pipeline?
~~~~

Q430 stem:

~~~~text
You are building a Dataflow pipeline to ingest customer feedback. Before loading to your data warehouse, you must validate email addresses and enrich unstructured comment strings with a generative AI sentiment classification. Invalid records need to be routed for manual review.
How should you implement this pipeline?
~~~~

| Q333 option | Q333 text | Matching Q430 option | Text similarity | Q430 text (shown if not identical) |
|---|---|---|---|---|
| A | Configure the data source system to pre-validate data before sending it to Dataflow and use the BigQuery ML.GENERATE_TEXT command to assign a sentiment score. | B | 1.0 |  |
| B | Use Dataflow to load all data into BigQuery and execute a SQL MERGE statement to flag invalid records and BigQuery ML to assign sentiment scores. | A | 1.0 |  |
| C | After the Dataflow load completes, execute a Cloud Run function to scan for invalid entries and call Vertex AI to assign sentiment scores. | C | 1.0 |  |
| D | Apply a ParDo transform in Dataflow to validate each element, use a RunInference transform to assign sentiment scores, and use side outputs to route valid/invalid records. | D | 1.0 |  |

Printed keys: Q333 D (p. 314); Q430 D (p. 389). Q333's key in Q430's letters: D.

#### Q334 (PDF p. 315) / Q439 (PDF pp. 399–400) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q334 stem:

~~~~text
You need to orchestrate a pipeline with several Google Cloud services: a batch Dataflow job, then a BigQuery query job followed by a Vertex AI batch prediction. The logic is sequential. You want a lightweight, serverless orchestration solution with minimal operational overhead. What service should you use?
~~~~

Q439 stem:

~~~~text
You need to orchestrate a pipeline with several Google Cloud services: a batch Dataflow job, then a BigQuery query job followed by a Vertex AI batch prediction. The logic is sequential. You want a lightweight, serverless orchestration solution with minimal operational overhead.
What service should you use?
~~~~

| Q334 option | Q334 text | Matching Q439 option | Text similarity | Q439 text (shown if not identical) |
|---|---|---|---|---|
| A | Select Cloud Composer. | D | 1.0 |  |
| B | Select Compute Engine with cron. | C | 1.0 |  |
| C | Select Dataproc with Apache Oozie. | A | 1.0 |  |
| D | Select Cloud Workflows. | B | 1.0 |  |

Printed keys: Q334 D (p. 315); Q439 B (p. 399). Q334's key in Q439's letters: B.

#### Q337 (PDF pp. 317–318) / Q443 (PDF pp. 404–405) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q337 stem:

~~~~text
Your team has created several BigQuery curated datasets containing anonymized industry benchmark data. You want to make these datasets easily discoverable and accessible for querying by external partner companies within their own Google Cloud projects. You need a secure and scalable solution. What should you do?
~~~~

Q443 stem:

~~~~text
Your team has created several BigQuery curated datasets containing anonymized industry benchmark data. You want to make these datasets easily discoverable and accessible for querying by external partner companies within their own Google Cloud projects. You need a secure and scalable solution.
What should you do?
~~~~

| Q337 option | Q337 text | Matching Q443 option | Text similarity | Q443 text (shown if not identical) |
|---|---|---|---|---|
| A | Publish the datasets as listings within BigQuery sharing (Analytics Hub). | D | 1.0 |  |
| B | Export the datasets to partner-specific Cloud Storage buckets. | B | 1.0 |  |
| C | Create authorized views for each dataset and grant access to each partner. | C | 1.0 |  |
| D | Grant the roles/bigquery.dataViewer IAM role to the partner group email addresses on the datasets. | A | 1.0 |  |

Printed keys: Q337 A (p. 318); Q443 D (p. 404). Q337's key in Q443's letters: D.

#### Q338 (PDF p. 319) / Q449 (PDF pp. 410–411) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q338 stem:

~~~~text
Your organization stores highly personal data in BigQuery and needs to comply with strict data privacy regulations. You need to ensure that sensitive data values are rendered unreadable whenever an employee leaves the organization. What should you do?
~~~~

Q449 stem:

~~~~text
Your organization stores highly personal data in BigQuery and needs to comply with strict data privacy regulations. You need to ensure that sensitive data values are rendered unreadable whenever an employee leaves the organization. What should you do?
~~~~

| Q338 option | Q338 text | Matching Q449 option | Text similarity | Q449 text (shown if not identical) |
|---|---|---|---|---|
| A | Use column-level access controls with policy tags and revoke viewer permissions when employees leave the organization. | B | 1.0 |  |
| B | Use dynamic data masking and revoke viewer permissions when employees leave the organization. | D | 1.0 |  |
| C | Use customer-managed encryption keys (CMEK) and delete keys when employees leave the organization. | A | 1.0 |  |
| D | Use AEAD functions and delete keys when employees leave the organization. | C | 1.0 |  |

Printed keys: Q338 C (p. 319); Q449 C (p. 410). Q338's key in Q449's letters: A.

#### Q340 (PDF pp. 320–321) / Q442 (PDF pp. 403–404) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q340 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?
~~~~

Q442 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum.
What should you do?
~~~~

| Q340 option | Q340 text | Matching Q442 option | Text similarity | Q442 text (shown if not identical) |
|---|---|---|---|---|
| A | Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1. | D | 1.0 |  |
| B | Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1. | A | 1.0 |  |
| C | Configure BigQuery cross-region dataset replication from us-central1 to us-east1. | C | 1.0 |  |
| D | Take daily BigQuery table snapshots in us-central1. | B | 1.0 |  |

Printed keys: Q340 B (p. 321); Q442 C (p. 403). Q340's key in Q442's letters: A.

#### Q340 (PDF pp. 320–321) / Q454 (PDF pp. 416–417) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q340 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?
~~~~

Q454 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?
~~~~

| Q340 option | Q340 text | Matching Q454 option | Text similarity | Q454 text (shown if not identical) |
|---|---|---|---|---|
| A | Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1. | D | 1.0 |  |
| B | Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1. | A | 1.0 |  |
| C | Configure BigQuery cross-region dataset replication from us-central1 to us-east1. | B | 1.0 |  |
| D | Take daily BigQuery table snapshots in us-central1. | C | 1.0 |  |

Printed keys: Q340 B (p. 321); Q454 B (p. 416). Q340's key in Q454's letters: A.

#### Q342 (PDF pp. 322–323) / Q453 (PDF pp. 414–416) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q342 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

Q453 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

| Q342 option | Q342 text | Matching Q453 option | Text similarity | Q453 text (shown if not identical) |
|---|---|---|---|---|
| A | Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving. | B | 1.0 |  |
| B | Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery. | C | 1.0 |  |
| C | Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations. | A | 1.0 |  |
| D | Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving. | D | 1.0 |  |

Printed keys: Q342 D (p. 323); Q453 A (p. 415). Q342's key in Q453's letters: D.

#### Q342 (PDF pp. 322–323) / Q455 (PDF pp. 417–418) — conflicting keys

Stored reason: "Identical normalized stem and option set; keyed answers differ. Kept as separate questions pending review."

Q342 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

Q455 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

| Q342 option | Q342 text | Matching Q455 option | Text similarity | Q455 text (shown if not identical) |
|---|---|---|---|---|
| A | Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving. | B | 1.0 |  |
| B | Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery. | C | 1.0 |  |
| C | Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations. | A | 1.0 |  |
| D | Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving. | D | 1.0 |  |

Printed keys: Q342 D (p. 323); Q455 A (p. 417). Q342's key in Q455's letters: D.

#### Q346 (PDF pp. 326–327) / Q441 (PDF pp. 401–403) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q346 stem:

~~~~text
Your retail company is concerned about their BigQuery analytics spend. The company runs several queries that require the use of the same aggregation for the store ID and real-time sales volume. You need to implement the optimal solution that minimizes analytics spend and returns faster results. What should you do?
~~~~

Q441 stem:

~~~~text
Your retail company is concerned about their BigQuery analytics spend. The company runs several queries that require the use of the same aggregation for the store ID and real-time sales volume. You need to implement the optimal solution that minimizes analytics spend and returns faster results. What should you do?
~~~~

| Q346 option | Q346 text | Matching Q441 option | Text similarity | Q441 text (shown if not identical) |
|---|---|---|---|---|
| A | Create a new table from a CSV file with the repeated aggregation for the other queries to reference for faster processing. | B | 1.0 |  |
| B | Create a materialized view to minimize repetitive computations. | D | 1.0 |  |
| C | Use join acceleration with primary and foreign keys to increase query joining to live data. | C | 1.0 |  |
| D | Leverage partitioning to minimize the number of bytes read. | A | 1.0 |  |

Printed keys: Q346 B (p. 326); Q441 D (p. 401). Q346's key in Q441's letters: D.

#### Q348 (PDF p. 328) / Q433 (PDF pp. 392–393) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q348 stem:

~~~~text
You are designing a data lake on Google Cloud to store vast amounts of customer interaction data from various sources, such as websites, mobile apps, and social media. You need to ensure that this data, which arrives in different formats, is consistently cataloged and easy for data analysts to discover and use. You also want to perform basic data quality checks and transformations before the data is consumed by downstream applications. You need an automated and managed data governance solution. What should you do?
~~~~

Q433 stem:

~~~~text
You are designing a data lake on Google Cloud to store vast amounts of customer interaction data from various sources, such as websites, mobile apps, and social media. You need to ensure that this data, which arrives in different formats, is consistently cataloged and easy for data analysts to discover and use. You also want to perform basic data quality checks and transformations before the data is consumed by downstream applications. You need an automated and managed data governance solution.
What should you do?
~~~~

| Q348 option | Q348 text | Matching Q433 option | Text similarity | Q433 text (shown if not identical) |
|---|---|---|---|---|
| A | Use Cloud Storage as the central repository. Use Vertex AI to classify and process the data and perform data quality checks. | B | 1.0 |  |
| B | Stream all the data directly into BigQuery, where it is automatically cataloged and governed. | A | 1.0 |  |
| C | Use Cloud Storage and BigQuery as repositories. Use Dataplex Universal Catalog for metadata discovery, data quality checks, and transformations. | D | 1.0 |  |
| D | Use Cloud Storage as the central repository. Use a Cloud Run function to catalog, transform the data, and perform data quality checks. | C | 1.0 |  |

Printed keys: Q348 C (p. 328); Q433 D (p. 392). Q348's key in Q433's letters: D.

#### Q349 (PDF pp. 329–330) / Q451 (PDF pp. 412–413) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q349 stem:

~~~~text
You are using Dataflow to build a streaming data pipeline to analyze user website click activity from Pub/Sub. You need to calculate the number of clicks for each user site visit. A site visit is defined as a period of activity followed by 30 minutes of inactivity for a specific user. What should you do?
~~~~

Q451 stem:

~~~~text
You are using Dataflow to build a streaming data pipeline to analyze user website click activity from Pub/Sub. You need to calculate the number of clicks for each user site visit. A site visit is defined as a period of activity followed by 30 minutes of inactivity for a specific user. What should you do?
~~~~

| Q349 option | Q349 text | Matching Q451 option | Text similarity | Q451 text (shown if not identical) |
|---|---|---|---|---|
| A | Use tumbling windows with a 30-minute window. | A | 1.0 |  |
| B | Use hopping windows with a 30-minute window, and a 1-minute period. | B | 1.0 |  |
| C | Use hopping windows with a 30-minute window, and a 30-minute period. | C | 1.0 |  |
| D | Use session windows with a 30-minute gap duration. | D | 1.0 |  |

Printed keys: Q349 D (p. 329); Q451 D (p. 412). Q349's key in Q451's letters: D.

#### Q442 (PDF pp. 403–404) / Q454 (PDF pp. 416–417) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q442 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum.
What should you do?
~~~~

Q454 stem:

~~~~text
Your company stores vital operational sales data in a BigQuery dataset in us-central1. Your company requires a disaster recovery plan to restore this data to us-east1 with a recovery point objective (RPO) of 24 hours and a recovery time objective (RTO) of 4 hours if us-central1 experiences an outage. You need to implement the disaster recovery plan while keeping costs and complexity to a minimum. What should you do?
~~~~

| Q442 option | Q442 text | Matching Q454 option | Text similarity | Q454 text (shown if not identical) |
|---|---|---|---|---|
| A | Manually export data to a CSV file in a multi-regional Cloud Storage bucket daily and use bq load to restore to us-east1. | A | 1.0 |  |
| B | Take daily BigQuery table snapshots in us-central1. | C | 1.0 |  |
| C | Configure BigQuery cross-region dataset replication from us-central1 to us-east1. | B | 1.0 |  |
| D | Set up continuous queries and Pub/Sub to stream data changes from BigQuery tables in us-central1 to us-east1. | D | 1.0 |  |

Printed keys: Q442 C (p. 403); Q454 B (p. 416). Q442's key in Q454's letters: B.

#### Q453 (PDF pp. 414–416) / Q455 (PDF pp. 417–418) — keys agree

Stored reason: "Identical normalized stem and option set. Kept as separate questions pending review."

Q453 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

Q455 stem:

~~~~text
You are developing a fraud detection model using BigQuery ML. You have a raw transaction dataset and need to create new features such as the average_transaction_amount_last_24_hours and time_since_last_transaction. These features require aggregation and time-window calculations on the existing data. The goal is to ensure that these features are consistently applied during both model training and prediction without manual intervention. You need to prepare these features efficiently for your model. What should you do?
~~~~

| Q453 option | Q453 text | Matching Q455 option | Text similarity | Q455 text (shown if not identical) |
|---|---|---|---|---|
| A | Use the TRANSFORM clause within the CREATE MODEL statement, leveraging SQL functions for aggregations and time-based calculations. | A | 1.0 |  |
| B | Implement a Cloud Run function that triggers on new transactions, calculates the features, and inserts them into a feature store before model serving. | B | 1.0 |  |
| C | Export the BigQuery data to Cloud Storage, perform feature engineering using a custom Python script in a Dataflow job, and then re-import the engineered features into BigQuery. | C | 1.0 |  |
| D | Create a separate BigQuery table containing pre-computed features using complex SQL queries and join this table with the raw data during model training and serving. | D | 1.0 |  |

Printed keys: Q453 A (p. 415); Q455 A (p. 417). Q453's key in Q455's letters: A.

### C.2 Fuzzy pairs (17)

| Pair | Score | Stem ratio | Option similarity | Cosine | Keys (printed) | First's key in second's letters | Option order differs? | Keys agree? |
|---|---|---|---|---|---|---|---|---|
| Q120 / Q464 | 96.6 | 93.2 | 100.0 | 0.964 | B / A | A | yes | yes |
| Q166 / Q209 | 95.1 | 90.2 | 100.0 | 0.92 | B / B | B | yes | yes |
| Q211 / Q318 | 99.4 | 98.8 | 100.0 | 0.977 | A / A | A | no | yes |
| Q215 / Q458 | 98.8 | 99.5 | 98.1 | 0.945 | C / A | A | yes | yes |
| Q220 / Q467 | 99.6 | 99.2 | 100.0 | 0.992 | B / B | B | yes | yes |
| Q222 / Q463 | 99.9 | 99.7 | 100.0 | 0.986 | D / B | B | yes | yes |
| Q232 / Q462 | 99.4 | 99.4 | 99.3 | 0.946 | A / C | C | yes | yes |
| Q237 / Q461 | 99.7 | 99.4 | 100.0 | 0.984 | C / D | D | yes | yes |
| Q245 / Q460 | 99.6 | 99.1 | 100.0 | 0.944 | C / C | D | yes | **NO — conflict** |
| Q246 / Q459 | 99.8 | 99.7 | 100.0 | 0.977 | B / A | A | yes | yes |
| Q249 / Q457 | 99.7 | 99.5 | 100.0 | 0.999 | A / A | A | no | yes |
| Q285 / Q465 | 99.7 | 99.5 | 100.0 | 0.992 | D / D | D | no | yes |
| Q304 / Q466 | 99.9 | 99.8 | 100.0 | 0.997 | A / B | B | yes | yes |
| Q306 / Q319 | 88.6 | 77.2 | 100.0 | 0.908 | A / C | C | yes | yes |
| Q331 / Q447 | 99.8 | 99.5 | 100.0 | 0.996 | C / D | D | yes | yes |
| Q335 / Q468 | 99.9 | 99.8 | 100.0 | 0.982 | B / D | D | yes | yes |
| Q339 / Q469 | 99.5 | 99.3 | 99.8 | 0.932 | D / D | D | yes | yes |

#### Q120 (PDF pp. 119–120) / Q464 (PDF pp. 424–425) — keys agree

Stored reason: "Similar stem (93) and options (100), cosine 0.96. Kept as separate questions pending review."

Q120 stem:

~~~~text
You are operating a Cloud Dataflow streaming pipeline. The pipeline aggregates events from a Cloud Pub/Sub subscription source, within a window, and sinks the resulting aggregation to a Cloud Storage bucket. The source has consistent throughput. You want to monitor an alert on behavior of the pipeline with Cloud
Stackdriver to ensure that it is processing data. Which Stackdriver alerts should you create?
~~~~

Q464 stem:

~~~~text
You are operating a Dataflow streaming pipeline. The pipeline aggregates events from a Pub/Sub subscription source, within a window, and sinks the resulting aggregation to a Cloud Storage bucket. The source has consistent throughput. You want to monitor and alert on behavior of the pipeline with Cloud Monitoring to ensure that it is processing data. What alerts should you create?
~~~~

| Q120 option | Q120 text | Matching Q464 option | Text similarity | Q464 text (shown if not identical) |
|---|---|---|---|---|
| A | An alert based on a decrease of subscription/num_undelivered_messages for the source and a rate of change increase of instance/storage/used_bytes for the destination | B | 1.0 |  |
| B | An alert based on an increase of subscription/num_undelivered_messages for the source and a rate of change decrease of instance/storage/used_bytes for the destination | A | 1.0 |  |
| C | An alert based on a decrease of instance/storage/used_bytes for the source and a rate of change increase of subscription/num_undelivered_messages for the destination | D | 1.0 |  |
| D | An alert based on an increase of instance/storage/used_bytes for the source and a rate of change decrease of subscription/num_undelivered_messages for the destination | C | 1.0 |  |

Printed keys: Q120 B (p. 119); Q464 A (p. 425). Q120's key in Q464's letters: A.

#### Q166 (PDF pp. 160–161) / Q209 (PDF pp. 199–201) — keys agree

Stored reason: "Similar stem (90) and options (100), cosine 0.92. Kept as separate questions pending review."

Q166 stem:

~~~~text
A shipping company has live package-tracking data that is sent to an Apache Kafka stream in real time. This is then loaded into BigQuery. Analysts in your company want to query the tracking data in BigQuery to analyze geospatial trends in the lifecycle of a package. The table was originally created with ingest-date partitioning. Over time, the query processing time has increased. You need to implement a change that would improve query performance in BigQuery. What should you do?
~~~~

Q209 stem:

~~~~text
A shipping company has live package-tracking data that is sent to an Apache Kafka stream in real time. This is then loaded into BigQuery. Analysts in your company want to query the tracking data in BigQuery to analyze geospatial trends in the lifecycle of a package. The table was originally created with ingest-date partitioning. Over time, the query processing time has increased. You need to copy all the data to a new clustered table. What should you do?
~~~~

| Q166 option | Q166 text | Matching Q209 option | Text similarity | Q209 text (shown if not identical) |
|---|---|---|---|---|
| A | Implement clustering in BigQuery on the ingest date column. | C | 1.0 |  |
| B | Implement clustering in BigQuery on the package-tracking ID column. | B | 1.0 |  |
| C | Tier older data onto Cloud Storage files and create a BigQuery table using Cloud Storage as an external data source. | D | 1.0 |  |
| D | Re-create the table using data partitioning on the package delivery date. | A | 1.0 |  |

Printed keys: Q166 B (p. 160); Q209 B (p. 200). Q166's key in Q209's letters: B.

#### Q211 (PDF pp. 202–203) / Q318 (PDF p. 300) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 0.98. Kept as separate questions pending review."

Q211 stem:

~~~~text
You are using BigQuery with a multi-region dataset that includes a table with the daily sales volumes. This table is updated multiple times per day. You need to protect your sales table in case of regional failures with a recovery point objective (RPO) of less than 24 hours, while keeping costs to a minimum. What should you do?
~~~~

Q318 stem:

~~~~text
You are using BigQuery with a regional dataset that includes a table with the daily sales volumes. This table is updated multiple times per day. You need to protect your sales table in case of regional failures with a recovery point objective (RPO) of less than 24 hours, while keeping costs to a minimum. What should you do?
~~~~

| Q211 option | Q211 text | Matching Q318 option | Text similarity | Q318 text (shown if not identical) |
|---|---|---|---|---|
| A | Schedule a daily export of the table to a Cloud Storage dual or multi-region bucket. | A | 1.0 |  |
| B | Schedule a daily copy of the dataset to a backup region. | B | 1.0 |  |
| C | Schedule a daily BigQuery snapshot of the table. | C | 1.0 |  |
| D | Modify ETL job to load the data into both the current and another backup region. | D | 1.0 |  |

Printed keys: Q211 A (p. 202); Q318 A (p. 300). Q211's key in Q318's letters: A.

#### Q215 (PDF pp. 205–206) / Q458 (PDF pp. 420–421) — keys agree

Stored reason: "Similar stem (100) and options (98), cosine 0.95. Kept as separate questions pending review."

Q215 stem:

~~~~text
You are administering a BigQuery dataset that uses a customer-managed encryption key (CMEK). You need to share the dataset with a partner organization that does not have access to your CMEK. What should you do?
~~~~

Q458 stem:

~~~~text
You are administering BigQuery dataset that uses a customer-managed encryption key (CMEK). You need to share the dataset with a partner organization that does not have access to your CMEK. What should you do?
~~~~

| Q215 option | Q215 text | Matching Q458 option | Text similarity | Q458 text (shown if not identical) |
|---|---|---|---|---|
| A | Provide the partner organization a copy of your CMEKs to decrypt the data. | D | 1.0 |  |
| B | Export the tables to parquet files to a Cloud Storage bucket and grant the storageinsights.viewer role on the bucket to the partner organization. | B | 1.0 |  |
| C | Copy the tables you need to share to a dataset without CMEKs. Create an Analytics Hub listing for this dataset. | A | 0.932 | Copy the tables you need to share to a dataset without CMEKs. Create a BigQuery sharing (Analytics Hub) listing for this dataset. |
| D | Create an authorized view that contains the CMEK to decrypt the data when accessed. | C | 1.0 |  |

Printed keys: Q215 C (p. 205); Q458 A (p. 420). Q215's key in Q458's letters: A.

#### Q220 (PDF pp. 210–211) / Q467 (PDF p. 427) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 0.99. Kept as separate questions pending review."

Q220 stem:

~~~~text
You are migrating your on-premises data warehouse to BigQuery. One of the upstream data sources resides on a MySQL. database that runs in your on-premises data center with no public IP addresses. You want to ensure that the data ingestion into BigQuery is done securely and does not go through the public internet. What should you do?
~~~~

Q467 stem:

~~~~text
You are migrating on-premises data warehouse to BigQuery. One of the upstream data sources resides on a MySQL database that runs in your on-premises data center with no public IP addresses. You want to ensure that the data ingestion into BigQuery is done securely and does not go through the public internet. What should you do?
~~~~

| Q220 option | Q220 text | Matching Q467 option | Text similarity | Q467 text (shown if not identical) |
|---|---|---|---|---|
| A | Update your existing on-premises ETL tool to write to BigQuery by using the BigQuery Open Database Connectivity (ODBC) driver. Set up the proxy parameter in the simba.googlebigqueryodbc.ini file to point to your data center's NAT gateway. | D | 1.0 |  |
| B | Use Datastream to replicate data from your on-premises MySQL database to BigQuery. Set up Cloud Interconnect between your on-premises data center and Google Cloud. Use Private connectivity as the connectivity method and allocate an IP address range within your VPC network to the Datastream connectivity configuration. Use Server-only as the encryption type when setting up the connection profile in Datastream. | B | 1.0 |  |
| C | Use Datastream to replicate data from your on-premises MySQL database to BigQuery. Use Forward-SSH tunnel as the connectivity method to establish a secure tunnel between Datastream and your on-premises MySQL database through a tunnel server in your on-premises data center. Use None as the encryption type when setting up the connection profile in Datastream. | A | 1.0 |  |
| D | Use Datastream to replicate data from your on-premises MySQL database to BigQuery. Gather Datastream public IP addresses of the Google Cloud region that will be used to set up the stream. Add those IP addresses to the firewall allowlist of your on-premises data center. Use IP Allowlisting as the connectivity method and Server-only as the encryption type when setting up the connection profile in Datastream. | C | 1.0 |  |

Printed keys: Q220 B (p. 210); Q467 B (p. 427). Q220's key in Q467's letters: B.

#### Q222 (PDF pp. 212–213) / Q463 (PDF p. 424) — keys agree

Stored reason: "Similar stem (100) and options (100), cosine 0.99. Kept as separate questions pending review."

Q222 stem:

~~~~text
You have a variety of files in Cloud Storage that your data science team wants to use in their models. Currently, users do not have a method to explore, cleanse, and validate the data in Cloud Storage. You are looking for a low code solution that can be used by your data science team to quickly cleanse and explore data within Cloud Storage. What should you do?
~~~~

Q463 stem:

~~~~text
You have variety of files in Cloud Storage that your data science team wants to use in their models. Currently, users do not have a method to explore, cleanse, and validate the data in Cloud Storage. You are looking for a low code solution that can be used by your data science team to quickly cleanse and explore data within Cloud Storage. What should you do?
~~~~

| Q222 option | Q222 text | Matching Q463 option | Text similarity | Q463 text (shown if not identical) |
|---|---|---|---|---|
| A | Provide the data science team access to Dataflow to create a pipeline to prepare and validate the raw data and load data into BigQuery for data exploration. | D | 1.0 |  |
| B | Create an external table in BigQuery and use SQL to transform the data as necessary. Provide the data science team access to the external tables to explore the raw data. | A | 1.0 |  |
| C | Load the data into BigQuery and use SQL to transform the data as necessary. Provide the data science team access to staging tables to explore the raw data. | C | 1.0 |  |
| D | Provide the data science team access to Dataprep to prepare, validate, and explore the data within Cloud Storage. | B | 1.0 |  |

Printed keys: Q222 D (p. 213); Q463 B (p. 424). Q222's key in Q463's letters: B.

#### Q232 (PDF p. 223) / Q462 (PDF pp. 423–424) — keys agree

Stored reason: "Similar stem (99) and options (99), cosine 0.95. Kept as separate questions pending review."

Q232 stem:

~~~~text
You are on the data governance team and are implementing security requirements to deploy resources. You need to ensure that resources are limited to only the europe-west3 region. You want to follow Google-recommended practices.
What should you do?
~~~~

Q462 stem:

~~~~text
You are the data governance team and are implementing security requirements to deploy resources. You need to ensure that resources are limited to only the europe-west3 region. You want to follow Google-recommended practices. What should you do?
~~~~

| Q232 option | Q232 text | Matching Q462 option | Text similarity | Q462 text (shown if not identical) |
|---|---|---|---|---|
| A | Set the constraints/gcp.resourceLocations organization policy constraint to in:europe-west3-locations. | C | 1.0 |  |
| B | Deploy resources with Terraform and implement a variable validation rule to ensure that the region is set to the europe-west3 region for all resources. | B | 1.0 |  |
| C | Set the constraints/gcp.resourceLocations organization policy constraint to in:eu-locations. | D | 0.989 | Set the constraints/gcp.resourceLocations organization policy constraint to in: cu-locations. |
| D | Create a Cloud Function to monitor all resources created and automatically destroy the ones created outside the europe-west3 region. | A | 0.985 | Create a Cloud Run function to monitor all resources created and automatically destroy the ones created outside the europe-west3 region. |

Printed keys: Q232 A (p. 223); Q462 C (p. 423). Q232's key in Q462's letters: C.

#### Q237 (PDF pp. 227–228) / Q461 (PDF pp. 422–423) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 0.98. Kept as separate questions pending review."

Q237 stem:

~~~~text
You are planning to load some of your existing on-premises data into BigQuery on Google Cloud. You want to either stream or batch-load data, depending on your use case. Additionally, you want to mask some sensitive data before loading into BigQuery. You need to do this in a programmatic way while keeping costs to a minimum. What should you do?
~~~~

Q461 stem:

~~~~text
You planning to load some of your existing on-premises data into BigQuery on Google Cloud. You want to either stream or batch-load data, depending on your use case. Additionally, you want to mask some sensitive data before loading into BigQuery. You need to do this in a programmatic way while keeping costs to a minimum. What should you do?
~~~~

| Q237 option | Q237 text | Matching Q461 option | Text similarity | Q461 text (shown if not identical) |
|---|---|---|---|---|
| A | Use Cloud Data Fusion to design your pipeline, use the Cloud DLP plug-in to de-identify data within your pipeline, and then move the data into BigQuery. | A | 1.0 |  |
| B | Use the BigQuery Data Transfer Service to schedule your migration. After the data is populated in BigQuery, use the connection to the Cloud Data Loss Prevention (Cloud DLP) API to de-identify the necessary data. | B | 1.0 |  |
| C | Create your pipeline with Dataflow through the Apache Beam SDK for Python, customizing separate options within your code for streaming, batch processing, and Cloud DLP. Select BigQuery as your data sink. | D | 1.0 |  |
| D | Set up Datastream to replicate your on-premise data on BigQuery. | C | 1.0 |  |

Printed keys: Q237 C (p. 227); Q461 D (p. 422). Q237's key in Q461's letters: D.

#### Q245 (PDF pp. 235–236) / Q460 (PDF p. 422) — conflicting keys

Stored reason: "Similar stem (99) and options (100), cosine 0.94; keyed answers differ. Kept as separate questions pending review."

Q245 stem:

~~~~text
You are developing a model to identify the factors that lead to sales conversions for your customers. You have completed processing your data. You want to continue through the model development lifecycle. What should you do next?
~~~~

Q460 stem:

~~~~text
You developing a model to identify the factors that lead to sales conversions for your customers. You have completed processing your data. You want to continue through the model development lifecycle. What should you do next?
~~~~

| Q245 option | Q245 text | Matching Q460 option | Text similarity | Q460 text (shown if not identical) |
|---|---|---|---|---|
| A | Use your model to run predictions on fresh customer input data. | B | 1.0 |  |
| B | Monitor your model performance, and make any adjustments needed. | A | 1.0 |  |
| C | Delineate what data will be used for testing and what will be used for training the model. | D | 1.0 |  |
| D | Test and evaluate your model on your curated data to determine how well the model performs. | C | 1.0 |  |

Printed keys: Q245 C (p. 235); Q460 C (p. 422). Q245's key in Q460's letters: D.

#### Q246 (PDF pp. 236–237) / Q459 (PDF p. 421) — keys agree

Stored reason: "Similar stem (100) and options (100), cosine 0.98. Kept as separate questions pending review."

Q246 stem:

~~~~text
You have one BigQuery dataset which includes customers' street addresses. You want to retrieve all occurrences of street addresses from the dataset. What should you do?
~~~~

Q459 stem:

~~~~text
Your have one BigQuery dataset which includes customers' street addresses. You want to retrieve all occurrences of street addresses from the dataset. What should you do?
~~~~

| Q246 option | Q246 text | Matching Q459 option | Text similarity | Q459 text (shown if not identical) |
|---|---|---|---|---|
| A | Write a SQL query in BigQuery by using REGEXP_CONTAINS on all tables in your dataset to find rows where the word "street" appears. | D | 1.0 |  |
| B | Create a deep inspection job on each table in your dataset with Cloud Data Loss Prevention and create an inspection template that includes the STREET_ADDRESS infoType. | A | 1.0 |  |
| C | Create a discovery scan configuration on your organization with Cloud Data Loss Prevention and create an inspection template that includes the STREET_ADDRESS infoType. | C | 1.0 |  |
| D | Create a de-identification job in Cloud Data Loss Prevention and use the masking transformation. | B | 1.0 |  |

Printed keys: Q246 B (p. 236); Q459 A (p. 421). Q246's key in Q459's letters: A.

#### Q249 (PDF pp. 239–240) / Q457 (PDF pp. 419–420) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 1.00. Kept as separate questions pending review."

Q249 stem:

~~~~text
Your team is building a data lake platform on Google Cloud. As a part of the data foundation design, you are planning to store all the raw data in Cloud Storage. You are expecting to ingest approximately 25 GB of data a day and your billing department is worried about the increasing cost of storing old data. The current business requirements are:
•The old data can be deleted anytime.
•There is no predefined access pattern of the old data.
•The old data should be available instantly when accessed.
•There should not be any charges for data retrieval.
What should you do to optimize for cost?
~~~~

Q457 stem:

~~~~text
Your team is building data lake platform on Google Cloud. As a part of data foundation design, you are planning to store all the raw data in Cloud Storage. You are expecting to ingest approximately 25 GB of data a day and your billing department is worried about the increasing cost of storing old data. The current business requirements are: The old data can be deleted anytime.
There is no predefined access pattern of the old data.
The old data should be available instantly when accessed.
There should not be any charges for data retrieval.
What should you do to optimize for cost?
~~~~

| Q249 option | Q249 text | Matching Q457 option | Text similarity | Q457 text (shown if not identical) |
|---|---|---|---|---|
| A | Create the bucket with the Autoclass storage class feature. | A | 1.0 |  |
| B | Create an Object Lifecycle Management policy to modify the storage class for data older than 30 days to nearline, 90 days to coldline, and 365 days to archive storage class. Delete old data as needed. | B | 1.0 |  |
| C | Create an Object Lifecycle Management policy to modify the storage class for data older than 30 days to coldline, 90 days to nearline, and 365 days to archive storage class. Delete old data as needed. | C | 1.0 |  |
| D | Create an Object Lifecycle Management policy to modify the storage class for data older than 30 days to nearline, 45 days to coldline, and 60 days to archive storage class. Delete old data as needed. | D | 1.0 |  |

Printed keys: Q249 A (p. 239); Q457 A (p. 420). Q249's key in Q457's letters: A.

#### Q285 (PDF pp. 272–273) / Q465 (PDF pp. 425–426) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 0.99. Kept as separate questions pending review."

Q285 stem:

~~~~text
You have 100 GB of data stored in a BigQuery table. This data is outdated and will only be accessed one or two times a year for analytics with SQL. For backup purposes, you want to store this data to be immutable for 3 years. You want to minimize storage costs. What should you do?
~~~~

Q465 stem:

~~~~text
You have 100 GB data stored in a BigQuery table. This data is outdated and will only be accessed one or two times a year for analytics with SQL. For backup purposes, you want to store this data to be immutable for 3 years. You want to minimize storage costs. What should you do?
~~~~

| Q285 option | Q285 text | Matching Q465 option | Text similarity | Q465 text (shown if not identical) |
|---|---|---|---|---|
| A | 1. Create a BigQuery table clone. 2. Query the clone when you need to perform analytics. | A | 1.0 |  |
| B | 1. Create a BigQuery table snapshot. 2. Restore the snapshot when you need to perform analytics. | B | 1.0 |  |
| C | 1. Perform a BigQuery export to a Cloud Storage bucket with archive storage class. 2. Enable versioning on the bucket. 3. Create a BigQuery external table on the exported files. | C | 1.0 |  |
| D | 1. Perform a BigQuery export to a Cloud Storage bucket with archive storage class. 2. Set a locked retention policy on the bucket. 3. Create a BigQuery external table on the exported files. | D | 1.0 |  |

Printed keys: Q285 D (p. 273); Q465 D (p. 425). Q285's key in Q465's letters: D.

#### Q304 (PDF pp. 288–289) / Q466 (PDF pp. 426–427) — keys agree

Stored reason: "Similar stem (100) and options (100), cosine 1.00. Kept as separate questions pending review."

Q304 stem:

~~~~text
You have a table that contains millions of rows of sales data, partitioned by date. Various applications and users query this data many times a minute. The query requires aggregating values by using AVG, MAX, and SUM, and does not require joining to other tables. The required aggregations are only computed over the past year of data, though you need to retain full historical data in the base tables. You want to ensure that the query results always include the latest data from the tables, while also reducing computation cost, maintenance overhead, and duration. What should you do?
~~~~

Q466 stem:

~~~~text
You have table that contains millions of rows of sales data, partitioned by date. Various applications and users query this data many times a minute. The query requires aggregating values by using AVG, MAX, and SUM, and does not require joining to other tables. The required aggregations are only computed over the past year of data, though you need to retain full historical data in the base tables. You want to ensure that the query results always include the latest data from the tables, while also reducing computation cost, maintenance overhead, and duration. What should you do?
~~~~

| Q304 option | Q304 text | Matching Q466 option | Text similarity | Q466 text (shown if not identical) |
|---|---|---|---|---|
| A | Create a materialized view to aggregate the base table data. Include a filter clause to specify the last one year of partitions. | B | 1.0 |  |
| B | Create a materialized view to aggregate the base table data. Configure a partition expiration on the base table to retain only the last one year of partitions. | D | 1.0 |  |
| C | Create a view to aggregate the base table data. Include a filter clause to specify the last year of partitions. | A | 1.0 |  |
| D | Create a new table that aggregates the base table data. Include a filter clause to specify the last year of partitions. Set up a scheduled query to recreate the new table every hour. | C | 1.0 |  |

Printed keys: Q304 A (p. 289); Q466 B (p. 426). Q304's key in Q466's letters: B.

#### Q306 (PDF pp. 290–291) / Q319 (PDF pp. 300–301) — keys agree

Stored reason: "Similar stem (77) and options (100), cosine 0.91. Kept as separate questions pending review."

Q306 stem:

~~~~text
You are preparing an organization-wide dataset. You need to preprocess customer data stored in a restricted bucket in Cloud Storage. The data will be used to create consumer analyses. You need to comply with data privacy requirements.
What should you do?
~~~~

Q319 stem:

~~~~text
You are preparing an organization-wide dataset. You need to preprocess customer data stored in a restricted bucket in Cloud Storage. The data will be used to create consumer analyses. You need to follow data privacy requirements, including protecting certain sensitive data elements, while also retaining all of the data for potential future use cases. What should you do?
~~~~

| Q306 option | Q306 text | Matching Q319 option | Text similarity | Q319 text (shown if not identical) |
|---|---|---|---|---|
| A | Use Dataflow and the Cloud Data Loss Prevention API to mask sensitive data. Write the processed data in BigQuery. | C | 1.0 |  |
| B | Use customer-managed encryption keys (CMEK) to directly encrypt the data in Cloud Storage. Use federated queries from BigQuery. Share the encryption key by following the principle of least privilege. | B | 1.0 |  |
| C | Use the Cloud Data Loss Prevention API and Dataflow to detect and remove sensitive fields from the data in Cloud Storage. Write the filtered data in BigQuery. | A | 1.0 |  |
| D | Use Dataflow and Cloud KMS to encrypt sensitive fields and write the encrypted data in BigQuery. Share the encryption key by following the principle of least privilege. | D | 1.0 |  |

Printed keys: Q306 A (p. 290); Q319 C (p. 301). Q306's key in Q319's letters: C.

#### Q331 (PDF pp. 312–313) / Q447 (PDF pp. 408–409) — keys agree

Stored reason: "Similar stem (100) and options (100), cosine 1.00. Kept as separate questions pending review."

Q331 stem:

~~~~text
You analyze user clickstream data to personalize content recommendations. The data arrives continuously and needs to be processed with low latency, including transformations such as sessionization (grouping clicks by user within a time window) and aggregation of user activity. You need to identify a scalable solution to handle millions of events each second and be resilient to late-arriving data. What should you do?
~~~~

Q447 stem:

~~~~text
analyze user clickstream data to personalize content recommendations. The data arrives continuously and needs to be processed with low latency, including transformations such as sessionization (grouping clicks by user within a time window) and aggregation of user activity. You need to identify a scalable solution to handle millions of events each second and be resilient to late-arriving data. What should you do?
~~~~

| Q331 option | Q331 text | Matching Q447 option | Text similarity | Q447 text (shown if not identical) |
|---|---|---|---|---|
| A | Use Firebase Realtime Database for ingestion and storage, and Cloud Run functions for processing and analytics. | A | 1.0 |  |
| B | Use Cloud Data Fusion for ingestion and transformation, and Cloud SQL for storage and analytics. | C | 1.0 |  |
| C | Use Pub/Sub for ingestion, Dataflow with Apache Beam for processing, and BigQuery for storage and analytics. | D | 1.0 |  |
| D | Use Cloud Storage for ingestion, Dataproc with Apache Spark for batch processing, and BigQuery for storage and analytics. | B | 1.0 |  |

Printed keys: Q331 C (p. 312); Q447 D (p. 409). Q331's key in Q447's letters: D.

#### Q335 (PDF p. 316) / Q468 (PDF pp. 427–428) — keys agree

Stored reason: "Similar stem (100) and options (100), cosine 0.98. Kept as separate questions pending review."

Q335 stem:

~~~~text
You have a data analyst team member who needs to analyze data by using BigQuery. The data analyst wants to create a data pipeline that would load 200 CSV files with an average size of 15MB from a Cloud Storage bucket into BigQuery daily. The data needs to be ingested and transformed before being accessed in BigQuery for analysis. You need to recommend a fully managed, no-code solution for the data analyst. What should you do?
~~~~

Q468 stem:

~~~~text
You have data analyst team member who needs to analyze data by using BigQuery. The data analyst wants to create a data pipeline that would load 200 CSV files with an average size of 15MB from a Cloud Storage bucket into BigQuery daily. The data needs to be ingested and transformed before being accessed in BigQuery for analysis. You need to recommend a fully managed, no-code solution for the data analyst. What should you do?
~~~~

| Q335 option | Q335 text | Matching Q468 option | Text similarity | Q468 text (shown if not identical) |
|---|---|---|---|---|
| A | Create a Cloud Run function and schedule it to run daily using Cloud Scheduler to load the data into BigQuery. | B | 1.0 |  |
| B | Use the BigQuery Data Transfer Service to load files from Cloud Storage to BigQuery, create a BigQuery job which transforms the data using BigQuery SQL and schedule it to run daily. | D | 1.0 |  |
| C | Build a custom Apache Beam pipeline and run it on Dataflow to load the file from Cloud Storage to BigQuery and schedule it to run daily using Cloud Composer. | C | 1.0 |  |
| D | Create a pipeline by using BigQuery pipelines and schedule it to load the data into BigQuery daily. | A | 1.0 |  |

Printed keys: Q335 B (p. 316); Q468 D (p. 428). Q335's key in Q468's letters: D.

#### Q339 (PDF pp. 319–320) / Q469 (PDF pp. 428–430) — keys agree

Stored reason: "Similar stem (99) and options (100), cosine 0.93. Kept as separate questions pending review."

Q339 stem:

~~~~text
You monitor and optimize the BigQuery instance for your team. You notice that a particular daily report that uses a large JOIN operation is consistently slow. You want to examine the query's execution plan to identify potential performance bottlenecks within the JOIN as quickly as possible. What should you do?
~~~~

Q469 stem:

~~~~text
You monitor and optimize the BigQuery instance your team. You notice that a particular daily report that uses a large JOIN operation is consistently slow. You want to examine the query's execution plan to identify potential performance bottlenecks within the JOIN as quickly as possible. What should you do?
~~~~

| Q339 option | Q339 text | Matching Q469 option | Text similarity | Q469 text (shown if not identical) |
|---|---|---|---|---|
| A | Use the bg query --dry_run command to review the estimated number of bytes read and review query syntax. | C | 0.99 | Use the bq query --dry_run command to review the estimated number of bytes read and review query syntax. |
| B | Run a query on the INFORMATION_SCHEMA.JOBS_BY_PROJECT view filtering by the job_ID and analyze total_bytes_processed. | B | 1.0 |  |
| C | Review the BigQuery audit logs in Cloud Logging. | A | 1.0 |  |
| D | Leverage BigQuery's Query History view and analyze the execution graph. | D | 1.0 |  |

Printed keys: Q339 D (p. 320); Q469 D (p. 428). Q339's key in Q469's letters: D.

## Part D — Provenance and other inconsistencies

### D.1 `semantically_reviewed` versus `manually_verified`

- `semantically_reviewed` (228 questions): Cursor's Pass 2 assignment only (`pde_semantic_review.tsv`). It was reviewed once, by Cursor.
- `manually_verified` (241 questions) = 211 Pass 3 targets (208 confirm, 3 change) + 30 Pass 4 audit samples (29 agree, 1 disagree). The two sets do not overlap.
- **Who did the review:** Cursor did all three review passes (`scripts/pde/finalize_mappings.py`; reviewer recorded as AI-assisted in Cursor). "manually_verified" therefore means *a second targeted Cursor pass*, not human verification. **No human has independently verified any of the 469 mappings, including those 241.** The name `manually_verified` is misleading. A human should either rename it or actually verify those mappings.
- Pass 1 (algorithmic) top objective differs from the final primary for 117 of 469 questions. This matches the mapping report's "352 of 469" agreement figure.

### D.2 Other inconsistencies found

1. **Multi-select with no "(Choose N)" instruction:** Q320, Q366, Q370, Q374, Q375, Q378, Q379, Q396, Q401, Q415. The bank infers multi-select from the number of letters in the printed key. The stem never tells the learner how many answers to pick. Q320 is also contested (Part A).
2. **"(Choose two.)" with a one-letter key:** Q231 only (Part A).
3. **Missing second `duplicate_key` claims:** Q340 has no claim from Q454, and Q342 has no claim from Q455 (Part A.1).
4. **The answer report's "keyed" letters are re-lettered values, not the printed keys** (Part A.2, item 1).
5. **Explanation-claim detection misses** (`no_explicit_claim` despite an explicit statement): Q338, Q342, Q449, Q453, Q455. None hides a contradiction (Part A.2, item 6).
6. **Q444's explanation** marks option A with ❌ while saying "This option is correct". This is a source formatting inconsistency.
7. **Q413 and Q418:** the review rationales rely on Cursor's outside knowledge of current Bigtable behaviour. Q413's description as "contradicts itself" is open to dispute (Part A).
8. **Corrections copied between duplicate copies:** the text corrections to Q340 and Q454 (from Q442), Q453 and Q455 (from Q342), Q428 (from Q322), Q430 (from Q333), Q439 (from Q334) and Q464 (from Q120) cite a sibling copy as evidence. The corrected copies are therefore not independent evidence of the original wording.
9. **Override "original" text that does not match the PDF exactly:** the Q454 override's original token crosses a line break in the PDF ("us-" / "casc1"). The Q218 original uses a straight apostrophe where the PDF has a curly one ("Region’"). Neither changes the meaning. The packet's text matching ignores line breaks and apostrophe style, so both originals are reported as found. Q218 is not a contested question and is not listed in Part A.
10. **Terminology:** the reports say "OCR" errors, but every page has an embedded text layer. The errors are in the PDF's own text, not from local OCR.
11. **Q460's stem** reads "You developing a model" while Q245 reads "You are developing". This is uncorrected source text, harmless, and visible in Part C.
12. **Pass 4 audit coverage:** the 30-question audit sampled only questions outside the Pass 3 target set, and the same reviewer (Cursor) did it. The 24 low-confidence mappings were reviewed only by Cursor, in Pass 2 and Pass 3.
13. **Cosmetic:** objective titles in `pde_mapping_report.md` keep the guide's trailing full stops.

## Decisions that need human approval

1. **The 8 conflicting duplicate pairs** (Q245/Q460, Q320/Q444, Q328/Q438, Q338/Q449, Q340/Q442, Q340/Q454, Q342/Q453, Q342/Q455): for each pair, choose an authoritative key, mark the question ambiguous, or retire one or both copies.
2. **Q320:** decide whether it is single- or multi-answer. If multi-answer, decide whether to add the missing "(Choose two.)" instruction.
3. **Q231:** accept or reject the provisional key {C, D}.
4. **Q413:** decide whether the NOT-true question has one defensible answer under current Bigtable IAM, or retire it.
5. **Q418:** decide between the printed key A and the explanation's C.
6. **The 10 multi-select questions without a "(Choose N)" instruction:** accept key-length inference, or add instruction text through overrides.
7. **The 20 text corrections** in `pde_manual_overrides.json`, especially those that copy wording from sibling duplicates: approve or reject.
8. **The 24 low-confidence mappings:** confirm, re-map, or mark them as outside the current guide (Dialogflow, retired Cloud ML Engine/Datalab and product-trivia questions).
9. **The 38 duplicate pairs:** keep them separate, which is the current state, or merge specific pairs after reading both full questions.
10. **Provenance labelling:** rename `manually_verified` (for example to `ai_targeted_review`), or have a human actually verify the 241 mappings before the label stays.
11. **Answer verification report wording:** approve correcting the "keyed" letters and the missing Q454 and Q455 cross-references. This packet does not change the report.
12. **Production rollout:** this stays on hold until the decisions above are made.
