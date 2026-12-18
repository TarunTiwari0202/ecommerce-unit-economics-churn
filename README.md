# E-Commerce Unit Economics, SLA Root-Cause & Churn Optimization

An end-to-end data analytics and business strategy project auditing **99,441 commercial orders across 96,096 unique customers** (Olist marketplace dataset) to diagnose a **-$3.13 net LTV deficit per customer** and model a targeted retention and logistics turnaround.

## Key Business Findings
* **Top-Line GMV vs. Bottom-Line Reality:** **$13.22M** in realized GMV masks a **97.00%** single-order churn rate (**3.00%** repeat purchase rate).
* **Unit Economics Deficit:** At a 25% blended product gross margin, 15% freight subsidy drag, and $35.00 blended CAC, average lifetime contribution margin (**$31.87**) results in a **-$3.13 net loss per customer**.
* **Root Cause (Logistics SLA Breaches):** Delayed deliveries (**7.83K** orders) drop customer ratings from **4.29** to **2.57 stars**, driving a steep spike in 1–2 star detractors (*p < 0.0001*, Chi-Square & Mann-Whitney U).
* **Targeted Turnaround:** Focusing a pay-on-conversion **$13–$15 voucher** exclusively on **17,905 High-Value One-Timers** generates **$194.11K** in projected incremental profit at a $13 voucher / 16% conversion lift scenario in the interactive Power BI simulator.

---

## Repository Structure
ecommerce-unit-economics-churn/
├── data/
│   ├── raw/                                 # Original 9 CSVs (ignored in .gitignore)
│   └── processed/                           # Cleaned analytical tables / star schema exports
├── sql/
│   ├── 01_schema_setup.sql                  # CREATE TABLE statements with primary/foreign keys
│   ├── 02_data_cleaning.sql                 # Deduplication, null handling, delivery SLA flags
│   └── 03_kpi_queries.sql                   # Cohort retention, RFM base, unit economics views
├── notebooks/
│   ├── 01_eda_and_data_quality.ipynb
│   ├── 02_cohort_and_rfm_segmentation.ipynb
│   ├── 03_churn_prediction_model.ipynb
│   └── 04_unit_economics_simulation.ipynb
├── dashboard/
│   └── unit_economics_churn.pbix
├── presentation/
│   └── Executive_Business_Case.pdf
├── requirements.txt
└── README.md