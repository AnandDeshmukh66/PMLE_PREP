# PDE domain and objective mapping report

All 469 source questions were mapped to the official PDE exam guide (5 sections, 19 objectives, 67 considerations) with local processing only. No external LLM or document service was used.

## Method

1. **Pass 1, candidates (`algorithmically_suggested`):** `scripts/pde/map_domains.py` scores each question (stem, keyed answer, other options, explanation) against every objective using weighted concept keywords and TF-IDF similarity to the objective's rubric, and keeps the top three. These scores are suggestions only and are never used as the mapping.
2. **Pass 2, AI semantic review (`ai_semantic_review`):** every question was read in local batches by the Cursor agent (`scripts/pde/review_batch.py`), with its keyed answer and the Pass 1 candidates. Each got a primary objective and consideration, optional secondary objectives, a confidence, and a one-line statement of what it tests (`data/pde/mapped/pde_semantic_review.tsv`).
3. **Pass 3, AI targeted review (`ai_targeted_review` or `unresolved`):** every question with low or medium confidence, a primary objective outside the Pass 1 top three, a close cross-domain Pass 1 alternative, legacy content, or case-study context was re-read in full by the Cursor agent, explanation included, and confirmed, changed or left unresolved (`pde_mapping_pass3.tsv`).
4. **Pass 4, AI stratified audit (`ai_targeted_review`):** a seeded random 12% (at least 3) of the remaining high-confidence questions in each domain was re-read in full by the Cursor agent in a separate pass (`pde_mapping_audit.tsv`).
5. **Approved human-review decisions:** the 24 low-confidence mappings were decided by the human reviewer from `pde_human_review_packet.md` (19 kept, 5 changed; `pde_mapping_decisions.tsv`). They stay low confidence and flagged for review; provenance is unchanged.

Passes 2 to 4 were performed by the Cursor agent (AI-assisted, local). They are not human verification: apart from the decisions in step 5, no mapping has been verified by a human.

## Provenance

| Provenance | Meaning | Questions |
|---|---|---|
| `algorithmically_suggested` | Pass 1 score only | 0 |
| `ai_semantic_review` | Pass 2 by the Cursor agent only | 228 |
| `ai_targeted_review` | re-read by the Cursor agent in Pass 3 or Pass 4; not human verification | 241 |
| `unresolved` | Pass 3 could not settle it | 0 |

## Confidence (semantic, independent of the Pass 1 score)

| Confidence | Questions | Share |
|---|---|---|
| high | 331 | 70.6% |
| medium | 114 | 24.3% |
| low | 24 | 5.1% |

The Pass 1 top candidate equals the final objective for 350 of 469 mapped questions (74.6%).

## Domain distribution versus official weights

Assignments were never adjusted to match the weights.

| Section | Questions | Bank share | Official weight |
|---|---|---|---|
| 1. Designing data processing systems | 96 | 20.5% | 22% |
| 2. Ingesting and processing the data | 115 | 24.5% | 25% |
| 3. Storing the data | 99 | 21.1% | 20% |
| 4. Preparing and using data for analysis | 89 | 19.0% | 15% |
| 5. Maintaining and automating data workloads | 70 | 14.9% | 18% |

Blueprint Distribution Alignment (formula of `lib/blueprint.ts`): **94.9**.

## Objectives

| Objective | Questions |
|---|---|
| 1.1 Designing for security and compliance | 44 |
| 1.2 Designing for reliability and fidelity | 21 |
| 1.3 Designing for flexibility and portability | 8 |
| 1.4 Designing data migrations | 23 |
| 2.1 Planning the data pipelines | 14 |
| 2.2 Building the pipelines | 86 |
| 2.3 Deploying and operationalizing the pipelines | 15 |
| 3.1 Selecting storage systems | 52 |
| 3.2 Planning for using a data warehouse | 30 |
| 3.3 Using a data lake | 10 |
| 3.4 Designing for a data platform | 7 |
| 4.1 Preparing data for visualization | 27 |
| 4.2 Preparing data for AI and ML | 53 |
| 4.3 Sharing data | 9 |
| 5.1 Optimizing resources | 13 |
| 5.2 Designing automation and repeatability | 7 |
| 5.3 Organizing workloads based on business requirements | 7 |
| 5.4 Monitoring and troubleshooting processes | 24 |
| 5.5 Maintaining awareness of failures and mitigating impact | 19 |

