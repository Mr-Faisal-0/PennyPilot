# PennyPilot — Smart Personal Finance & Expense Intelligence

> **Take Control of Every Rupee.**

PennyPilot is a full-stack personal finance management and expense intelligence web application built with **Python, Flask, MySQL, HTML5, CSS3, JavaScript, and Chart.js**, engineered around custom **Data Structures & Algorithms** and a trained **Multinomial Naive Bayes** auto-categorizer.

Live Interactive Demo (GitHub Pages): **https://mr-faisal-0.github.io/PennyPilot/**

---

## Key Features

- **User Authentication:** Registration & login with PBKDF2-SHA256 salted password hashing and signed Bearer tokens.
- **Rupee Dashboard:** Real-time Income, Expenses, Net Balance, Savings Rate, Cashflow bar chart, and Category doughnut breakdown in `₹` (`en-IN`).
- **Expense Management & Undo Stack:** Add, edit, and delete transactions with a **LIFO Undo Stack** to reverse recent actions in `O(1)` time.
- **Smart Search & Sorting:** Search by name, category, or exact Rupee amount using **Binary Search** (`O(log n)`) and sort by date, amount, category, or title via custom **Merge Sort** (`O(n log n)`).
- **Budgets & Alert Queue:** Set monthly category spending limits; triggers `warning` (>= 80%) and `critical` (>= 100%) alerts processed through a **FIFO Notification Queue**.
- **Spending Analytics & CSV Export:** Monthly and category reports ranked by a **Binary Max-Heap / Priority Queue**, plus sanitized CSV export.
- **DSA & ML Lab:** Live benchmark comparing Linear Search `O(n)` vs. Binary Search `O(log n)`, Merge Sort scaling, HashMap bucket distributions, and live category inference.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| Programming | Python 3.12 |
| Backend | Flask + PyMySQL |
| Database | MySQL 8+ (with SQLite embedded test/dev mode) |
| Frontend | HTML5, CSS3, Vanilla ES Modules JavaScript |
| Charts | Chart.js 4 |
| ML Categorizer | Custom Multinomial Naive Bayes (93.55% test accuracy) |
| Testing | pytest |
| Hosting / Demo | Flask Server + GitHub Pages (`docs/` interactive engine) |

---

## Database Schema (`sql/schema.sql`)

Relational MySQL schema with foreign-key constraints and indexes across 5 tables:
1. `users` — account credentials and profile
2. `categories` — transaction categories (`Food`, `Travel`, `Education`, `Shopping`, `Utilities & Bills`, `Housing & Rent`, `Entertainment`, `Health & Wellness`, `Salary`, `Freelance & Stipend`, `Investments & Returns`, `Other`)
3. `transactions` — income and expenses (`user_id -> users.id`, `category_id -> categories.id`)
4. `budgets` — monthly spending limits per user and category (`user_id -> users.id`, `category_id -> categories.id`)
5. `notifications` — budget threshold warnings processed by the FIFO queue (`user_id -> users.id`, `budget_id -> budgets.id`)

---

## API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register a new user account |
| `POST` | `/api/auth/login` | Authenticate user and issue token |
| `GET` | `/api/transactions` | Search (`Binary Search`) & sort (`Merge Sort`) transactions |
| `POST` | `/api/transactions` | Create transaction, push to Undo Stack, check Budgets |
| `PUT` | `/api/transactions/{id}` | Update transaction and re-evaluate budget alerts |
| `DELETE` | `/api/transactions/{id}` | Delete transaction and record undo snapshot |
| `POST` | `/api/transactions/undo` | Pop and revert last action from LIFO Undo Stack |
| `GET` | `/api/transactions/export` | Download sanitized CSV expense report |
| `POST` | `/api/transactions/suggest-category` | Naive Bayes category suggestion |
| `GET` | `/api/analytics/monthly` | Monthly income, expenses, and net savings via HashMap |
| `GET` | `/api/analytics/categories` | Category spending totals + Max-Heap top-K rankings |
| `POST` | `/api/budgets` | Create or update a monthly category budget |
| `GET` | `/api/budgets` | List monthly budgets with utilization % & status |
| `GET` | `/api/notifications` | Fetch processed budget alerts & FIFO queue telemetry |
| `GET` | `/api/dsa/benchmark` | Run live 100 → 10,000 DSA performance benchmark |

---

## Local Setup & Running

### 1. Create Virtual Environment & Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure MySQL Database
Copy `.env.example` to `.env` and set your MySQL credentials (`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`), then run:
```bash
python scripts/init_db.py --seed-demo
```
*(Or run with `DB_BACKEND=sqlite` in `.env` for instant zero-server local development.)*

### 3. Train ML Categorizer, Run Benchmarks & Tests
```bash
python scripts/train_categorizer.py
python scripts/generate_dataset.py
python scripts/benchmark_dsa.py
pytest
```

### 4. Start Flask Server
```bash
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## Complexity Summary

See [COMPLEXITY_ANALYSIS.md](./COMPLEXITY_ANALYSIS.md) for detailed Big-O analysis and empirical benchmark tables across 100 to 10,000 transactions (`38.6x` Binary Search speedup at `N=1,000`, `314.2x` speedup at `N=10,000`).
