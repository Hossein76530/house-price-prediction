#Libraries
import os
import sqlite3
from datetime import datetime
import matplotlib.pyplot as plt

#Constants
USER_ID = 47915756
DB_NAME = "47915756.sqlite"
INCOME_MIN = 101
INCOME_MAX = 105

# Handling Database error
if not os.path.exists(DB_NAME):
    print("Database not found:", DB_NAME)
    exit()

# Input for current balanceA
current_balance = float(input("Enter current balance (EUR): "))

#Connecting to Databse
conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

# Find correct transaction table
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [t[0] for t in cur.fetchall()]

if "TransactionItems" in tables:
    item_table = "TransactionItems"
elif "TransactionItem" in tables:
    item_table = "TransactionItem"
else:
    print("Transaction table not found in database")
    conn.close()
    exit()

#Read transaction data
cur.execute(f"""
    SELECT t.date,
           t.subcategoryID,
           t.repeatInterval,
           COALESCE(ti.baseAmount, ti.amount)
    FROM {item_table} ti
    JOIN Transactions t ON t.transactionID = ti.transactionID
    WHERE ti.userID = ?
      AND t.date IS NOT NULL
""", (USER_ID,))

rows= cur.fetchall()
conn.close()

# Grouping data by month
months = {}
for d,sub,rep,amt in rows:
    m = datetime.strptime(d, "%d.%m.%Y").strftime("%Y-%m")
    if m not in months:
        months[m]=[0.0, 0.0, 0.0]  # income, expense, repeating
    amt = float(amt)
    if sub is not None and 101 <= int(sub) <= 105:
        months[m][0] +=amt
    else:
        months[m][1] +=amt
        if rep:
            months[m][2] +=amt

# Last 3 months
month_keys = sorted(months.keys())
month_keys = month_keys[-3:] if len(month_keys) >= 3 else month_keys
if not month_keys:
    print("Not enough data for prediction")
    exit()
values = [months[m] for m in month_keys]

# Calculating averages
avg_income=sum(v[0]for v in values)/len(values)
avg_expense=sum(v[1] for v in values)/len(values)
avg_rep=sum(v[2] for v in values)/len(values)

monthly_net=avg_income-avg_expense

# Prediction for next 12 months
balances=[current_balance]
for _ in range(12):
    balances.append(balances[-1] + monthly_net)


#Print
print("Used months:",month_keys)
print("INCOME:",round(avg_income, 2))
print("EXPENSE:",round(avg_expense, 2))
print("REP:",round(avg_rep, 2))
print("NET:",round(monthly_net, 2))


#Plot and save as PDF
base_dir=os.path.dirname(os.path.abspath(__file__))
pdf_name=datetime.now().strftime("%d%m%Y_%H%M%S") + "_prediction.pdf"
pdf_path=os.path.join(base_dir, pdf_name)

plt.plot(balances, marker="o")
plt.xlabel("Months")
plt.ylabel("Balance (EUR)")
plt.title("Balance Prediction (Next 12 Months)")
plt.grid(True)
plt.tight_layout()
plt.savefig(pdf_path)
plt.close()

print("PDF saved at:", pdf_path)

