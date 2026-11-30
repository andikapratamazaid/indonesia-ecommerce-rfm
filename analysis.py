#!/usr/bin/env python3
"""Indonesia E-Commerce: Sales, Shipping & RFM Segmentation.
Part A: bakitacos/indonesia-e-commerce-sales-and-shipping-20232025 (order-level, no customer ID)
Part B: bprasetyo/indonesian-ecommerce (relational, with customer ID) -> RFM
Generates charts/*.png, outputs/*.csv and outputs/findings.json with real numbers.
"""
import json, os, re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.join(BASE, "charts"); OUT = os.path.join(BASE, "outputs")
os.makedirs(CH, exist_ok=True); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.titlesize": 12,
                     "axes.titleweight": "bold", "axes.edgecolor": "#999999"})
F = {}

def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(CH, name), bbox_inches="tight"); plt.close(fig)
    print("chart:", name)

# ============================ PART A =========================================
a = pd.read_csv(os.path.join(BASE, "data/baki/all_months_clean.csv"), sep=";", low_memory=False)
F["A_rows_raw"] = int(len(a))
a["order_time"] = pd.to_datetime(a["Waktu Pesanan Dibuat"], errors="coerce")
F["A_rows_no_timestamp"] = int(a["order_time"].isna().sum())

def map_status(s):
    if s == "Batal": return "Cancelled"
    if s == "Selesai" or str(s).startswith("Pesanan diterima"): return "Completed"
    return "In transit"
a["status_clean"] = a["Status Pesanan"].map(map_status)
F["A_status"] = {k: int(v) for k, v in a["status_clean"].value_counts().items()}
F["A_cancel_rate_pct"] = round(100 * (a["status_clean"] == "Cancelled").mean(), 1)
F["A_completion_rate_pct"] = round(100 * (a["status_clean"] == "Completed").mean(), 1)

comp = a[a["status_clean"] == "Completed"].copy()
F["A_completed_orders"] = int(len(comp))
F["A_completed_revenue_idr"] = int(comp["Total Pembayaran"].sum())
F["A_aov_idr"] = int(comp["Total Pembayaran"].mean())
F["A_median_order_idr"] = int(comp["Total Pembayaran"].median())
F["A_provinces"] = int(a["Provinsi"].nunique()); F["A_cities"] = int(a["Kota/Kabupaten"].nunique())
F["A_period"] = [str(a["order_time"].min().date()), str(a["order_time"].max().date())]

# monthly trend (timestamped rows only)
t = a.dropna(subset=["order_time"]).copy(); t["month"] = t["order_time"].dt.to_period("M").dt.to_timestamp()
mo = t.groupby("month").size().rename("orders")
mr = t[t["status_clean"] == "Completed"].groupby("month")["Total Pembayaran"].sum().rename("revenue")
trend = pd.concat([mo, mr], axis=1).fillna(0)
trend.to_csv(os.path.join(OUT, "monthly_trend.csv"))
peak = trend["orders"].idxmax()
F["A_peak_month"] = str(peak.date()); F["A_peak_orders"] = int(trend.loc[peak, "orders"])
fig, ax1 = plt.subplots(figsize=(9, 3.8))
ax1.plot(trend.index, trend["orders"], color="#2b6cb0", lw=2, marker="o", ms=3, label="Orders (all)")
ax1.set_ylabel("Orders"); ax1.grid(axis="y", alpha=.3)
ax2 = ax1.twinx(); ax2.bar(trend.index, trend["revenue"] / 1e6, width=22, color="#f6ad55", alpha=.75, label="Revenue (completed)")
ax2.set_ylabel("Revenue (Rp million)")
ax1.set_title("Monthly orders and completed revenue, Dec 2023 to Nov 2025")
save(fig, "a_monthly_trend.png")

