import sqlite3
from splitwise import Splitwise
from datetime import datetime

database_name = "47915756.sqlite"

def read_settings():
    settings = {}
    try:
       with open("settings.txt","r") as f:
           for line in f:
               if "=" in line:
                   key, value = line.strip().split("=", 1)
                   settings[key.strip()] = value.strip().replace('"','').replace("'","")
    except FileNotFoundError:
        print("Settings file not found")
    return settings

def calculate_total_amount(user_id):
    conn = sqlite3.connect(database_name)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT SUM(baseAmount) FROM TransactionItems 
        WHERE userID = ? AND transactionID IN (
            SELECT transactionID FROM Transactions WHERE subcategoryID between 101 and 105 
        )
    ''', (user_id,))
    NetIncome = cursor.fetchone()[0] or 0.0

    cursor.execute('''
        SELECT SUM(baseAmount) FROM TransactionItems 
        WHERE userID =? AND transactionID IN(
            SELECT transactionID FROM Transactions WHERE subcategoryID < 101 OR subcategoryID > 105 
        )
    ''', (user_id,))
    NetExpenses = cursor.fetchone()[0] or 0.0

    conn.close()
    return float(NetIncome), float(NetExpenses)

def net_debt_from_api(split_obj):
    friends = split_obj.getFriends()

    amount_user_owes = 0.0
    amount_user_owed = 0.0

    for friend in friends:
        balances = friend.getBalances()

        for bal in balances:
            if bal.getCurrencyCode() != "EUR":
                continue

            amount=float(bal.getAmount())

            if amount >= 0:
                amount_user_owed += amount
            else:
                amount_user_owes += (-amount)

    net_debt = amount_user_owes - amount_user_owed
    return float(net_debt)

def unrecorded_amount(user_id,NetIncome,NetExpenses,net_debt):
    conn = sqlite3.connect(database_name)
    cursor = conn.cursor()

    fact_balance = float(input('Enter your Fact Balance(EUR): ').strip())
    unrecorded = NetIncome - NetExpenses + net_debt - fact_balance

    if abs(unrecorded) < 1e-9 :
        print("No unrecorded transaction")
        conn.close()
        return 0.0

    if unrecorded > 0:
        sub_id = 105
        desc ="Unrecorded Income Amount Adjusted"
        print(f"unrecorded amount:{unrecorded:>10.2f} EUR(Income)")
    else :
        sub_id = 200
        desc = "Unrecorded Expenses amount adjusted"
        print(f"unrecorded amount:{abs(unrecorded):>10.2f} EUR(Expenses)")

    cursor.execute("SELECT COALESCE(MAX(transactionID), 0) FROM Transactions")
    t_id = int(cursor.fetchone()[0]) + 1

    today = datetime.now().strftime('%d.%m.%Y')
    updated = datetime.now().strftime('%d.%m.%Y')

    cursor.execute("""
        INSERT INTO Transactions (transactionID,date,groupID,subcategoryID,description,currency,repeatInterval,updated)
        VALUES (?, ?, NULL, ?, ?,'EUR', NULL, ?)
    """,(t_id, today, sub_id, desc,updated))

    cursor.execute("""
            INSERT INTO TransactionItems (transactionID,userID,amount,baseAmount)
            VALUES (?,?,?,?)
        """, (t_id, user_id, abs(unrecorded), abs(unrecorded)))

    conn.commit()
    conn.close()
    return float(unrecorded)

if __name__ == "__main__":
        settings = read_settings()

        user_id = int(settings.get("userID"))
        consumer_key = settings.get("Consumer_Key")
        consumer_secret = settings.get("Consumer_Secret")
        api_key = settings.get("API_key")

        if not all([consumer_key, consumer_secret, api_key]):
            print("invalid settings")
        else:
            split_obj = Splitwise(
                consumer_key,
                consumer_secret,
                api_key=api_key
            )

            income,expenses = calculate_total_amount(user_id)
            debt = net_debt_from_api(split_obj)
            total_unrecorded = unrecorded_amount(user_id,income,expenses,debt)

            print(f"Total Income:   {income:.2f} EUR")
            print(f"Total Expenses: {expenses:.2f} EUR")
            print(f"Net Debt:       {debt:.2f} EUR")
            print(f"Unrecorded:     {total_unrecorded:.2f} EUR")