# Matillion ELT Data Warehouse Project

An end-to-end **Data Engineering** project demonstrating **Matillion's ELT Architecture** (Orchestration Jobs + Transformation Pushdown SQL + S3 Staging + Cloud Data Warehouse).

---

## 1. Architecture & Flow
See [ARCHITECTURE.md](file:///c:/Users/sadhu.LAPTOP-787D1PFV/OneDrive/Documents/AntiGravity-projects/matillion-elt-data-warehouse/ARCHITECTURE.md) for the Mermaid diagram and detailed explanation of:
- **Orchestration Job** ([matillion_jobs/orch_orders_elt.json](file:///c:/Users/sadhu.LAPTOP-787D1PFV/OneDrive/Documents/AntiGravity-projects/matillion-elt-data-warehouse/matillion_jobs/orch_orders_elt.json)): `Start` → `S3 Load (orders)` → `S3 Load (customers)` → `Run Transformation` → `S3 Unload` → `End Success` (with `SNS Message` on failure).
- **Transformation Job** ([matillion_jobs/trans_orders_curated.json](file:///c:/Users/sadhu.LAPTOP-787D1PFV/OneDrive/Documents/AntiGravity-projects/matillion-elt-data-warehouse/matillion_jobs/trans_orders_curated.json)): `Table Input` → `Filter` → `Calculator` → `Rank` (deduplicate) → `Join` → `Aggregate` → `fact_orders` & `fact_orders_monthly`.
- **Pushdown SQL** ([sql/02_transformation_pushdown.sql](file:///c:/Users/sadhu.LAPTOP-787D1PFV/OneDrive/Documents/AntiGravity-projects/matillion-elt-data-warehouse/sql/02_transformation_pushdown.sql)): Exact CTE SQL executed on the warehouse.

---

## 2. Run & Test Locally (Zero AWS Cost)

```powershell
cd matillion-elt-data-warehouse
python -m unittest discover -s tests -v
python -m src.matillion_runner
```

---

## 3. Deploy AWS Staging & Alerting (Optional)
```powershell
cd matillion-elt-data-warehouse\terraform
terraform init
terraform validate
terraform plan
```
