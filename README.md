# ✈ SKYWAY AIRLINE — Database Showcase (Streamlit)

A clean, table-focused Streamlit app built to **showcase the DBMS project**.
Everything is shown as a table. White + medium-blue palette only.

---

## 📁 Project Structure

```
skyway-v2/
├── app.py                    # Home — Ongoing flights table
├── styles.py                 # Global CSS (white + blue)
├── sidebar.py                # Navigation sidebar
├── schema.sql                # Full MySQL schema + seed data
├── requirements.txt
├── .env.example
├── .streamlit/
│   └── config.toml
├── utils/
│   ├── db.py                 # MySQL connection pool
│   ├── auth.py               # bcrypt helpers
│   └── helpers.py            # fmt_currency, fmt_datetime etc.
└── pages/
    ├── 1_Flights.py          # flights table — View / Add / Edit / Delete
    ├── 2_Airlines.py         # airlines table — View / Add
    ├── 3_Classes.py          # classes table — View / Add / Edit / Delete
    ├── 4_Users.py            # users table — View / Add
    ├── 5_Tickets.py          # tickets table — View / Filter
    ├── 6_Payments.py         # payments table — View / Update Status
    ├── 7_Book_Tickets.py     # Book MULTIPLE tickets at once
    ├── 8_Cancel_Ticket.py    # Cancel by PNR — UPDATE statement demo
    ├── 9_Reviews.py          # reviews table — View / Add
    └── 10_Reports.py         # Aggregated reports (5-tab, all tables)
```

---

## 🗄️ Database Tables

| Table      | Key Columns |
|------------|-------------|
| `users`    | user_id, username, name, email, password, phone, role |
| `airlines` | airline_id, airline_code, airline_name, contact_no |
| `flights`  | flight_no, source, destination, dep_time, arr_time, duration, status |
| `classes`  | class_id, flight_no, class_type, fare, total_seats |
| `tickets`  | pnr_no, user_id, flight_no, class_id, seat_no, passenger_name, travel_date, status |
| `payments` | transaction_id, pnr_no, payment_mode, amount, status |
| `reviews`  | review_id, passenger_name, flight_no, rating, comment |

---

## ⚡ Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up MySQL
mysql -u root -p < schema.sql

# 3. Configure environment
cp .env.example .env
# Edit .env — set DB_HOST, DB_USER, DB_PASSWORD

# 4. Run
streamlit run app.py
```

Open **http://localhost:8501**

---

## 🎨 Design

- **Colours:** White `#ffffff` + Medium Blue `#1a6faf` only
- **All data shown as HTML tables** with header rows in blue
- **Sidebar** lists every table/feature one by one
- No login wall — designed for DBMS demonstration
