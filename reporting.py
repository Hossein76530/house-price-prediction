import sqlite3
import matplotlib.pyplot as plt
from datetime import datetime
import os
from fpdf import FPDF, XPos, YPos

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
database_name = os.path.join(BASE_DIR, "47915756.sqlite")

print(f"--- Accessing Database: {database_name} ---")

conn = sqlite3.connect(database_name)
cursor = conn.cursor()

cursor.execute("""
    SELECT DISTINCT substr(date, 4, 7) AS mm_yyyy
    FROM Transactions
    WHERE date IS NOT NULL
    ORDER BY substr(date, 7, 4) || substr(date, 4, 2) DESC
    LIMIT 3
""")
months = [row[0] for row in cursor.fetchall()]

print("Months used:", months)

pie_chart_files = []

# 6.3.1 - Pie Charts
for i, month in enumerate(months):
    cursor.execute("""
        SELECT s.category, SUM(ti.baseAmount)
        FROM Transactions t
        JOIN TransactionItems ti ON t.transactionID = ti.transactionID
        JOIN Subcategories s ON t.subcategoryID = s.subcategoryID
        WHERE (t.subcategoryID < 101 OR t.subcategoryID > 105)
        AND t.date LIKE ?
        GROUP BY s.category
    """, (f"%.{month}%",))

    results = cursor.fetchall()
    if not results:
        print(f"No expense data found for {month}")
        continue

    labels = [row[0] for row in results]
    values = [row[1] for row in results]

    plt.figure(figsize=(6, 6))
    plt.pie(values, labels=labels, autopct='%1.1f%%', startangle=140)
    plt.title(f"Expenses for {month}")
    file_name = os.path.join(BASE_DIR, f"pie{i}.png")
    plt.savefig(file_name)
    plt.close()
    pie_chart_files.append(file_name)

# 6.3.2 - Column Charts
income_data = []
expense_data = []
for month in months:
    cursor.execute(
        "SELECT SUM(baseAmount) FROM TransactionItems ti JOIN Transactions t ON ti.transactionID = t.transactionID WHERE t.subcategoryID BETWEEN 101 AND 105 AND t.date LIKE ?",
        (f"%.{month}%",))
    income_data.append(cursor.fetchone()[0] or 0)
    cursor.execute(
        "SELECT SUM(baseAmount) FROM TransactionItems ti JOIN Transactions t ON ti.transactionID = t.transactionID WHERE (t.subcategoryID < 101 OR t.subcategoryID > 105) AND t.date LIKE ?",
        (f"%.{month}%",))
    expense_data.append(cursor.fetchone()[0] or 0)

plt.figure(figsize=(10, 5))
x = range(len(months))
width = 0.35
plt.bar([p - width / 2 for p in x], income_data, width, label="Income", color='skyblue')
plt.bar([p + width / 2 for p in x], expense_data, width, label="Expenses", color='salmon')
plt.xticks(x, months)
plt.title("Income vs Expenses")
plt.legend()
bar_chart_file = os.path.join(BASE_DIR, "Barchart.png")
plt.savefig(bar_chart_file)
plt.close()


# 6.3.3 - Save to PDF (Fixing Deprecation Warnings)
def create_pdf(piecharts, barchart):
    pdf = FPDF()
    pdf_name = os.path.join(BASE_DIR, f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")

    # Bar Chart Page
    pdf.add_page()
    pdf.set_font('helvetica', 'B', 16)
    pdf.cell(200, 10, text="Monthly Financial Report", align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.image(barchart, x=10, y=30, w=190)

    # Pie Chart Pages
    for img in piecharts:
        pdf.add_page()
        pdf.cell(200, 10, text="Expense Breakdown", align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.image(img, x=30, y=40, w=150)

    pdf.output(pdf_name)
    print(f"Report generated: {pdf_name}")

    # Cleanup temporary images
    os.remove(barchart)
    for img in piecharts: os.remove(img)


if __name__ == "__main__":
    create_pdf(pie_chart_files, bar_chart_file)
    conn.close()