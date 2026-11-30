#!/usr/bin/env python3
"""Builds notebooks/indonesia_ecommerce_sales_shipping_rfm.ipynb"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "notebooks"); os.makedirs(OUT, exist_ok=True)
cells = []
def md(src): cells.append({"cell_type": "markdown", "metadata": {}, "source": src})
def code(src): cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src})

md("""# Indonesia E-Commerce: Sales, Shipping & RFM Customer Segmentation

**Two Kaggle datasets, two lenses on Indonesian online retail.**

| Part | Dataset | What it answers |
|---|---|---|
| A. Sales & Shipping | [Indonesia E-Commerce Sales & Shipping 2023-2025](https://www.kaggle.com/datasets/bakitacos/indonesia-e-commerce-sales-and-shipping-20232025) by BakiTacos | What sells, where it ships, which couriers carry it, how buyers pay, and why orders get cancelled |
| B. RFM Segmentation | [Indonesian E-Commerce Dataset (Educational Sample)](https://www.kaggle.com/datasets/bprasetyo/indonesian-ecommerce) by Budhi Prasetyo | Who the loyal customers are, who is slipping away, and who has already churned |

**Why two datasets?** The marketplace sales-and-shipping dataset is order-level data with no customer identifier at all (a privacy-driven design), so customer-level RFM cannot be computed from it. The second dataset is a small relational sample (customers, orders, order details, products) that does carry customer IDs. Each part below states its own scope and limits honestly.

**Key results**
- Part A: 20,848 orders (Dec 2023 - Nov 2025), 86.0% completed, Rp 1.05 billion completed revenue; SPX Express carries 90.1% of orders and COD is 55.3% of payments.
- Part B: of 87 customers with valid orders, Champions + Loyal Customers are 60.9% of customers and hold 64.0% of revenue, while 39.1% of customers sit in At Risk, Can't Lose Them, or Lost segments.""")

md("""## Setup""")
code("""import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option('display.width', 200)
plt.rcParams.update({'figure.dpi': 110, 'font.size': 10})

def find_file(name, local):
    hits = sorted(glob.glob(f'/kaggle/input/**/{name}', recursive=True))
    if hits:
        return hits[0]
    for base in ['.', '..', '../..']:
        hits = sorted(glob.glob(f'{base}/**/{name}', recursive=True))
        if hits:
            return hits[0]
    return local

A_PATH = find_file('all_months_clean.csv', 'data/baki/all_months_clean.csv')
B_DIR_HIT = find_file('pelanggan.csv', 'data/bpras/pelanggan.csv')
B_DIR = B_DIR_HIT.rsplit('/', 1)[0]
print('Part A file:', A_PATH)
print('Part B dir :', B_DIR)""")

md("""---
# Part A - Sales & Shipping (marketplace orders, Dec 2023 - Nov 2025)""")
code("""a = pd.read_csv(A_PATH, sep=';', low_memory=False)
print('shape:', a.shape)
a.head(3)""")
code("""# --- Cleaning -------------------------------------------------------------
# 1,980 rows have no order timestamp; they stay in the totals but are
# excluded from every time-based analysis.
# Raw status strings contain long 'received, return window open until ...'
# variants; they are all completed deliveries.
a['order_time'] = pd.to_datetime(a['Waktu Pesanan Dibuat'], errors='coerce')
print('rows without timestamp:', a['order_time'].isna().sum())

def map_status(s):
    if s == 'Batal':
        return 'Cancelled'
    if s == 'Selesai' or str(s).startswith('Pesanan diterima'):
        return 'Completed'
    return 'In transit'

a['status_clean'] = a['Status Pesanan'].map(map_status)
print(a['status_clean'].value_counts())
print('completion rate: %.1f%% | cancellation rate: %.1f%%' % (
    100 * (a['status_clean'] == 'Completed').mean(),
    100 * (a['status_clean'] == 'Cancelled').mean()))

comp = a[a['status_clean'] == 'Completed'].copy()
print('completed revenue: Rp {:,.0f}'.format(comp['Total Pembayaran'].sum()))
print('AOV: Rp {:,.0f} | median order: Rp {:,.0f}'.format(
    comp['Total Pembayaran'].mean(), comp['Total Pembayaran'].median()))""")

md("""## A1. Monthly trend - peak in August 2024""")
code("""t = a.dropna(subset=['order_time']).copy()
t['month'] = t['order_time'].dt.to_period('M').dt.to_timestamp()
orders_m = t.groupby('month').size().rename('orders')
revenue_m = (t[t['status_clean'] == 'Completed']
             .groupby('month')['Total Pembayaran'].sum().rename('revenue'))
trend = pd.concat([orders_m, revenue_m], axis=1).fillna(0)
print(trend.loc[trend['orders'].idxmax()].rename('peak month'))

fig, ax1 = plt.subplots(figsize=(9, 3.8))
ax1.plot(trend.index, trend['orders'], color='#2b6cb0', lw=2, marker='o', ms=3)
ax1.set_ylabel('Orders'); ax1.grid(axis='y', alpha=.3)
ax2 = ax1.twinx()
ax2.bar(trend.index, trend['revenue'] / 1e6, width=22, color='#f6ad55', alpha=.75)
ax2.set_ylabel('Revenue (Rp million)')
ax1.set_title('Monthly orders and completed revenue')
plt.show()""")

md("""## A2. Where orders go, and what sells
The top 3 destination provinces (West Java, Central Java, East Java) absorb about two thirds of completed orders - a Java-centric demand profile. The catalogue is household goods, led by *Celengan* (money boxes).""")
code("""prov = (comp.groupby('Provinsi')
        .agg(orders=('order_id', 'count'), revenue=('Total Pembayaran', 'sum'))
        .sort_values('orders', ascending=False))
print('top-3 province share of completed orders: %.1f%%'
      % (100 * prov.head(3)['orders'].sum() / len(comp)))
prov.head(10).iloc[::-1].plot.barh(y='orders', color='#2b6cb0', figsize=(8.5, 4.2),
                                  title='Top 10 destination provinces (completed orders)', legend=False)
plt.xlabel('Orders'); plt.show()

cats = comp.assign(cat=comp['product_categories'].str.split(', ')).explode('cat')
catc = cats['cat'].value_counts()
catc.head(10).iloc[::-1].plot.barh(color='#38a169', figsize=(8.5, 4.2),
                                   title='Top 10 product categories (completed orders)')
plt.xlabel('Orders'); plt.show()""")

md("""## A3. How buyers pay - COD still rules
55.3% of all orders are cash on delivery. Prepaid incentives would need to beat a very strong cash habit.""")
code("""pay = a['Metode Pembayaran'].value_counts(normalize=True).head(6) * 100
pay.iloc[::-1].plot.barh(color='#805ad5', figsize=(8, 3.6), title='Payment method share (all orders, %)')
plt.xlabel('% of orders'); plt.show()
print(pay.round(1))""")

md("""## A4. Shipping - one courier carries almost everything, and shipping is mostly free for the buyer
SPX Express handles 90.1% of orders. On completed orders the buyer paid Rp 0 shipping in 65.0% of cases; platform/seller subsidies cover 71.7% of the estimated shipping cost, so free shipping is a structural subsidy, not a marginal promo.""")
code("""def courier(s):
    s = str(s)
    for k in ['SPX', 'J&T', 'JNE', 'GrabExpress', 'GoSend', 'AnterAja', 'SiCepat', 'Pos']:
        if k.lower() in s.lower():
            return {'SPX': 'SPX Express', 'J&T': 'J&T Express'}.get(k, k)
    return 'Other'

a['courier'] = a['Opsi Pengiriman'].map(courier)
cs = (a.groupby('courier')
      .agg(orders=('order_id', 'count'),
           cancel_rate=('status_clean', lambda s: round(100 * (s == 'Cancelled').mean(), 1)),
           avg_ship_paid=('Ongkos Kirim Dibayar oleh Pembeli', 'mean'),
           avg_ship_est=('Perkiraan Ongkos Kirim', 'mean'))
      .sort_values('orders', ascending=False))
print(cs)
cs.head(7).iloc[::-1].plot.barh(y='orders', color='#dd6b20', figsize=(8.5, 4.0),
                                title='Orders by courier (all orders)', legend=False)
plt.xlabel('Orders'); plt.show()

paid = comp['Ongkos Kirim Dibayar oleh Pembeli']
est = comp['Perkiraan Ongkos Kirim']
sub = comp['Estimasi Potongan Biaya Pengiriman']
print('free shipping (buyer paid 0): %.1f%% of completed orders' % (100 * (paid == 0).mean()))
print('avg shipping paid by buyer: Rp {:,.0f} vs estimated cost Rp {:,.0f}'.format(paid.mean(), est.mean()))
print('subsidy share of estimated shipping cost: %.1f%%' % (100 * sub.sum() / est.sum()))""")

md("""## A5. Cancellations and returns
13.6% of orders are cancelled; the single biggest recorded reason is the buyer changing their mind. Returns are rare (0.88% of completed orders contain a returned item), and discounts are almost absent (0.6% of completed orders), so this store competes on free shipping rather than price cuts.""")
code("""cr = (a.loc[a['status_clean'] == 'Cancelled', 'Alasan Pembatalan']
      .fillna('(missing)').value_counts().head(6))
print(cr)
print('orders with a returned item: %.2f%% of completed' % (100 * (comp['total_returned_qty'] > 0).mean()))
print('orders with a discount: %.1f%% of completed' % (100 * (comp['Total Diskon'] > 0).mean()))""")

md("""---
# Part B - RFM Customer Segmentation (relational sample, Jan 2024 - Nov 2025)

**Scope, stated plainly:** this dataset is an educational sample - 105 registered customers and 226 orders. The RFM pipeline below is the full production method (snapshot, scoring, segment rules, revenue profiling); the segment sizes illustrate the method on a small sample and should not be read as market-scale statistics.""")
code("""p = pd.read_csv(f'{B_DIR}/pelanggan.csv')
o = pd.read_csv(f'{B_DIR}/orders.csv')
d = pd.read_csv(f'{B_DIR}/detil_order.csv')
pr = pd.read_csv(f'{B_DIR}/produk.csv')
o['tanggal'] = pd.to_datetime(o['tanggal'])
print('customers:', p.shape, '| orders:', o.shape, '| order lines:', d.shape, '| products:', pr.shape)
print(o['status'].value_counts())""")
code("""# Valid purchases = every non-cancelled order (selesai/dibayar/dikirim are
# paid, real purchases; dibatalkan never happened commercially).
valid = o[o['status'] != 'dibatalkan'].copy()
snapshot = o['tanggal'].max() + pd.Timedelta(days=1)
print('valid orders:', len(valid), '| snapshot date:', snapshot.date())

rfm = (valid.groupby('pelanggan_id')
       .agg(recency=('tanggal', lambda s: (snapshot - s.max()).days),
            frequency=('order_id', 'count'),
            monetary=('total', 'sum'))
       .reset_index())
print('customers with valid orders:', len(rfm))
rfm.describe().round(1)""")
md("""### Scoring
Classic quintile scoring breaks on a sample this small (frequency only takes the values 1, 2, 3), so scores use **percentile ranks** mapped onto the familiar 1-5 scale. The segment rules that follow are the standard RFM rules used with quintile scores.""")
code("""def pct_score(series, invert=False):
    r = series.rank(pct=True)
    if invert:
        r = 1 - r + (1 / len(series))
    return np.clip(np.ceil(r * 5), 1, 5).astype(int)

rfm['R_score'] = pct_score(rfm['recency'], invert=True)
rfm['F_score'] = pct_score(rfm['frequency'])
rfm['M_score'] = pct_score(rfm['monetary'])
rfm['RFM_score'] = rfm['R_score'].astype(str) + rfm['F_score'].astype(str) + rfm['M_score'].astype(str)

def segment(row):
    R, F = row['R_score'], row['F_score']
    if R >= 4 and F >= 4: return 'Champions'
    if R >= 3 and F >= 3: return 'Loyal Customers'
    if R >= 4 and F >= 2: return 'Potential Loyalists'
    if R >= 4 and F == 1: return 'New Customers'
    if R == 3: return 'Promising'
    if R == 2 and F >= 3: return 'At Risk'
    if R == 2: return 'About to Sleep'
    if R == 1 and F >= 3: return "Can't Lose Them"
    if R == 1 and F == 2: return 'Hibernating'
    return 'Lost'

rfm['segment'] = rfm.apply(segment, axis=1)
print(rfm['segment'].value_counts())""")
code("""prof = (rfm.groupby('segment')
        .agg(customers=('pelanggan_id', 'count'), avg_recency=('recency', 'mean'),
             avg_frequency=('frequency', 'mean'), avg_monetary=('monetary', 'mean'),
             revenue=('monetary', 'sum')))
prof['customer_share_%'] = (100 * prof['customers'] / prof['customers'].sum()).round(1)
prof['revenue_share_%'] = (100 * prof['revenue'] / prof['revenue'].sum()).round(1)
prof.sort_values('revenue', ascending=False).round(0)""")
code("""prof.sort_values('customers').plot.barh(y='customers', color='#2b6cb0', figsize=(8.5, 4.4),
                                       title='Customers per RFM segment', legend=False)
plt.xlabel('Customers'); plt.show()

prof.sort_values('revenue_share_%').plot.barh(y='revenue_share_%', color='#38a169', figsize=(8.5, 4.4),
                                              title='Revenue share per RFM segment (%)', legend=False)
plt.xlabel('% of revenue'); plt.show()

hm = (rfm.pivot_table(index='R_score', columns='F_score', values='monetary', aggfunc='mean')
      .reindex(index=[5, 4, 3, 2, 1]))
fig, ax = plt.subplots(figsize=(6.5, 5))
im = ax.imshow(hm.fillna(0), cmap='YlGnBu')
ax.set_xticks(range(len(hm.columns))); ax.set_xticklabels(hm.columns)
ax.set_yticks(range(len(hm.index))); ax.set_yticklabels(hm.index)
ax.set_xlabel('F score'); ax.set_ylabel('R score')
ax.set_title('Average monetary (Rp) by R and F score')
for i in range(len(hm.index)):
    for j in range(len(hm.columns)):
        v = hm.iloc[i, j]
        if pd.notna(v):
            ax.text(j, i, f'{v:,.0f}', ha='center', va='center', fontsize=8)
fig.colorbar(im, shrink=.85); plt.show()""")

md("""## What the segments say, and what to do with each

| Segment | Customers | Revenue share | Reading | Recommended action |
|---|---|---|---|---|
| Champions | 11 | 19.0% | Bought ~26 days ago on average, 3 orders each, highest spend | Protect them: early access, loyalty points, ask for reviews and referrals; do not waste discounts on them |
| Loyal Customers | 42 | 45.0% | The revenue backbone: almost half the customers and almost half the money | Membership perks, staple bundles (noodles, drinks, baby care), keep stock availability high |
| At Risk | 17 | 18.6% | Used to buy regularly, last order ~233 days ago | Win-back within 30 days: personal voucher, reminder of their usual staples |
| Can't Lose Them | 14 | 15.6% | Spent like loyalists (avg Rp 183,571) but silent for ~291 days | Highest urgency: direct outreach with a strong offer before they lapse into Lost |
| Lost | 3 | 1.7% | One order, ~660 days ago | Cheap automated broadcast promo only; spend effort elsewhere |

Champions + Loyal Customers are 60.9% of the customer base holding 64.0% of revenue, but 39.1% of customers (At Risk + Can't Lose Them + Lost) are already drifting or gone - on a base this small, the 31 customers in At Risk and Can't Lose Them are the cheapest revenue to defend.

---
## Conclusions
1. **Demand is Java-centric and COD-driven** (Part A): the top 3 provinces take ~65% of completed orders and 55.3% of payments are cash on delivery.
2. **Logistics is a single-courier, subsidised system**: SPX Express carries 90.1% of orders, buyers pay Rp 0 shipping on 65.0% of completed orders, and subsidies absorb 71.7% of estimated shipping cost. Any change in platform shipping subsidies hits this store's economics immediately.
3. **Cancellations (13.6%) are mostly buyer-driven** - 'changed my mind' is the top reason - which pairs with the COD finding: low-commitment checkout is easy to abandon.
4. **Loyalty is concentrated** (Part B): a 60.9% loyal core produces 64.0% of revenue, while a 39.1% drifting tail needs win-back before it becomes churn.

## Limitations
- Part A reflects one marketplace store profile (household goods); category findings do not generalise to all Indonesian e-commerce.
- Part A has no customer identifier, so repeat purchase behaviour cannot be measured there - that is exactly why Part B exists.
- Part B is a small educational sample (105 customers, 182 valid orders, frequency only 1-3). Its segments demonstrate the RFM method faithfully but are not market statistics.
- The two datasets cover different periods (Dec 2023-Nov 2025 and Jan 2024-Nov 2025) and different stores; no figure mixes the two.

## Data sources
- BakiTacos, *Indonesia E-Commerce Sales & Shipping 2023-2025*, Kaggle (CC BY-SA 4.0)
- Budhi Prasetyo, *Indonesian E-Commerce Dataset (Educational Sample)*, Kaggle""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                  "language_info": {"name": "python", "version": "3"}},
      "nbformat": 4, "nbformat_minor": 5}
path = os.path.join(OUT, "indonesia_ecommerce_sales_shipping_rfm.ipynb")
json.dump(nb, open(path, "w"), indent=1, ensure_ascii=False)
print("built", path, "cells:", len(cells))