## Pass 3 targeted review

- Targets: **211**; mappings changed: **3**; unresolved: **0**.

## Pass 4 stratified audit

| Section | Sampled | Agreed | Agreement |
|---|---|---|---|
| 1 | 7 | 7 | 100% |
| 2 | 6 | 5 | 83% |
| 3 | 6 | 6 | 100% |
| 4 | 6 | 6 | 100% |
| 5 | 5 | 5 | 100% |

## Changes made during Passes 3 and 4 (Cursor agent)

- Q69: 1.4.2 -> 2.2.5. Ingesting YouTube channel reports is not a migration; the BigQuery Data Transfer Service is used to integrate a new SaaS data source.
- Q87: 3.1.3 -> 5.1.2+3.1. The question is sizing Dataproc cluster resources (SSD and larger disks on preemptible workers) for a shuffle-heavy job under a cost limit, which is resource provisioning for the workload rather than storage-service selection.
- Q152: 4.2.1 -> 3.1.2+4.2. The question asks which product stores 40 TB of multi-source, GeoJSON telemetry for both model training and a dashboard, so the decision is the storage service, with ML preparation secondary.
- Q231: 2.3.1 -> 5.4.3+2.3,5.1. The question is resolving failing tasks from worker memory pressure and pod evictions seen on the monitoring dashboard; the decision is troubleshooting and resource sizing, not authoring orchestration.

## Approved human-review decisions (low-confidence mappings)

Scope: `direct` is within the guide; `fallback` is outside the current guide's direct scope, so the objective is the nearest fallback; `retired` is a retired product detail; `dated` is outdated context. Every one of these mappings stays low confidence and flagged for review.

