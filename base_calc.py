import sqlite3
import requests
from collections import defaultdict


SETTINGS_FILE = "settings.txt"
DEFAULT_CURRENCY = "EUR"
FIXER_BASE_URL = "http://data.fixer.io/api"



def read_settings(settings_path=SETTINGS_FILE):
    api_key = None
    user_id = None

    with open(settings_path, "r") as f:
        for line in f:
            if line.startswith("fixer_api_key"):
                api_key = line.split("=")[1].strip()
            elif line.startswith("userID"):
                user_id = line.split("=")[1].strip()

    if not api_key:
        raise ValueError("fixer_api_key not found in settings.txt")
    if not user_id:
        raise ValueError("userID not found in settings.txt")

    return api_key, user_id


def get_db_connection(user_id):
    return sqlite3.connect(f"{user_id}.sqlite")


def get_currency_date_scope(conn):
    cursor = conn.cursor()

    query = """
        SELECT DISTINCT date, currency
        FROM Transactions
        WHERE currency IS NOT NULL
          AND currency != ?
    """

    cursor.execute(query, (DEFAULT_CURRENCY,))
    rows = cursor.fetchall()

    scope = defaultdict(set)
    for date, currency in rows:
        scope[date].add(currency)

    return scope


def get_rates_for_date(api_key, date, currencies):
    symbols = ",".join(currencies)

    url = f"{FIXER_BASE_URL}/{date}"
    params = {
        "access_key": api_key,
        "symbols": symbols
    }

    response = requests.get(url, params=params)
    data = response.json()

    if not data.get("success"):
        raise RuntimeError(f"Fixer API error for date {date}: {data}")

    return data["rates"]


def recalculate_base_amounts():
    api_key, user_id = read_settings()
    conn = get_db_connection(user_id)
    cursor = conn.cursor()

    scope = get_currency_date_scope(conn)

    rates_cache = {}

    for date, currencies in scope.items():
        rates_cache[date] = get_rates_for_date(api_key, date, currencies)

    query = """
        SELECT ti.itemID,
               ti.amount,
               t.currency,
               t.date
        FROM TransactionItems ti
        JOIN Transactions t ON ti.transactionID = t.transactionID
        WHERE ti.baseAmount IS NULL
    """

    cursor.execute(query)
    items = cursor.fetchall()

    for item_id, amount, currency, date in items:
        if currency == DEFAULT_CURRENCY:
            base_amount = amount
        else:
            rate = rates_cache[date][currency]
            base_amount = amount / rate

        cursor.execute(
            """
            UPDATE TransactionItems
            SET baseAmount = ?
            WHERE itemID = ?
            """,
            (round(base_amount, 2), item_id)
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    recalculate_base_amounts()
    print("Task 3 completed: baseAmount recalculated in EUR.")