# provinces
prov = comp.groupby("Provinsi").agg(orders=("order_id", "count"), revenue=("Total Pembayaran", "sum")).sort_values("orders", ascending=False)
prov.head(15).to_csv(os.path.join(OUT, "top_provinces.csv"))
top3 = prov.head(3)["orders"].sum()
F["A_top3_province_share_pct"] = round(100 * top3 / len(comp), 1)
F["A_top_province"] = prov.index[0]; F["A_top_province_orders"] = int(prov.iloc[0]["orders"])
fig, ax = plt.subplots(figsize=(8.5, 4.4))
p10 = prov.head(10).iloc[::-1]
ax.barh(p10.index.str.title(), p10["orders"], color="#2b6cb0")
ax.set_title("Top 10 destination provinces (completed orders)"); ax.set_xlabel("Orders")
for i, v in enumerate(p10["orders"]): ax.text(v + 30, i, f"{v:,}", va="center", fontsize=9)
save(fig, "a_top_provinces.png")

# categories (split multi-category strings, order counts)
cats = comp.assign(cat=comp["product_categories"].str.split(", ")).explode("cat")
catc = cats["cat"].value_counts()
catc.head(15).to_csv(os.path.join(OUT, "top_categories.csv"))
F["A_top_category"] = catc.index[0]; F["A_top_category_orders"] = int(catc.iloc[0])
fig, ax = plt.subplots(figsize=(8.5, 4.4))
c10 = catc.head(10).iloc[::-1]
ax.barh(c10.index, c10.values, color="#38a169")
ax.set_title("Top 10 product categories (completed orders)"); ax.set_xlabel("Orders")
save(fig, "a_top_categories.png")

# payment methods
pay = a["Metode Pembayaran"].value_counts(normalize=True).head(6) * 100
F["A_cod_share_pct"] = round(float(pay.get("COD (Bayar di Tempat)", 0)), 1)
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.barh(pay.index[::-1], pay.values[::-1], color="#805ad5")
ax.set_title("Payment method share (all orders, %)"); ax.set_xlabel("% of orders")
for i, v in enumerate(pay.values[::-1]): ax.text(v + .6, i, f"{v:.1f}%", va="center", fontsize=9)
save(fig, "a_payment_methods.png")

# shipping / couriers
def courier(s):
    s = str(s)
    for k in ["SPX", "J&T", "JNE", "GrabExpress", "GoSend", "AnterAja", "SiCepat", "Pos"]:
        if k.lower() in s.lower(): return {"SPX": "SPX Express", "J&T": "J&T Express"}.get(k, k)
    return "Other"
a["courier"] = a["Opsi Pengiriman"].map(courier)
cs = a.groupby("courier").agg(orders=("order_id", "count"),
                               cancel_rate=("status_clean", lambda s: round(100 * (s == "Cancelled").mean(), 1)),
                               avg_ship_paid=("Ongkos Kirim Dibayar oleh Pembeli", "mean"),
                               avg_ship_est=("Perkiraan Ongkos Kirim", "mean")).sort_values("orders", ascending=False)
cs.to_csv(os.path.join(OUT, "courier_stats.csv"))
F["A_top_courier"] = cs.index[0]; F["A_top_courier_share_pct"] = round(100 * cs.iloc[0]["orders"] / len(a), 1)
fig, ax = plt.subplots(figsize=(8.5, 4.0))
cc = cs.head(7).iloc[::-1]
ax.barh(cc.index, cc["orders"], color="#dd6b20")
ax.set_title("Orders by courier (all orders)"); ax.set_xlabel("Orders")
for i, v in enumerate(cc["orders"]): ax.text(v + 120, i, f"{v:,}", va="center", fontsize=9)
save(fig, "a_couriers.png")

# shipping economics on completed orders
ship_paid = comp["Ongkos Kirim Dibayar oleh Pembeli"]; ship_est = comp["Perkiraan Ongkos Kirim"]; ship_sub = comp["Estimasi Potongan Biaya Pengiriman"]
F["A_free_shipping_share_pct"] = round(100 * (ship_paid == 0).mean(), 1)
F["A_avg_ship_paid_idr"] = int(ship_paid.mean()); F["A_avg_ship_est_idr"] = int(ship_est.mean())
F["A_subsidy_share_of_est_pct"] = round(100 * ship_sub.sum() / ship_est.sum(), 1)
F["A_returned_orders_pct"] = round(100 * (comp["total_returned_qty"] > 0).mean(), 2)
F["A_avg_discount_completed_idr"] = int(comp["Total Diskon"].mean())
F["A_orders_with_discount_pct"] = round(100 * (comp["Total Diskon"] > 0).mean(), 1)

