# Executive Business Case: Marketplace Unit Economics & Churn Turnaround
**Prepared by:** Tarun Tiwari | BCA (Data Analytics) & MBA Candidate  
**Dataset:** Olist Brazilian E-Commerce (99,441 orders | 96,096 unique customers)

---

## 1. Situation & Financial Diagnosis
While top-line realized GMV reached **$13.22M** across **93,358 delivered customers**, customer-level unit economics reveal a net-negative acquisition loop:
* **Severe Single-Order Churn:** **97.00%** of delivered customers place only one order (**3.00%** repeat purchase rate).
* **Net LTV Deficit:** Under modeled marketplace assumptions (25% blended product gross margin, 15% freight subsidy drag, and $35.00 blended CAC), average lifetime contribution margin (**$31.87**) leaves a **-$3.13 net deficit per acquired customer** (approximately **-$291.9K** aggregate portfolio loss).

## 2. Root-Cause Validation (Statistical & Behavioral)
* **Logistics SLA Breaches Drive Dissatisfaction:** On-time orders average **4.29 / 5.0 stars**, while delayed deliveries (7.83K orders) collapse to **2.57 / 5.0 stars**, with 1–2 star detractors spiking from ~9.2% to ~54.1% (p < 0.0001 via Chi-Square and Mann-Whitney U tests).
* **Misallocated Retention Spend:** Applying blanket discounts to all one-time buyers wastes margin on low-AOV orders and fails to address operationally burned detractors who need fulfillment reliability rather than coupons.

## 3. Strategic Turnaround Roadmap
1. **Targeted Second-Order Voucher (`High-Value One-Timers`):**
   * **Action:** Deploy a pay-on-conversion **$13–$15 second-order voucher** exclusively to the **17,905 High-Value One-Timers** (high AOV, positive initial CSAT) within 30 days of delivery.
   * **Modeled Impact:** In the interactive Power BI What-If simulator, a **$13 voucher** at **16% repeat conversion lift** yields **$194.11K** in projected incremental campaign profit (while a conservative $15 / 12% lift baseline remains strongly margin-accretive).
2. **Seller SLA Enforcement & 3PL Routing:**
   * **Action:** Penalize chronic late-shipping merchants in high-delay categories and long-haul non-SP corridors to reduce late deliveries by **40%**, mitigating support drag and restoring repeat-purchase trust among **15.05K SLA-burned detractors**.