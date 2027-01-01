"""
Deterministic generator for the internally consistent fictional
"Nexora Electronics" demonstration workspace (18 months: Jul 2025 – Dec 2026).

All identities, emails, prices, reviews, campaigns, and financials are 100% synthetic.
"""
from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
RNG = random.Random(42)

# 1. Product Catalogue (12 SKUs across 4 categories with deliberate business stories!)
PRODUCTS = [
    # Flagship star — high volume, high margin, great sentiment
    ("NX-PHN-01", "Nexora Pulse X1 Phone", "Smartphones", 44999, 28500, 48, 2025, 1.30, 0.90),
    # Mid-range volume driver — steady sales, minor battery feedback
    ("NX-PHN-02", "Nexora Nova Lite 5G", "Smartphones", 22999, 15200, 36, 2025, 1.10, 0.72),
    # Deliberate PROBLEM SKU — declining sales + recurring overheating/charger complaints!
    ("NX-PHN-03", "Nexora Edge Air Phone", "Smartphones", 31999, 23800, 22, 2024, 0.45, 0.25),
    # Strong margin laptop
    ("NX-LAP-01", "Nexora Book Pro 14", "Laptops", 78999, 52000, 24, 2025, 0.95, 0.88),
    ("NX-LAP-02", "Nexora Slim 13 Student", "Laptops", 46999, 32500, 30, 2025, 0.85, 0.76),
    # Gaming laptop — high revenue, heavy discount pressure
    ("NX-LAP-03", "Nexora Forge G15", "Laptops", 94999, 71000, 14, 2025, 0.55, 0.62),
    # Audio star — amazing margins & sentiment
    ("NX-AUD-01", "Nexora Echo ANC Buds", "Audio", 6999, 2850, 95, 2025, 1.65, 0.91),
    ("NX-AUD-02", "Nexora Studio Over-Ear", "Audio", 12999, 6400, 52, 2025, 1.00, 0.83),
    # Problem audio SKU — Bluetooth drop complaints
    ("NX-AUD-03", "Nexora Bass Mini Pod", "Audio", 2999, 1650, 70, 2024, 0.52, 0.34),
    # Wearables & Accessories
    ("NX-WRB-01", "Nexora Watch Core 2", "Wearables", 9499, 4600, 64, 2025, 1.25, 0.84),
    ("NX-WRB-02", "Nexora FitBand Go", "Wearables", 3499, 1850, 88, 2025, 1.15, 0.78),
    ("NX-ACC-01", "Nexora GaN 65W Charger", "Accessories", 2499, 980, 140, 2025, 1.75, 0.89),
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Diya", "Ananya", "Rohan", "Priya", "Karan", "Sneha",
    "Arjun", "Meera", "Siddharth", "Kavya", "Nikhil", "Ishita", "Varun", "Pooja",
    "Aditi", "Rahul", "Tanvi", "Harsh", "Shruti", "Vikram", "Neha", "Dev",
]
LAST_NAMES = [
    "Sharma", "Verma", "Reddy", "Nair", "Iyer", "Patel", "Rao", "Gupta",
    "Kulkarni", "Menon", "Das", "Joshi", "Singh", "Kapoor", "Bhat", "Mehta",
]
CITIES = ["Bengaluru", "Hyderabad", "Mumbai", "Delhi", "Pune", "Chennai", "Kolkata", "Ahmedabad", "Visakhapatnam", "Jaipur"]
SEGMENTS = ["Tech Enthusiast", "Value Seeker", "Enterprise Buyer", "Student"]

POSITIVE_TEMPLATES = [
    "Excellent build quality and smooth performance on {name}. Totally worth the price.",
    "Fast delivery and {name} battery easily lasts all day. Very happy with this purchase.",
    "Great value for money! The design and display on {name} exceeded expectations.",
    "Customer support helped quickly and {name} works flawlessly for daily office work.",
    "Love the crisp sound and sleek finish on {name}. Would recommend to friends.",
]
NEUTRAL_TEMPLATES = [
    "{name} is decent for the price. Does the job well though packaging could be better.",
    "Average experience with {name}. Good features overall, nothing extraordinary.",
    "Delivery was on time. {name} performs as described, waiting to see long-term durability.",
]
NEGATIVE_TEMPLATES = {
    "NX-PHN-03": [
        "Disappointed with {name}: noticeable overheating during video calls and poor battery backup.",
        "{name} gets very warm while charging and the charger stopped working after two months.",
        "Battery drains fast on {name} and heating issue makes gaming uncomfortable. Needs a fix.",
        "Software lag and overheating on {name}. Support turnaround was slow for replacement.",
    ],
    "NX-AUD-03": [
        "{name} has frequent Bluetooth disconnect issues when walking outdoors.",
        "Left earbud stopped pairing on {name} within three weeks. Audio cuts out constantly.",
        "Cheap plastic hinge and weak Bluetooth connection on {name}.",
    ],
    "DEFAULT": [
        "Delivery took longer than promised for {name} and packaging had minor dents.",
        "Price feels slightly high for {name} compared to similar options on the market.",
        "Had a minor warranty claim delay with {name}, though the product itself works.",
    ],
}