# cancellation reasons
cr = a.loc[a["status_clean"] == "Cancelled", "Alasan Pembatalan"].fillna("(missing)").value_counts().head(6)
cr.to_csv(os.path.join(OUT, "cancellation_reasons.csv"))
F["A_top_cancel_reason"] = cr.index[0]; F["A_top_cancel_reason_n"] = int(cr.iloc[0])

# status chart
fig, ax = plt.subplots(figsize=(7.5, 3.6))
sc = a["status_clean"].value_counts()
ax.barh(sc.index[::-1], sc.values[::-1], color=["#a0aec0", "#e53e3e", "#2b6cb0"][:len(sc)][::-1])
ax.set_title("Order status after cleaning"); ax.set_xlabel("Orders")
for i, v in enumerate(sc.values[::-1]): ax.text(v + 150, i, f"{v:,}", va="center", fontsize=9)
save(fig, "a_status.png")

# ============================ PART B: RFM ====================================
p = pd.read_csv(os.path.join(BASE, "data/bpras/pelanggan.csv"))
o = pd.read_csv(os.path.join(BASE, "data/bpras/orders.csv"))
o["tanggal"] = pd.to_datetime(o["tanggal"])
F["B_customers_registered"] = int(p["pelanggan_id"].nunique()); F["B_orders_raw"] = int(len(o))
F["B_status_raw"] = {k: int(v) for k, v in o["status"].value_counts().items()}
valid = o[o["status"] != "dibatalkan"].copy()   # selesai + dibayar + dikirim are real purchases
F["B_valid_orders"] = int(len(valid))
snap = o["tanggal"].max() + pd.Timedelta(days=1)
F["B_snapshot"] = str(snap.date()); F["B_period"] = [str(o["tanggal"].min().date()), str(o["tanggal"].max().date())]
rfm = valid.groupby("pelanggan_id").agg(recency=("tanggal", lambda s: (snap - s.max()).days),
                                        frequency=("order_id", "count"),
                                        monetary=("total", "sum")).reset_index()
F["B_customers_with_valid_orders"] = int(len(rfm))
F["B_revenue_valid_idr"] = int(valid["total"].sum())

def pct_score(series, invert=False):
    r = series.rank(pct=True)
    if invert: r = 1 - r + (1 / len(series))
    return np.clip(np.ceil(r * 5), 1, 5).astype(int)
rfm["R_score"] = pct_score(rfm["recency"], invert=True)
rfm["F_score"] = pct_score(rfm["frequency"])
rfm["M_score"] = pct_score(rfm["monetary"])
rfm["RFM_score"] = rfm["R_score"].astype(str) + rfm["F_score"].astype(str) + rfm["M_score"].astype(str)

def segment(row):
    R, Fs = row["R_score"], row["F_score"]
    if R >= 4 and Fs >= 4: return "Champions"
    if R >= 3 and Fs >= 3: return "Loyal Customers"
    if R >= 4 and Fs >= 2: return "Potential Loyalists"
    if R >= 4 and Fs == 1: return "New Customers"
    if R == 3 and Fs >= 1: return "Promising"
    if R == 2 and Fs >= 3: return "At Risk"
    if R == 2 and Fs <= 2: return "About to Sleep"
    if R == 1 and Fs >= 3: return "Cant Lose Them"
    if R == 1 and Fs == 2: return "Hibernating"
    return "Lost"
rfm["segment"] = rfm.apply(segment, axis=1)
order_seg = ["Champions", "Loyal Customers", "Potential Loyalists", "New Customers", "Promising",
             "At Risk", "About to Sleep", "Cant Lose Them", "Hibernating", "Lost"]
prof = rfm.groupby("segment").agg(customers=("pelanggan_id", "count"), avg_recency=("recency", "mean"),
                                  avg_frequency=("frequency", "mean"), avg_monetary=("monetary", "mean"),
                                  revenue=("monetary", "sum")).reindex([s for s in order_seg if s in set(rfm["segment"])]).fillna(0)
