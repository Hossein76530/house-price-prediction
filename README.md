# 💰 Personal Finance Management System (Python)

## 📖 Project Overview

This project is a modular Personal Finance Management application developed in Python.  
It is designed to help users manage income, track expenses, synchronize shared costs (Splitwise-style), generate financial reports, and predict future balances.

The application runs as a console-based interactive system and executes multiple financial modules dynamically.

---

## 🚀 Features

- 💵 Add and manage income records
- 🧾 Record untracked transactions
- 🔄 Splitwise-style expense synchronization
- 💱 Default currency handling
- 📊 Generate monthly financial reports (PDF)
- 📈 Predict future account balance (PDF report)
- 🧩 Modular architecture (separate Python modules)

---

## 🏗 Project Structure

The main controller file:
- `personal_finance.py` → Main application menu

Modules:
- `sync.py` → Splitwise synchronization logic
- `base_calc.py` → Default currency/base calculations
- `income.py` → Income management
- `unrec_transact.py` → Unrecorded transaction handling
- `prediction.py` → Balance forecasting & PDF generation
- `reporting.py` → Monthly financial reports (PDF)

---

## 🛠 Technologies Used

- Python
- Modular file execution using `runpy`
- OS-based file handling
- PDF report generation
- Console-based interactive UI

---

## ▶️ How to Run

1. Make sure Python is installed.
2. Place all modules in the same directory.
3. Run:

```bash
python personal_finance.py
