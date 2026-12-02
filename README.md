# Indonesia E-Commerce: Sales, Shipping & RFM Customer Segmentation

Two Kaggle datasets, two lenses on Indonesian online retail: a marketplace order dataset for **sales and shipping behaviour**, and a small relational dataset with customer IDs for **RFM customer segmentation** - who is loyal, who is drifting away, and who has already churned.

| Part | Dataset | Period | Size |
|---|---|---|---|
| A. Sales & Shipping | [Indonesia E-Commerce Sales & Shipping 2023-2025](https://www.kaggle.com/datasets/bakitacos/indonesia-e-commerce-sales-and-shipping-20232025) - BakiTacos | Dec 2023 - Nov 2025 | 20,848 orders |
| B. RFM Segmentation | [Indonesian E-Commerce Dataset (Educational Sample)](https://www.kaggle.com/datasets/bprasetyo/indonesian-ecommerce) - Budhi Prasetyo | Jan 2024 - Nov 2025 | 105 customers, 226 orders |

**Why two datasets?** The marketplace dataset is order-level data with no customer identifier at all (a privacy-driven design), so repeat-purchase behaviour and RFM cannot be computed from it. The second dataset does carry customer IDs. Each part states its own scope; no figure mixes the two datasets.

## Key findings

**Part A - Sales & Shipping**
- 20,848 orders; **86.0% completed**, 13.6% cancelled; completed revenue **Rp 1,051,466,307** with an average order value of Rp 58,646 (median Rp 26,000).
- Demand peaks in **August 2024** (1,293 orders) and is Java-centric: the top 3 provinces (West Java, Central Java, East Java) take **64.8%** of completed orders across 34 provinces and 424 destination cities.
- The catalogue is household goods, led by *Celengan* (money boxes, 5,207 completed orders).
- **COD is 55.3%** of all payments - cash on delivery still rules Indonesian checkout.
- **SPX Express carries 90.1%** of orders. Buyers paid Rp 0 shipping on **65.0%** of completed orders, and platform/seller subsidies absorb **71.7%** of the estimated shipping cost (buyers pay on average Rp 4,846 against an estimated Rp 17,296). Free shipping here is a structural subsidy, not a marginal promo.
- The top cancellation reason is the buyer changing their mind (662 orders) - consistent with low-commitment COD checkout. Returns are rare (0.88% of completed orders) and discounts almost absent (0.6% of completed orders), so this store competes on shipping subsidy rather than price cuts.

**Part B - RFM Segmentation** (87 customers with valid orders, snapshot 1 Dec 2025)

| Segment | Customers | Customer share | Revenue share | Avg recency | Avg frequency | Avg monetary |
|---|---|---|---|---|---|---|
| Champions | 11 | 12.6% | 19.0% | 26 days | 3.0 | Rp 284,636 |
| Loyal Customers | 42 | 48.3% | 45.0% | 120 days | 2.0 | Rp 176,214 |
| At Risk | 17 | 19.5% | 18.6% | 233 days | 2.0 | Rp 180,000 |
| Can't Lose Them | 14 | 16.1% | 15.6% | 291 days | 2.0 | Rp 183,571 |
| Lost | 3 | 3.4% | 1.7% | 660 days | 1.0 | Rp 94,000 |

- **Champions + Loyal Customers are 60.9% of the base and hold 64.0% of revenue** (Rp 10,532,000 of Rp 16,444,000).
- **39.1% of customers are drifting or gone** (At Risk + Can't Lose Them + Lost). The 31 customers in At Risk and Can't Lose Them are the cheapest revenue to defend: they spent like loyalists but have been silent for 233-291 days.

## Charts (generated from the analysis, not illustrations)

![Monthly trend](charts/a_monthly_trend.png)
![Top provinces](charts/a_top_provinces.png)
![Payment methods](charts/a_payment_methods.png)
![Couriers](charts/a_couriers.png)
![Customers per segment](charts/b_segment_customers.png)
![Revenue share per segment](charts/b_segment_revenue.png)
![RFM heatmap](charts/b_rfm_heatmap.png)

## Method

**Part A.** Raw status strings are normalised (long "received, return window open until..." variants count as completed). 1,980 rows without an order timestamp stay in the totals but are excluded from time-based analysis. Courier names are extracted from the free-text shipping option. Category counts split multi-category orders.

**Part B.** Valid purchases are all non-cancelled orders (*selesai*, *dibayar*, *dikirim*). Recency is measured against a snapshot of 1 Dec 2025 (last order date + 1 day). Classic quintile scoring breaks on a sample this small (frequency only takes the values 1, 2, 3), so R/F/M scores use **percentile ranks mapped to the standard 1-5 scale**, and segment assignment uses the standard RFM rule table (Champions, Loyal Customers, At Risk, Can't Lose Them, Lost, and the rest).

**Recommended actions per segment** are detailed in the notebook: protect Champions without discounting, give Loyal Customers membership perks and staple bundles, run a 30-day win-back for At Risk, treat Can't Lose Them as the highest-urgency outreach list, and keep Lost on cheap automated promos only.

## Limitations

- Part A reflects one marketplace store profile (household goods); category findings do not generalise to all Indonesian e-commerce.
- Part B is a small educational sample (105 registered customers, 182 valid orders). Its segments demonstrate the RFM method faithfully but are not market-scale statistics.
- The two datasets cover different stores and slightly different periods; they are analysed side by side, never merged.

## Run it

- **On Kaggle:** run the published notebook, [Indonesia E-Commerce: Sales, Shipping & RFM](https://www.kaggle.com/code/andikapratamazaid/indonesia-e-commerce-sales-shipping-rfm) (both datasets above attached; the loader searches `/kaggle/input/**` automatically).
- **Locally:** place `all_months_clean.csv` under `data/baki/` and the four CSVs under `data/bpras/`, then run the notebook, or run `python3 analysis.py` to regenerate every chart and the numbers in `outputs/findings.json`.

## Files

- `notebooks/indonesia_ecommerce_sales_shipping_rfm.ipynb` - the executed notebook (all outputs embedded)
- `analysis.py` - script version that regenerates charts, `outputs/*.csv`, and `outputs/findings.json`
- `charts/` - chart PNGs used in this README
- `outputs/` - segment profile, per-customer RFM table, courier stats, monthly trend

## Data sources and licences

- BakiTacos, *Indonesia E-Commerce Sales & Shipping 2023-2025*, Kaggle, CC BY-SA 4.0
- Budhi Prasetyo, *Indonesian E-Commerce Dataset (Educational Sample)*, Kaggle