COMPETITORS = [
    ("VoltPeak", "VoltPeak Alpha 5G", "Smartphones", 46999, 4.4, "120Hz AMOLED, 5000mAh, 65W Fast Charge, 5G", "Strong camera marketing & retail reach"),
    ("VoltPeak", "VoltPeak Lite 5G", "Smartphones", 21499, 4.1, "90Hz LCD, 5000mAh, 33W Charge, 5G", "Aggressive festive discounting"),
    ("SkyTech", "SkyTech ProBook 14", "Laptops", 82999, 4.5, "14-inch 2.8K, 16GB RAM, 1TB SSD, Metal Body", "Enterprise warranty bundle"),
    ("SkyTech", "SkyTech Note 13", "Laptops", 45999, 4.0, "13.3-inch FHD, 8GB RAM, 512GB SSD", "Popular campus tie-ups"),
    ("SonicWave", "SonicWave ANC Pro", "Audio", 7499, 4.3, "42dB ANC, 32h Battery, Multipoint BT 5.3", "Premium brand recall"),
    ("SonicWave", "SonicWave Go Pod", "Audio", 2699, 3.9, "24h Battery, IPX4, BT 5.2", "Low entry price"),
    ("PulseGear", "PulseGear Watch S", "Wearables", 9999, 4.2, "AMOLED, GPS, SpO2, 7-day Battery", "Fitness app community"),
    ("PulseGear", "PulseGear Charge 65", "Accessories", 2799, 4.4, "65W GaN, Dual USB-C, Surge Guard", "Broad offline distribution"),
    ("NovaByte", "NovaByte Aero Phone", "Smartphones", 30499, 4.1, "120Hz OLED, 5000mAh, Vapor Cooling", "Strong cooling claims vs Edge Air"),
    ("NovaByte", "NovaByte Gamer 15", "Laptops", 91999, 4.3, "RTX 4060, 16GB RAM, 144Hz Display", "Undercuts Forge G15 by ₹3,000"),
]

CHANNELS = [
    ("Search Ads", "Google Search", 280000, 1.0, 4.1),
    ("Social Ads", "Meta / Instagram", 210000, 0.85, 2.5),
    ("YouTube Video", "YouTube", 145000, 0.72, 1.9),
    ("Email CRM", "Email Newsletter", 48000, 1.65, 6.8),
    ("Marketplace", "Affiliate / Partner", 115000, 1.15, 3.7),
    # Deliberate underperforming channel for Decision Intelligence to flag!
    ("Display Banner", "Programmatic Display", 125000, 0.28, 0.55),
]


