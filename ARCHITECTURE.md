# Matillion ELT Architecture & Data Flow (with Kafka, Amazon EMR & Splunk)

Matillion is an **ELT (Extract, Load, Transform)** platform designed for cloud data warehouses (**Amazon Redshift**, **Snowflake**, **BigQuery**, **Databricks**). In enterprise data platforms, Matillion works alongside **Apache Kafka** (real-time streaming), **Amazon EMR (PySpark)** (heavy distributed preprocessing), and **Splunk** (centralized observability & audit logging).

---

## 1. End-to-End Architecture Diagram

```mermaid
flowchart TB
    subgraph Sources["1. Batch & Real-Time Data Sources"]
        S3Raw["Amazon S3 Raw Zone<br/>(raw_orders.csv, raw_customers.csv)"]
        API["REST API / SaaS Sources"]
        Kafka["Apache Kafka / Amazon MSK<br/>(Topic: orders-events)"]
    end

    subgraph BigData["2. Distributed Stream & Batch Processing (Amazon EMR)"]
        EMR["Amazon EMR (PySpark / Spark Streaming)<br/>• Consume Kafka orders-events<br/>• Deduplicate & Cleanse TB-scale files<br/>• Write Partitioned Parquet"]
        S3Curated["Amazon S3 Curated Parquet Zone<br/>(s3://.../curated/orders/)"]
    end

    subgraph Matillion["3. Matillion ETL / Data Productivity Cloud"]
        Orch["Orchestration Job<br/>(orch_orders_elt)"]
        Trans["Transformation Job<br/>(trans_orders_curated)"]
        Vars["Job & Environment Variables<br/>(env_name, load_date, s3_bucket)"]
    end

    subgraph Warehouse["4. Cloud Data Warehouse (Redshift / Snowflake / SQLite)"]
        Stg["Staging Tables<br/>(stg_orders, stg_customers)"]
        Steps["Pushdown SQL Components<br/>Filter → Calculator → Deduplicate → Join → Aggregate"]
        Curated["Curated Star Schema<br/>(dim_customers, fact_orders, fact_orders_monthly)"]
    end

    subgraph Outputs["5. Outputs, Observability & Alerting"]
        S3Out["Amazon S3 Analytics Export<br/>(S3 Unload)"]
        BI["BI / Analytics<br/>(QuickSight / Power BI / Tableau)"]
        SNS["Amazon SNS<br/>Failure Alerts"]
        Splunk["Splunk Enterprise / Splunk Cloud<br/>(HEC / S3 / CloudWatch Logs)<br/>• Matillion Job & Audit Logs<br/>• EMR YARN / Spark Logs<br/>• Kafka Lag & SLA Dashboards"]
    end

    Kafka -->|"Real-Time Stream"| EMR
    S3Raw -->|"Large Batch Files"| EMR
    EMR -->|"Write Optimized Parquet"| S3Curated

    S3Raw -->|"S3 Load Component"| Orch
    S3Curated -->|"S3 Load (COPY) Component"| Orch
    API -->|"API Query Component"| Orch
    Vars -.-> Orch

    Orch -->|"1. Extract & Load"| Stg
    Orch -->|"2. Trigger EMR Step (Optional)"| EMR
    Orch -->|"3. Run Transformation"| Trans
    Trans -->|"4. Execute Pushdown SQL"| Steps
    Stg --> Steps --> Curated
    Orch -->|"5. S3 Unload Component"| S3Out
    Curated --> BI

    Orch -.->|"On Failure Link"| SNS
    Orch -.->|"Job Logs & Metrics (HEC)"| Splunk
    EMR -.->|"Spark / YARN Logs"| Splunk
    Kafka -.->|"Broker & Consumer Lag Logs"| Splunk
```

---

## 2. How Kafka, Amazon EMR, Matillion & Splunk Work Together

1. **Apache Kafka (Real-Time Ingestion):**
   - Captures continuous order/clickstream events (`orders-events` topic) with low latency and decouples producers from downstream consumers.
2. **Amazon EMR (PySpark Distributed Preprocessing):**
   - Consumes Kafka streams (Spark Structured Streaming) and processes heavy/unstructured or multi-terabyte batch files from S3 Raw Zone.
   - Outputs clean, partitioned **Snappy Parquet** to `s3://.../curated/orders/`, which is much faster and cheaper to load into Redshift/Snowflake than raw CSV/JSON.
   - *Note:* Matillion Orchestration can also trigger an **EMR Run Step** component directly before loading!
3. **Matillion ETL (Orchestration + Warehouse Pushdown):**
   - **Orchestration Job (`orch_orders_elt`):** Runs `S3 Load` (`COPY` into `stg_orders` and `stg_customers`), invokes `Run Transformation`, and exports results via `S3 Unload`.
   - **Transformation Job (`trans_orders_curated`):** Compiles visual components (`Filter` → `Calculator` → `Rank` → `Join` → `Aggregate`) into **Pushdown SQL** executed directly on Redshift/Snowflake compute.
4. **Splunk (Centralized Observability & SLA Monitoring):**
   - Collects **Matillion API/job audit logs** (via Splunk HTTP Event Collector / CloudWatch), **Amazon EMR Spark/YARN logs**, and **Kafka consumer lag metrics**.
   - Data engineers use Splunk dashboards to search failed job IDs, track row-count drops, and alert on SLA breaches.
