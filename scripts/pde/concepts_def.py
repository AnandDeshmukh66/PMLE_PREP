"""PDE theory concepts: one per consideration bullet of the official exam guide (19 objectives, 67 considerations).

Each entry: (objective, consideration index (1-based), name, description, priority, keywords). Keywords are
"term:weight"; terms of four characters or fewer match whole words only, longer terms match as word prefixes.
build_concepts() checks every entry against data/pde/normalized/pde_exam_guide.json.
"""

C = [
    # 1.1 Designing for security and compliance
    ("1.1", 1, "IAM roles, service accounts and organization policies", "Grant least-privilege access with predefined or custom IAM roles, service accounts and organization policy constraints, and isolate services with VPC Service Controls.", "high",
     ["iam:2", "least privilege:3", "service account:2", "organization policy:3", "org policy:3", "custom role:3", "predefined role:3", "roles/:2", "vpc service controls:3", "service perimeter:3", "permission:1"]),
    ("1.1", 2, "Encryption and key management", "Protect data at rest with Google default encryption, customer-managed keys (CMEK in Cloud KMS, Cloud HSM, Cloud EKM) or customer-supplied keys, and manage key rotation and access.", "high",
     ["cmek:3", "customer-managed encryption:3", "customer-managed key:3", "cloud kms:3", "kms:2", "encryption key:3", "csek:3", "customer-supplied:3", "cloud hsm:3", "external key manager:3", "key rotation:3", "encrypt:1"]),
    ("1.1", 3, "Handling personally identifiable information", "Discover, classify and de-identify PII with Sensitive Data Protection (Cloud DLP): masking, tokenization, format-preserving encryption and pseudonymization.", "high",
     ["pii:3", "personally identifiable:3", "sensitive data:2", "de-identif:3", "deidentif:3", "tokeniz:2", "sensitive data protection:3", "dlp:2", "pseudonym:3", "credit card:2", "social security:2", "redact:2"]),
    ("1.1", 4, "Data sovereignty and regional placement", "Keep data and processing in required locations with regional or multi-regional resources and the resource-location organization policy.", "medium",
     ["data sovereignty:3", "data residency:3", "resource location:3", "resourcelocations:3", "must remain in:3", "must stay in:3", "within the eu:2", "europe:1", "country:1"]),
    ("1.1", 5, "Legal and regulatory compliance", "Design for regulations such as GDPR, HIPAA and PCI DSS with audit logging, retention policies, access transparency and data deletion processes.", "medium",
     ["compliance:2", "complian:2", "regulat:2", "gdpr:3", "hipaa:3", "pci:3", "audit:1", "retention polic:2", "right to be forgotten:3", "legal:2"]),
    ("1.1", 6, "Project, dataset and table architecture for governance", "Lay out projects, datasets and tables (and the resource hierarchy of folders) so that access, billing and ownership boundaries follow governance requirements.", "medium",
     ["separate project:2", "separate dataset:3", "dataset level:2", "dataset-level:2", "resource hierarchy:3", "folder:1", "per department:2", "each department:2"]),
    ("1.1", 7, "Development and production environments", "Separate development, test and production environments with distinct projects, data copies, permissions and promotion paths.", "medium",
     ["development environment:3", "production environment:2", "staging environment:2", "test environment:2", "dev and prod:3", "development and production:3", "non-production:3"]),
    # 1.2 Designing for reliability and fidelity
    ("1.2", 1, "Preparing and cleaning data", "Prepare and clean data with Dataform, Dataflow, Cloud Data Fusion or Dataprep, and use LLM prompting (Gemini in BigQuery) to generate transformation queries.", "high",
     ["dataform:3", "data fusion:2", "dataprep:3", "cleaning:2", "clean the data:3", "null values:2", "missing values:2", "deduplicat:2", "standardiz:2", "data preparation:3"]),
    ("1.2", 2, "Monitoring and orchestrating data pipelines", "Track pipeline health, freshness and failures, and coordinate dependent steps so that pipelines run reliably end to end.", "high",
     ["pipeline health:3", "monitor the pipeline:3", "pipeline fail:2", "orchestrat:1", "data freshness:2"]),
    ("1.2", 3, "Disaster recovery and fault tolerance", "Meet RPO and RTO targets with backups, snapshots, cross-region replication and failover plans for data stores and pipelines.", "high",
     ["disaster recovery:3", "rpo:3", "rto:3", "recovery point:3", "recovery time:3", "failover:2", "backup:2", "snapshot:2", "fault toleran:2", "outage:2", "cross-region:2"]),
    ("1.2", 4, "ACID compliance and availability trade-offs", "Choose between strongly consistent transactional stores and highly available, eventually consistent designs based on atomicity, consistency, isolation and durability needs.", "medium",
     ["acid:3", "transaction:2", "strong consistency:3", "strongly consistent:3", "eventual consistency:3", "eventually consistent:3", "atomic:2", "isolation level:3", "consistency:1"]),
    ("1.2", 5, "Data validation", "Validate data as it moves (schema checks, row counts, checksums, assertions and data-quality rules) to catch errors before they reach consumers.", "high",
     ["validat:2", "data quality:3", "row count:2", "checksum:2", "assertion:3", "schema check:3", "data integrity:2"]),
    # 1.3 Designing for flexibility and portability
    ("1.3", 1, "Mapping business requirements to architecture", "Translate current and anticipated business requirements (scale, latency, cost, growth) into an architecture that can evolve.", "medium",
     ["business requirement:2", "future growth:3", "future requirement:3", "flexib:2", "evolv:1", "extensib:2"]),
    ("1.3", 2, "Data and application portability", "Design for multi-cloud and data residency needs with open formats and engines, BigQuery Omni, BigLake and portable processing such as Apache Beam and Spark.", "medium",
     ["multi-cloud:3", "multicloud:3", "portab:3", "vendor lock:3", "bigquery omni:3", "open source:2", "open-source:2", "hybrid:2", "aws:2", "azure:2", "other cloud:3"]),
    ("1.3", 3, "Data staging, cataloging, profiling and discovery", "Stage data, catalog it with technical and business metadata, profile it and make it discoverable (Dataplex Catalog, formerly Data Catalog; data profiling; lineage).", "high",
     ["data catalog:3", "catalog:2", "metadata:2", "discover:2", "profil:2", "lineage:2", "tag template:3", "staging:2", "dataplex catalog:3"]),
    # 1.4 Designing data migrations
    ("1.4", 1, "Assessing the current state and planning a migration", "Analyse stakeholders, users, processes and technologies, then plan a phased path from the current to the desired state.", "medium",
     ["migrat:2", "migration plan:3", "lift and shift:3", "lift-and-shift:3", "current state:2", "phased:2", "existing on-premises:2", "on-premises:1"]),
    ("1.4", 2, "Migration and validation tooling", "Move and validate data with BigQuery Data Transfer Service, Database Migration Service, Storage Transfer Service, Transfer Appliance, Datastream and Google Cloud networking.", "high",
     ["data transfer service:3", "database migration service:3", "transfer appliance:3", "storage transfer service:3", "datastream:3", "distcp:3", "teradata:3", "redshift:2", "interconnect:2", "gsutil:1", "transfer:1"]),
    # 2.1 Planning the data pipelines
    ("2.1", 1, "Defining data sources and sinks", "Identify where data comes from and where it lands, with the formats, volumes, velocity and delivery guarantees of each.", "medium",
     ["source:1", "sink:2", "data sources:2", "destination:1"]),
    ("2.1", 2, "Defining transformation and orchestration logic", "Decide what transformations happen where (ETL or ELT) and how steps are sequenced and triggered.", "medium",
     ["etl:2", "elt:2", "transformation logic:3", "extract, transform:3"]),
    ("2.1", 3, "Networking fundamentals for pipelines", "Connect pipeline workers and services privately and securely: VPCs, subnets, firewall rules, Private Google Access, Shared VPC, peering, VPN and Interconnect.", "high",
     ["vpc:2", "private ip:3", "private google access:3", "firewall:3", "subnet:3", "shared vpc:3", "vpn:2", "peering:3", "public ip:3", "external ip:3", "private service connect:3", "network:1"]),
    ("2.1", 4, "Encryption in pipelines", "Protect data in transit and at rest along the pipeline, including the encryption keys used by pipeline services.", "medium",
     ["in transit:3", "encryption in transit:3", "tls:3", "ssl:3", "encrypt the data:2"]),
    # 2.2 Building the pipelines
    ("2.2", 1, "Data cleansing in pipelines", "Handle malformed, invalid or duplicate records inside the pipeline, for example by routing them to a dead-letter destination.", "high",
     ["malformed:3", "dead-letter:3", "dead letter:3", "deadletter:3", "invalid record:3", "bad record:3", "invalid data:2", "cleanse:3", "erroneous:2", "corrupt record:2"]),
    ("2.2", 2, "Choosing processing services", "Select among Dataflow (Apache Beam), Dataproc (Spark and Hadoop), Cloud Data Fusion, BigQuery, Pub/Sub and Apache Kafka for a given workload.", "high",
     ["dataflow:1", "apache beam:1", "dataproc:1", "data fusion:1", "pub/sub:1", "spark:1", "hadoop:1", "kafka:2", "managed service:1"]),
    ("2.2", 3, "Batch and streaming transformations", "Implement batch and streaming processing logic: windowing (fixed, sliding, session), watermarks, triggers, late and out-of-order data, side inputs, aggregations and AI-based enrichment.", "high",
     ["window:3", "watermark:3", "trigger:2", "late data:3", "late-arriving:3", "late arriving:3", "out-of-order:3", "out of order:3", "side input:3", "sideinput:3", "pardo:3", "groupbykey:3", "combine:2", "exactly once:2", "exactly-once:2", "streaming:1", "aggregat:1"]),
    ("2.2", 4, "Data acquisition and import", "Load data with batch load jobs, streaming inserts or the Storage Write API, choosing file formats (Avro, Parquet, ORC, CSV, JSON) appropriately.", "high",
     ["load job:3", "bq load:3", "streaming insert:3", "storage write api:3", "insertall:3", "avro:2", "parquet:2", "orc:2", "csv:1", "load the data:2", "import:1", "ingest:1"]),
    ("2.2", 5, "Integrating new data sources", "Bring new sources into existing pipelines with connectors, change data capture and schema evolution.", "medium",
     ["new data source:3", "connector:2", "cdc:3", "change data capture:3", "schema evolution:3", "schema change:2", "third-party:1", "saas:2"]),
    # 2.3 Deploying and operationalizing the pipelines
    ("2.3", 1, "Job automation and orchestration", "Automate and orchestrate pipeline jobs with Cloud Composer (Apache Airflow), Workflows and Cloud Scheduler.", "high",
     ["cloud composer:3", "composer:2", "airflow:2", "workflows:2", "cloud scheduler:2", "orchestrat:2"]),
    ("2.3", 2, "CI/CD for data pipelines", "Version, test and deploy pipelines continuously: Cloud Build, Dataflow (Flex) templates, in-place updates and draining of running jobs, infrastructure as code.", "high",
     ["ci/cd:3", "continuous integration:3", "continuous deployment:3", "continuous delivery:3", "cloud build:3", "flex template:3", "dataflow template:3", "update the pipeline:3", "running pipeline:2", "drain:2", "terraform:2", "version control:2", "unit test:2", "template:1"]),
    # 3.1 Selecting storage systems
    ("3.1", 1, "Analyzing data access patterns", "Match the store to the access pattern: point lookups versus scans, latency, throughput, time series, row-key design and hotspotting.", "high",
     ["access pattern:3", "low latency:2", "low-latency:2", "point lookup:2", "random read:2", "high throughput:2", "time series:2", "time-series:2", "row key:3", "rowkey:3", "hotspot:3", "single-digit millisecond:3"]),
    ("3.1", 2, "Choosing managed storage services", "Choose among BigQuery, BigLake, AlloyDB, Bigtable, Spanner, Cloud SQL, Cloud Storage, Firestore and Memorystore by data model, scale, consistency and query needs.", "high",
     ["bigtable:2", "spanner:2", "cloud sql:2", "firestore:2", "datastore:2", "memorystore:2", "alloydb:2", "relational:2", "nosql:2", "globally:2", "horizontal scal:2"]),
    ("3.1", 3, "Storage costs and performance", "Balance cost and performance with storage classes (Standard, Nearline, Coldline, Archive), SSD versus HDD, BigQuery long-term storage and storage billing models.", "high",
     ["storage cost:3", "storage class:3", "nearline:3", "coldline:3", "archive storage:3", "archive class:3", "ssd:2", "hdd:2", "long-term storage:3", "physical storage:3", "storage billing:3"]),
    ("3.1", 4, "Data lifecycle management", "Manage data over time with object lifecycle rules, table and partition expiration, retention policies, versioning and garbage collection.", "high",
     ["lifecycle:3", "expiration:3", "retention:2", "delete after:2", "ttl:2", "object versioning:3", "garbage collection:3", "time to live:3", "older than:2"]),
    # 3.2 Planning for using a data warehouse
    ("3.2", 1, "Designing the warehouse data model", "Model data in BigQuery with partitioned and clustered tables, nested and repeated fields, star schemas and avoidance of date-sharded tables.", "high",
     ["star schema:3", "snowflake schema:3", "fact table:3", "dimension table:3", "nested:2", "repeated:2", "struct:2", "partition:2", "clustering:2", "clustered:2", "sharded:2", "wildcard:2", "_table_suffix:3", "schema:1"]),
    ("3.2", 2, "Degree of normalization", "Decide how far to normalize or denormalize, trading join cost and storage against update anomalies.", "medium",
     ["normaliz:3", "denormaliz:3", "nested and repeated:3", "join:1"]),
    ("3.2", 3, "Mapping business requirements to the warehouse", "Translate reporting and analytical requirements into warehouse datasets, tables and refresh processes.", "medium",
     ["data warehouse:2", "enterprise data warehouse:3", "warehouse:1", "analysts:1", "reporting:1"]),
    ("3.2", 4, "Architecture for data access patterns", "Shape tables for their queries: partition pruning, required partition filters, clustering on filter columns and limiting scanned data.", "high",
     ["partition pruning:3", "require_partition_filter:3", "partition filter:3", "filter on:1", "scanned:2", "full table scan:3"]),
    # 3.3 Using a data lake
    ("3.3", 1, "Managing a data lake", "Configure discovery, access and cost controls for a lake on Cloud Storage with BigLake tables, Dataplex and external tables.", "high",
     ["data lake:3", "biglake:2", "external table:3", "federated quer:2", "lake:2"]),
    ("3.3", 2, "Processing data in a data lake", "Process lake data in place with Dataproc, Serverless for Apache Spark, Dataflow or BigQuery external tables.", "medium",
     ["serverless spark:3", "serverless for apache spark:3", "hive:2", "external table:2", "spark sql:2", "query the files:3"]),
    ("3.3", 3, "Monitoring a data lake", "Monitor lake usage, access, data quality and cost with audit logs, Dataplex and Cloud Monitoring.", "low",
     ["lake monitoring:3", "monitor the lake:3", "access logs:2", "storage insights:3"]),
    # 3.4 Designing for a data platform
    ("3.4", 1, "Building a data platform with Dataplex and BigQuery", "Assemble a governed platform from Dataplex (lakes, zones, data quality, profiling), Dataplex Catalog, BigQuery and Cloud Storage.", "high",
     ["dataplex:3", "data platform:3", "lakehouse:3", "zones:2", "auto data quality:3", "data products:3"]),
    ("3.4", 2, "Federated governance for distributed data", "Govern distributed, domain-owned data (data mesh) centrally while teams keep ownership of their data products.", "medium",
     ["federated governance:3", "data mesh:3", "domain team:3", "decentraliz:3", "data ownership:3", "each team:2", "business unit:2", "central governance:3"]),
    # 4.1 Preparing data for visualization
    ("4.1", 1, "Connecting to visualization tools", "Connect BigQuery to Looker, Looker Studio, Connected Sheets and third-party BI tools through native connectors, JDBC or ODBC.", "high",
     ["looker:3", "data studio:3", "tableau:3", "dashboard:2", "visualiz:2", "bi tool:3", "connected sheets:3", "jdbc:2", "odbc:2", "power bi:3"]),
    ("4.1", 2, "Precalculating fields", "Precompute derived fields and aggregates so dashboards query small, fast tables.", "medium",
     ["precalculat:3", "precompute:3", "pre-compute:3", "aggregate table:3", "summary table:3", "pre-aggregat:3", "preaggregat:3"]),
    ("4.1", 3, "BigQuery BI features: BI Engine and materialized views", "Accelerate BI workloads with BI Engine, materialized views and cached results.", "high",
     ["bi engine:3", "materialized view:3", "cached result:3", "query cache:3", "cache:1"]),
    ("4.1", 4, "Troubleshooting poorly performing queries", "Diagnose slow queries with the query plan and execution details, and fix skew, excessive shuffle, SELECT *, and expensive joins or functions.", "high",
     ["slow:2", "query plan:3", "execution detail:3", "explain:1", "shuffle:2", "skew:2", "approx_count_distinct:3", "approximate aggregat:3", "select *:3", "query performance:2", "takes too long:3", "performance:1"]),
    ("4.1", 5, "Securing analytical data: masking, IAM and DLP", "Restrict analytical access with authorized views, row-level security, column-level security with policy tags, dynamic data masking and DLP.", "high",
     ["data masking:3", "dynamic data masking:3", "column-level:3", "policy tag:3", "row-level security:3", "row access polic:3", "authorized view:3", "authorized dataset:3", "masking:2"]),
    # 4.2 Preparing data for AI and ML
    ("4.2", 1, "Feature engineering, training and serving with BigQuery ML", "Prepare features and train, evaluate and serve models with BigQuery ML and Vertex AI, and recognise core ML concepts such as overfitting and evaluation metrics.", "high",
     ["bigquery ml:3", "bqml:3", "create model:3", "ml.predict:3", "ml.evaluate:3", "feature engineering:3", "feature store:3", "tensorflow:2", "vertex ai:2", "neural network:2", "overfit:3", "regulariz:3", "linear regression:3", "logistic regression:3", "machine learning:2", "training data:2", "model:1", "feature:1", "label:1"]),
    ("4.2", 2, "Unstructured data for embeddings and RAG", "Prepare unstructured data for embeddings, vector search and retrieval-augmented generation: chunking, object tables, ML.GENERATE_EMBEDDING and Vertex AI.", "high",
     ["embedding:3", "rag:3", "retrieval-augmented:3", "retrieval augmented:3", "vector search:3", "vector index:3", "generate_embedding:3", "gemini:2", "llm:2", "large language model:3", "chunk:2", "unstructured:2", "object table:3"]),
    # 4.3 Sharing data
    ("4.3", 1, "Defining rules to share data", "Decide who may see which data across teams, projects and organizations, and enforce it with IAM, authorized views and sharing policies.", "medium",
     ["share:2", "sharing:2", "external partner:2", "other teams:2", "another team:2", "cross-project:2", "other organization:2", "partner:1"]),
    ("4.3", 2, "Publishing datasets", "Publish datasets for internal or external consumers, for example as listings or public datasets.", "medium",
     ["publish:2", "public dataset:3", "listing:3"]),
    ("4.3", 3, "Publishing reports and visualizations", "Share reports and dashboards with the right audiences while keeping the underlying data access controlled.", "low",
     ["share the dashboard:3", "share the report:3", "share report:3", "embed:2"]),
    ("4.3", 4, "BigQuery sharing (Analytics Hub)", "Share data at scale through Analytics Hub (BigQuery sharing) exchanges, listings, subscriptions and data clean rooms.", "high",
     ["analytics hub:3", "bigquery sharing:3", "clean room:3", "subscribe:2", "exchange:2"]),
    # 5.1 Optimizing resources
    ("5.1", 1, "Minimizing cost for the business need", "Meet requirements at minimal cost: on-demand versus capacity pricing, bytes processed limits, Spot or preemptible workers and right-sizing.", "high",
     ["cost:2", "minimize cost:3", "reduce cost:3", "lower cost:3", "cost-effective:2", "cheap:2", "spot vm:3", "preemptible:3", "on-demand pricing:3", "bytes processed:3", "bytes billed:3", "maximum_bytes_billed:3", "budget:2"]),
    ("5.1", 2, "Resources for business-critical processes", "Ensure critical data processes have the capacity they need through autoscaling limits, guaranteed capacity and prioritisation.", "medium",
     ["business-critical:3", "business critical:3", "enough resources:3", "guaranteed capacity:3", "autoscal:2", "max_num_workers:3", "maxnumworkers:3", "max workers:3", "workers:1"]),
    ("5.1", 3, "Persistent versus job-based clusters", "Choose between long-lived and ephemeral, job-scoped Dataproc clusters (workflow templates, scheduled deletion, Serverless for Apache Spark).", "high",
     ["ephemeral:3", "job-based:3", "job-scoped:3", "persistent cluster:3", "cluster per job:3", "workflow template:3", "delete the cluster:3", "scheduled deletion:3", "dataproc serverless:3", "dataproc cluster:2"]),
    # 5.2 Designing automation and repeatability
    ("5.2", 1, "Directed acyclic graphs in Cloud Composer", "Author Airflow DAGs for Cloud Composer: operators, sensors, task dependencies, retries and backfills.", "high",
     ["dag:3", "dags:3", "airflow:2", "operator:2", "sensor:3", "task dependenc:3", "backfill:3", "cloud composer:2"]),
    ("5.2", 2, "Scheduling and orchestrating jobs repeatably", "Run recurring jobs reliably and idempotently with scheduled queries, Cloud Scheduler, Composer or Workflows.", "high",
     ["scheduled quer:3", "schedule:2", "cron:3", "cloud scheduler:3", "every day:2", "every hour:2", "daily:1", "nightly:2", "recurring:2", "idempoten:2", "repeatab:3"]),
    # 5.3 Organizing workloads based on business requirements
    ("5.3", 1, "Capacity management with BigQuery editions and reservations", "Manage BigQuery compute with editions, slot reservations, baseline and autoscaling slots, commitments and assignments.", "high",
     ["reservation:3", "slots:2", "slot:2", "editions:3", "enterprise edition:3", "standard edition:3", "commitment:3", "autoscaling slot:3", "assignment:2", "baseline:2", "flat-rate:2"]),
    ("5.3", 2, "Interactive versus batch query jobs", "Run queries at interactive or batch priority according to urgency, and manage concurrency and queuing.", "medium",
     ["batch priority:3", "interactive quer:3", "batch quer:2", "interactive priority:3", "concurrent quer:3", "concurrency:2", "queued:2"]),
    # 5.4 Monitoring and troubleshooting processes
    ("5.4", 1, "Observability of data processes", "Observe pipelines and queries with Cloud Monitoring metrics and alerts, Cloud Logging, audit logs, INFORMATION_SCHEMA and the BigQuery administrative resource charts.", "high",
     ["cloud monitoring:3", "cloud logging:3", "stackdriver:3", "metric:2", "alert:2", "log:1", "logs:1", "audit log:2", "information_schema:3", "resource chart:3", "admin panel:3"]),
    ("5.4", 2, "Monitoring planned usage", "Track usage and spend against plans with billing export, budgets, quota dashboards and slot utilisation.", "medium",
     ["planned usage:3", "billing export:3", "quota usage:3", "usage report:3", "forecast:2", "utilization:2", "utilisation:2"]),
    ("5.4", 3, "Troubleshooting errors, billing issues and quotas", "Resolve failing jobs, permission errors, quota and rate-limit errors, pipeline lag and unexpected billing.", "high",
     ["error:2", "quota:3", "exceeded:3", "rate limit:3", "resourceexhausted:3", "billing:2", "permission denied:2", "access denied:2", "troubleshoot:2", "debug:2", "system lag:3", "backlog:2", "failing:2", "fails:1"]),
    ("5.4", 4, "Managing jobs, queries and compute capacity", "Manage running workloads: inspect, cancel or reprioritise jobs and queries, and adjust reservations.", "medium",
     ["cancel:2", "long-running:2", "long running:2", "stuck:2", "jobs view:3", "running quer:2", "kill:2"]),
    # 5.5 Maintaining awareness of failures and mitigating impact
    ("5.5", 1, "Fault tolerance and managing restarts", "Design jobs to survive failures and restart safely: checkpoints, retries, idempotent writes, snapshots and high availability.", "high",
     ["restart:3", "checkpoint:3", "retry:2", "retries:2", "fault-toleran:3", "fault toleran:3", "zone failure:3", "high availability:2", "highly available:2", "resilien:2"]),
    ("5.5", 2, "Running jobs in multiple regions or zones", "Place jobs and data across zones or regions (regional, dual-region and multi-region resources) to limit the impact of failures.", "high",
     ["multi-region:3", "multiregion:3", "multiple regions:3", "multiple zones:3", "dual-region:3", "regional:2", "zonal:2", "another region:3", "second region:3"]),
    ("5.5", 3, "Preparing for data corruption and missing data", "Recover from corrupted, deleted or missing data with time travel, fail-safe, snapshots, point-in-time recovery and backfills.", "high",
     ["corrupt:3", "accidentally deleted:3", "accidental:2", "time travel:3", "system_time as of:3", "undelete:3", "point-in-time:3", "missing data:3", "fail-safe:3", "restore:2"]),
    ("5.5", 4, "Data replication and failover", "Replicate data and fail over: Cloud SQL high availability and read replicas, cross-region replicas, Memorystore for Redis replication, Bigtable and Spanner replication.", "high",
     ["replication:2", "replicat:2", "failover:3", "fail over:3", "read replica:3", "cross-region replica:3", "standby:3", "redis:2", "high availability configuration:3"]),
]


def concept_id(objective: str, index: int) -> str:
    return f"pde-{objective}-{index}"


def build_concepts(guide: dict) -> list[dict]:
    objectives = {o["code"]: (d, o) for d in guide["domains"] for o in d["objectives"]}
    seen = set()
    out = []
    for order, (code, idx, name, desc, priority, keywords) in enumerate(C):
        d, o = objectives[code]
        if not 1 <= idx <= len(o["considerations"]):
            raise ValueError(f"{code}: consideration {idx} does not exist")
        if (code, idx) in seen:
            raise ValueError(f"{code}: consideration {idx} defined twice")
        seen.add((code, idx))
        out.append({
            "id": concept_id(code, idx),
            "domain": d["number"],
            "objective": code,
            "category": o["title"].rstrip("."),
            "name": name,
            "description": desc,
            "priority": priority,
            "guideStatus": "explicit",
            "guideConsideration": o["considerations"][idx - 1],
            "keywords": keywords,
            "order": order,
        })
    missing = [(c, i + 1) for c, (_, o) in objectives.items() for i in range(len(o["considerations"])) if (c, i + 1) not in seen]
    if missing:
        raise ValueError(f"considerations without a concept: {missing}")
    return out