def write_csv(filename: str, headers: list[str], rows: list[list]) -> None:
    path = OUT_DIR / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def main() -> None:
    # 1. Products CSV
    product_rows = [
        [pid, name, cat, price, cost, stock, year, "Yes"]
        for pid, name, cat, price, cost, stock, year, _, _ in PRODUCTS
    ]
    write_csv(
        "products.csv",
        ["product_id", "product_name", "category", "unit_price", "unit_cost", "stock_qty", "launch_year", "active"],
        product_rows,
    )

    # 2. Customers CSV (320 synthetic customers)
    customers = []
    start_join = date(2024, 6, 1)
    for i in range(1, 321):
        cid = f"CUST-{i:04d}"
        name = f"{RNG.choice(FIRST_NAMES)} {RNG.choice(LAST_NAMES)}"
        city = RNG.choice(CITIES)
        seg = RNG.choices(SEGMENTS, weights=[28, 34, 18, 20])[0]
        join_date = start_join + timedelta(days=RNG.randint(0, 720))
        customers.append([cid, name, f"user{i:04d}@example.invalid", city, seg, join_date.isoformat()])
    write_csv(
        "customers.csv",
        ["customer_id", "customer_name", "email", "city", "segment", "signup_date"],
        customers,
    )

    # 3. Sales Transactions CSV (18 months: Jul 2025 – Dec 2026)
    sales_rows = []
    order_seq = 1000
    product_month_rev: dict[tuple[str, str], float] = {}
    month_starts = []
    y, m = 2025, 7
    for _ in range(18):
        month_starts.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1

    # Seasonality curve (peaks Oct–Dec festive season in India!)
    season_mult = {
        1: 0.90, 2: 0.86, 3: 0.94, 4: 0.96, 5: 1.00, 6: 0.95,
        7: 0.98, 8: 1.04, 9: 1.10, 10: 1.38, 11: 1.46, 12: 1.32,
    }

    for idx, (yr, mo) in enumerate(month_starts):
        month_str = f"{yr}-{mo:02d}"
        days_in_month = 28 if mo == 2 else (30 if mo in (4, 6, 9, 11) else 31)
        growth = 1.0 + idx * 0.024
        orders_this_month = int(round(135 * growth * season_mult[mo]))

        for _ in range(orders_this_month):
            order_seq += 1
            day = RNG.randint(1, days_in_month)
            order_date = date(yr, mo, day)
            cust = RNG.choice(customers)

            # Weight products dynamically so NX-PHN-03 declines cleanly over 18 months!
            weights = []
            for pid, _, _, _, _, _, _, base_w, _ in PRODUCTS:
                w = base_w
                if pid == "NX-PHN-03":
                    w *= max(0.28, 1.35 - idx * 0.065)
                elif pid in ("NX-PHN-01", "NX-AUD-01", "NX-WRB-01"):
                    w *= 1.0 + idx * 0.032
                elif pid == "NX-AUD-03":
                    w *= max(0.45, 1.15 - idx * 0.04)
                weights.append(w)

            prod = RNG.choices(PRODUCTS, weights=weights)[0]
            pid, pname, cat, price, cost, _, _, _, _ = prod
            qty = RNG.choices([1, 2, 3], weights=[82, 14, 4])[0]
            # Higher discounting on festive months & lagging Forge G15
            disc_pct = RNG.choice([0, 0, 5, 8, 10]) if mo not in (10, 11) else RNG.choice([5, 8, 10, 12, 15])
            if pid == "NX-LAP-03":
                disc_pct += 5
            gross = price * qty
            discount = round(gross * disc_pct / 100, 2)
            revenue = round(gross - discount, 2)
            cogs = round(cost * qty, 2)
            channel = RNG.choices(
                ["Google Search", "Meta / Instagram", "YouTube", "Email Newsletter", "Affiliate / Partner", "Organic Direct"],
                weights=[24, 18, 11, 14, 13, 20],
            )[0]

            sales_rows.append([
                f"ORD-{order_seq}",
                order_date.isoformat(),
                cust[0],
                cust[4],
                cust[3],
                pid,
                pname,
                cat,
                qty,
                price,
                disc_pct,
                revenue,
                cogs,
                channel,
            ])
            product_month_rev[(month_str, channel)] = product_month_rev.get((month_str, channel), 0.0) + revenue

    sales_rows.sort(key=lambda r: (r[1], r[0]))
    write_csv(
        "sales_transactions.csv",
        [
            "order_id", "order_date", "customer_id", "customer_segment", "city",
            "product_id", "product_name", "category", "quantity", "unit_price",
            "discount_pct", "revenue", "cogs", "acquisition_channel",
        ],
        sales_rows,
    )

    # 4. Customer Reviews CSV (680 reviews aligned with product sentiment stories)
    review_rows = []
    for ridx in range(1, 681):
        prod = RNG.choice(PRODUCTS)
        pid, pname, cat, _, _, _, _, _, pos_prob = prod
        day_offset = RNG.randint(0, 540)
        rdate = date(2025, 7, 1) + timedelta(days=day_offset)
        cust = RNG.choice(customers)
        roll = RNG.random()
        if roll < pos_prob:
            rating = RNG.choices([5, 4], weights=[62, 38])[0]
            text = RNG.choice(POSITIVE_TEMPLATES).format(name=pname)
        elif roll < pos_prob + 0.16:
            rating = 3
            text = RNG.choice(NEUTRAL_TEMPLATES).format(name=pname)
        else:
            rating = RNG.choices([1, 2], weights=[48, 52])[0]
            pool = NEGATIVE_TEMPLATES.get(pid, NEGATIVE_TEMPLATES["DEFAULT"])
            text = RNG.choice(pool).format(name=pname)
        review_rows.append([f"REV-{ridx:04d}", rdate.isoformat(), cust[0], pid, pname, cat, rating, text])
    review_rows.sort(key=lambda r: r[1])
    write_csv(
        "customer_reviews.csv",
        ["review_id", "review_date", "customer_id", "product_id", "product_name", "category", "rating", "review_text"],
        review_rows,
    )

    # 5. Competitors CSV
    comp_rows = [
        [f"CMP-{i:02d}", brand, cname, cat, price, rating, features, strength, "Sample Demonstration Data"]
        for i, (brand, cname, cat, price, rating, features, strength) in enumerate(COMPETITORS, start=1)
    ]
    write_csv(
        "competitors.csv",
        ["competitor_id", "competitor_name", "product_name", "category", "unit_price", "rating", "key_features", "positioning_note", "data_source"],
        comp_rows,
    )

    # 6. Marketing Campaigns CSV (monthly per channel × 18 months = 108 rows)
    mkt_rows = []
    camp_id = 1
    for idx, (yr, mo) in enumerate(month_starts):
        month_str = f"{yr}-{mo:02d}"
        s = season_mult[mo]
        for label, ch_name, base_spend, eff_mult, conv_pct in CHANNELS:
            spend = round(base_spend * s * RNG.uniform(0.92, 1.08), 2)
            cpm = RNG.uniform(135, 195)
            impressions = int(round((spend / cpm) * 1000))
            ctr = max(0.35, min(6.5, (1.8 * eff_mult) * RNG.uniform(0.90, 1.12)))
            clicks = int(round(impressions * ctr / 100))
            conversions = max(2, int(round(clicks * (conv_pct / 100) * RNG.uniform(0.88, 1.14))))
            # Ground attributed revenue closely to actual channel sales in that month!
            actual_ch_rev = product_month_rev.get((month_str, ch_name), 0.0)
            attributed_rev = round(actual_ch_rev * (0.48 if ch_name != "Programmatic Display" else 0.12), 2)
            if ch_name == "Programmatic Display":
                attributed_rev = round(spend * RNG.uniform(0.55, 0.92), 2)
            mkt_rows.append([
                f"CMP-{camp_id:03d}",
                f"{month_str}-01",
                f"{label} — {month_str}",
                ch_name,
                spend,
                impressions,
                clicks,
                conversions,
                attributed_rev,
            ])
            camp_id += 1
    write_csv(
        "marketing_campaigns.csv",
        ["campaign_id", "campaign_date", "campaign_name", "channel", "spend", "impressions", "clicks", "conversions", "attributed_revenue"],
        mkt_rows,
    )

    # 7. Business Operating Expenses CSV (18 months)
    exp_rows = []
    exp_categories = [
        ("Salaries & Payroll", 1350000),
        ("Warehousing & Logistics", 340000),
        ("Software & Cloud", 165000),
        ("Customer Support Ops", 210000),
        ("Office & Utilities", 125000),
    ]
    eid = 1
    for idx, (yr, mo) in enumerate(month_starts):
        month_str = f"{yr}-{mo:02d}"
        scale = 1.0 + idx * 0.012
        for ecat, base_amt in exp_categories:
            amt = round(base_amt * scale * RNG.uniform(0.95, 1.07), 2)
            exp_rows.append([f"EXP-{eid:03d}", f"{month_str}-15", ecat, amt, f"Monthly {ecat.lower()} expense"])
            eid += 1
    write_csv(
        "business_expenses.csv",
        ["expense_id", "expense_date", "expense_category", "amount", "notes"],
        exp_rows,
    )

    print(f"Generated 7 Nexora Electronics CSVs in {OUT_DIR}:")
    print(f"  products={len(product_rows)}, customers={len(customers)}, sales={len(sales_rows)}, "
          f"reviews={len(review_rows)}, competitors={len(comp_rows)}, campaigns={len(mkt_rows)}, expenses={len(exp_rows)}")


if __name__ == "__main__":
    main()