prof["customer_share_pct"] = (100 * prof["customers"] / prof["customers"].sum()).round(1)
prof["revenue_share_pct"] = (100 * prof["revenue"] / prof["revenue"].sum()).round(1)
prof.to_csv(os.path.join(OUT, "segment_profile.csv"))
rfm.merge(p[["pelanggan_id", "kota", "provinsi"]], on="pelanggan_id", how="left").to_csv(os.path.join(OUT, "rfm_customers.csv"), index=False)
F["B_segments"] = {k: int(v) for k, v in rfm["segment"].value_counts().items()}
top_seg = prof.sort_values("revenue", ascending=False)
F["B_top_revenue_segment"] = top_seg.index[0]; F["B_top_revenue_share_pct"] = float(top_seg.iloc[0]["revenue_share_pct"])
loyal = rfm[rfm["segment"].isin(["Champions", "Loyal Customers"])]
F["B_loyal_customers"] = int(len(loyal)); F["B_loyal_revenue_share_pct"] = round(100 * loyal["monetary"].sum() / rfm["monetary"].sum(), 1)
risk = rfm[rfm["segment"].isin(["At Risk", "About to Sleep", "Hibernating", "Lost", "Cant Lose Them"])]
F["B_at_risk_or_lost_customers"] = int(len(risk)); F["B_at_risk_or_lost_share_pct"] = round(100 * len(risk) / len(rfm), 1)

fig, ax = plt.subplots(figsize=(8.5, 4.6))
pp = prof.sort_values("customers")
ax.barh(pp.index, pp["customers"], color="#2b6cb0")
ax.set_title("Customers per RFM segment"); ax.set_xlabel("Customers")
for i, v in enumerate(pp["customers"]): ax.text(v + .3, i, f"{int(v)}", va="center", fontsize=9)
save(fig, "b_segment_customers.png")

fig, ax = plt.subplots(figsize=(8.5, 4.6))
pp = prof.sort_values("revenue_share_pct")
ax.barh(pp.index, pp["revenue_share_pct"], color="#38a169")
ax.set_title("Revenue share per RFM segment (%)"); ax.set_xlabel("% of revenue")
for i, v in enumerate(pp["revenue_share_pct"]): ax.text(v + .6, i, f"{v:.1f}%", va="center", fontsize=9)
save(fig, "b_segment_revenue.png")

fig, ax = plt.subplots(figsize=(8.5, 5.0))
colors = {s: c for s, c in zip(order_seg, plt.cm.tab10.colors)}
for s, g in rfm.groupby("segment"):
    ax.scatter(g["recency"] + np.random.default_rng(7).normal(0, 6, len(g)), g["frequency"] + np.random.default_rng(3).normal(0, .07, len(g)),
               s=g["monetary"] / 900, alpha=.75, label=s, color=colors.get(s))
ax.set_xlabel("Recency (days since last order, snapshot 2025-12-01)"); ax.set_ylabel("Frequency (orders)")
ax.set_title("RFM map: recency vs frequency, bubble size = monetary"); ax.legend(fontsize=8, loc="upper right"); ax.grid(alpha=.3)
save(fig, "b_rfm_scatter.png")

hm = rfm.pivot_table(index="R_score", columns="F_score", values="monetary", aggfunc="mean").reindex(index=[5, 4, 3, 2, 1])
fig, ax = plt.subplots(figsize=(6.5, 5.0))
im = ax.imshow(hm.fillna(0), cmap="YlGnBu")
ax.set_xticks(range(len(hm.columns))); ax.set_xticklabels(hm.columns); ax.set_yticks(range(len(hm.index))); ax.set_yticklabels(hm.index)
ax.set_xlabel("F score"); ax.set_ylabel("R score"); ax.set_title("Average monetary (Rp) by R and F score")
for i in range(len(hm.index)):
    for j in range(len(hm.columns)):
        v = hm.iloc[i, j]
        if pd.notna(v): ax.text(j, i, f"{v:,.0f}", ha="center", va="center", fontsize=8)
fig.colorbar(im, shrink=.85)
save(fig, "b_rfm_heatmap.png")

json.dump(F, open(os.path.join(OUT, "findings.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(F, indent=1, ensure_ascii=False))
print("\nSEGMENT PROFILE\n", prof.to_string())