| Question | Decision | Before | After | Scope | Rationale |
|---|---|---|---|---|---|
| Q22 | keep | 4.2.1 | 4.2.1 | fallback | The data scientist needs a cloud environment to build labelled machine-learning datasets from Cloud Storage and Cassandra data; the nearest consideration is "Preparing data for feature engineering, training and serving machine learning models". 4.2 is a fallback only: providing a notebook environment (Cloud Datalab, retired) is outside the current guide's direct scope. |
| Q78 | keep | 2.2.2 | 2.2.2 | direct | Choosing a Hadoop-ecosystem tool (Pig) for a checkpointed, splitting ETL job is "Identifying the services (... Hadoop ecosystem ...)". Pass 1's lead for 5.5 came only from the keyword "checkpoint". Dated tool choice, so confidence stays low. |
| Q113 | keep | 4.2.1 | 4.2.1 | fallback | Choosing Dialogflow Enterprise Edition to interpret voice commands is a pre-built conversational-AI service choice. 4.2 is a fallback only: conversational AI is outside the current guide's direct scope. Pass 1's lead for 5.3 came only from "Enterprise Edition". |
| Q174 | keep | 4.2.1 | 4.2.1 | fallback | Deciding which Dialogflow chatbot intents to automate first is conversational-AI design. 4.2 is a fallback only: the question is outside the current guide's direct scope, and Pass 1 found no meaningful match. |
| Q181 | change | 2.1.2 | 2.2.3 | direct | The options are Dataflow or Beam implementation choices for calling an external GUID service over HTTP inside the pipeline (an HTTP call per element, an object in DoFn startBundle, batching requests), which is building the pipeline: "Transformations: ... Processing logic". Planning the transformation logic (2.1) and the load placed on the service (5.1) stay secondary. |
| Q192 | keep | 4.2.1 | 4.2.1 | fallback | Implementing a low-code text and voice chatbot with Dialogflow intents is conversational AI. 4.2 is a fallback only: the question is outside the current guide's direct scope. |
| Q357 | keep | 3.2.1 | 3.2.1 | dated | Distinguishing legacy SQL from Standard SQL in BigQuery is a query-dialect detail of the data warehouse; 3.2 is the nearest objective. Outdated context: legacy SQL is BigQuery's legacy dialect (Standard SQL is now GoogleSQL), so the question tests dated BigQuery knowledge. |
| Q367 | keep | 4.2.1 | 4.2.1 | retired | The CUSTOM scale tier of Cloud ML Engine is a retired product detail (Cloud ML Engine is now Vertex AI); 4.2 is the nearest objective and the legacy status is retained. |
| Q368 | keep | 4.2.1 | 4.2.1 | retired | The software libraries supported by Cloud ML Engine are a retired product detail (Cloud ML Engine is now Vertex AI); 4.2 is the nearest objective and the legacy status is retained. |
| Q369 | keep | 4.2.1 | 4.2.1 | direct | Choosing a TensorFlow feature column for a categorical column whose values are not all known (categorical_column_with_hash_bucket) is feature preparation for model training: "Preparing data for feature engineering, training and serving machine learning models". It is an API detail, so confidence stays low. |
| Q371 | keep | 4.2.1 | 4.2.1 | retired | Local training with the gcloud ml-engine CLI is a retired product detail (Cloud ML Engine is now Vertex AI); 4.2 is the nearest objective and the legacy status is retained. |
| Q385 | change | 2.3.2 | 2.2.2 | direct | Knowing which Dataflow SDK class runs a pipeline locally (DirectPipelineRunner, now DirectRunner in Apache Beam) is service knowledge for building pipelines: "Identifying the services (e.g., Dataflow, Apache Beam ...)". Local runs support testing, so 2.3 CI/CD stays secondary. |
| Q386 | keep | 2.2.2 | 2.2.2 | direct | The Dataflow SDKs becoming Apache Beam is service knowledge under "Identifying the services (e.g., Dataflow, Apache Beam ...)". A historical fact, so confidence stays low. |
| Q394 | keep | 2.2.2 | 2.2.2 | direct | Statements about what a Dataflow pipeline is (a set of operations, a data processing job, a directed graph of steps) test the Beam pipeline model under "Identifying the services (e.g., Dataflow, Apache Beam ...)". Pass 1's lead for 4.3 came only from the word "share" in option D. |
| Q399 | change | 5.1.3 | 2.2.2 | direct | The required parameters of the Dataproc projects.regions.clusters.create call are Dataproc service knowledge: "Identifying the services (e.g., ... Dataproc ...)". The question is not about choosing persistent or job-based clusters, so 5.1 stays secondary only. |
| Q402 | keep | 2.1.3 | 2.1.3 | direct | Reaching the YARN web interface through a SOCKS proxy is "Networking fundamentals". Pass 1's lead for 5.1 came only from "Dataproc cluster". |
| Q403 | keep | 2.2.2 | 2.2.2 | direct | Dataproc as a managed Apache Hadoop and Apache Spark service is a product definition under "Identifying the services (e.g., ... Dataproc, Apache Spark, Hadoop ecosystem ...)". |
| Q405 | change | 5.1.3 | 2.2.2 | direct | The --properties format (file_prefix:property=value) for updating cluster configuration files is Dataproc service knowledge: "Identifying the services (e.g., ... Dataproc ...)". It is not a persistent or job-based cluster decision, so 5.1 stays secondary only. |
| Q407 | keep | 5.1.1 | 5.1.1 | dated | Dataproc charging only for what is used relates to "Minimizing costs per required business need for data". Outdated context: the keyed minute-by-minute billing is a dated pricing detail (Dataproc is now billed per second), so the question tests dated pricing knowledge. |
| Q408 | keep | 2.2.2 | 2.2.2 | direct | Where the YARN ResourceManager and HDFS NameNode interfaces run (the master node) is Dataproc architecture knowledge under "Identifying the services (e.g., ... Dataproc ...)". Pass 1's lead for 5.1 came only from "Dataproc cluster". |
| Q409 | change | 5.1.3 | 2.2.2 | direct | Ways to customise the software on Dataproc cluster instances (initialization actions, cluster properties, changes on the master node) are Dataproc service knowledge: "Identifying the services (e.g., ... Dataproc ...)". It is not a persistent or job-based cluster decision, so 5.1 stays secondary only. |
| Q410 | keep | 2.1.3 | 2.1.3 | direct | Securing browser traffic to Dataproc web interfaces with an SSH tunnel is "Networking fundamentals". |
| Q411 | keep | 3.1.2 | 3.1.2 | direct | Bigtable routing client requests through a front-end server is Bigtable architecture knowledge, nearest to "Choosing managed services (e.g., ... Bigtable ...)". An architecture detail, so confidence stays low. |
| Q426 | keep | 3.1.2 | 3.1.2 | direct | The HBase shell as the command-line tool for Bigtable administration is Bigtable service knowledge under "Choosing managed services (e.g., ... Bigtable ...)". A tooling detail, so confidence stays low. |
