# ☕ UnityBucks

### One Café. Many Cultures. One India.

UnityBucks is a cross-platform cultural café operations and demand forecasting application developed as a first-semester B.Tech project.

The project explores a simple question:

> **Does a smart café need more technology, or does it need the right technology?**

Instead of relying on expensive IoT infrastructure, robotics, RFID systems, or unnecessary automation, UnityBucks focuses on practical software-driven operational intelligence.

It combines café sales, inventory, mathematical demand forecasting, purchase planning, equipment monitoring, analytics, and Indian cultural storytelling in one offline desktop application.

---

## 🇮🇳 Cultural Café Concept

UnityBucks brings regional Indian beverages, foods, and serving traditions into a modern café experience.

The menu contains **25 items**, including culturally inspired offerings such as:

- Uttarakhandi Buransh
- Kashmiri Kahwa
- Warli Kulhad Chai
- Filter Kaapi
- Assamy Lakha Tea
- Patna Sattu Cooler
- Punjabi Lassi
- Royal Kasturi Saffron Milk
- Dhokla
- Litti Chokha
- Vada Pav
- Samosa
- Dahi Bara

alongside familiar café drinks, vegetarian snacks, bakery items, and non-vegetarian food.

Custom menu imagery and serving concepts help represent the cultural identity associated with different regions.

---

# 🚀 Features

## 📊 Demand Forecasting

UnityBucks predicts hourly demand from **08:00 to 22:00**.

The forecasting system considers:

- baseline demand
- Gaussian rush-hour peaks
- weekday effects
- café crowd conditions
- category-specific adjustments

Available crowd conditions include:

- Uncrowded
- Normal
- Event

The application can identify upcoming high-demand periods and generate rush alerts.

---

## 🧮 Mathematical Forecasting Model

UnityBucks currently uses a deterministic mathematical model rather than a machine-learning model trained on historical customer data.

A simplified representation is:

D(t) = [B(t) + Σ Gaussian Peaks] × Weekday × Crowd × Category

where individual rush periods are represented using:

A × exp(-(t - μ)² / (2σ²))

with:

- **A** = peak demand amplitude
- **t** = time
- **μ** = centre of the rush period
- **σ** = spread of the peak

A sinusoidal component provides baseline variation throughout the operating day.

This approach makes the forecasting logic transparent and suitable for demonstrating mathematical modelling without falsely presenting synthetic predictions as trained AI.

---

# 📦 Inventory Intelligence

UnityBucks converts predicted menu demand into predicted ingredient consumption using each item's recipe.

For every ingredient, the application evaluates:

- current stock
- predicted requirement
- minimum threshold
- safety stock
- maximum-stock guideline
- recommended purchase quantity
- estimated purchase cost

Inventory can be classified as:

- **Understock**
- **Optimal**
- **Overstock**

---

## 🛒 Daily Purchase Plan

When the Home Dashboard is opened, UnityBucks can generate a full-day purchase recommendation.

The purchase plan displays:

- ingredient
- current stock
- predicted requirement
- safety stock
- recommended quantity to buy
- canonical unit
- estimated purchase cost
- total estimated purchase cost

The recommendation does not automatically alter inventory.

---

# 🍽 Menu & Makeable Portions

Each menu item displays its live **makeable portions**.

This value is calculated from the available quantities of every ingredient required by its recipe.

If any required ingredient becomes insufficient, UnityBucks automatically limits or disables further sales of that item.

---

# ➕ Live Restocking

Every ingredient has an individual restock control.

Received inventory can be entered directly in its canonical unit:

- grams
- millilitres
- pieces

After restocking, UnityBucks immediately recalculates:

- current stock
- stock status
- makeable portions
- shortage alerts
- purchase recommendations

---

# 💳 Sales Management

UnityBucks records café transactions locally.

Each successful sale:

1. validates the selected menu item,
2. verifies all required ingredient stock,
3. records the transaction,
4. deducts recipe ingredients,
5. updates the stock ledger,
6. refreshes dashboard and analytics data.

The operation is handled atomically through SQLite transactions.

---

# ↩️ Void Sale Support

Recorded transactions can be voided without deleting their history.

Voiding a sale:

- marks the transaction as voided,
- restores its consumed ingredients,
- records reversal entries in the stock ledger,
- prevents the same transaction from being reversed twice.

---

# 📈 Sales Analytics

The Analytics page provides:

- today's revenue
- units sold
- transaction count
- hourly predicted demand
- actual recorded sales
- predicted vs actual item performance
- today's sales history
- active/voided transaction status

Actual sales data comes from the local database and is never fabricated.

---

# 🔧 Equipment Monitoring

UnityBucks tracks café equipment including service intervals.

Equipment can be classified as:

- Operational
- Due Soon
- Overdue

Staff can record servicing directly from the dashboard.

---

# 📖 About UnityBucks

The application contains a dedicated About section with:

- UnityBucks identity
- café concept
- founders
- cultural inspiration
- operating hours
- embedded scrollable project documentation

---

# 💻 Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| PySide6 | Desktop GUI |
| SQLite | Local persistent database |
| NumPy | Mathematical forecasting |
| PyQtGraph | Analytics visualisation |
| Qt PDF | Embedded documentation |
| PyInstaller | Windows standalone packaging |

---

# 🏗 Project Architecture

```text
UnityBucks/
├── main.py
├── data.py
├── database.py
├── forecasting.py
├── inventory.py
├── dashboard.py
├── analytics.py
├── about.py
├── styles.qss
├── requirements.txt
│
├── assets/
│   ├── logo.png
│   ├── about.pdf
│   └── menu/
│
└── tests/
    └── test_unitybucks.py
