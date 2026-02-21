import sqlite3
from splitwise import Splitwise
from setting import Consumer_Key, Consumer_Secret, API_key

def read_settings():
    try:
        with open('settings.txt', 'r') as f:
            lines = f.readlines()
            user_id = None
            for line in lines:
                if line.startswith('userID='):
                    user_id = int(line.split('=')[1].strip())
            return user_id
    except FileNotFoundError:
        return None

def write_settings(user_id):
    with open('settings.txt', 'w') as f:
        f.write(f'userID={user_id}\n')

def create_database(user_id):
    conn = sqlite3.connect(f'{user_id}.sqlite')
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS Users (
        userID INTEGER PRIMARY KEY,
        name TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS Groups (
        groupID INTEGER PRIMARY KEY,
        group_name TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS Categories (
        categoryID INTEGER PRIMARY KEY,
        category TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS Subcategories (
        subcategoryID INTEGER PRIMARY KEY,
        category TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS Transactions (
        transactionID INTEGER PRIMARY KEY,
        date TEXT,
        groupID INTEGER,
        subcategoryID INTEGER,
        description TEXT,
        currency TEXT,
        repeatInterval TEXT,
        updated TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS TransactionItems (
        itemID INTEGER PRIMARY KEY AUTOINCREMENT,
        transactionID INTEGER,
        userID INTEGER,
        amount REAL,
        baseAmount REAL
    )''')

    conn.commit()
    conn.close()

def sync_splitwise():
    s = Splitwise(Consumer_Key, Consumer_Secret, api_key=API_key)

    user_id = read_settings()

    if user_id is None:
        current_user = s.getCurrentUser()
        user_id = current_user.id
        write_settings(user_id)

    db_name = f'{user_id}.sqlite'
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    if not cursor.fetchall():
        conn.close()
        create_database(user_id)
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

    friends = s.getFriends()
    current_user = s.getCurrentUser()

    all_users = [(current_user.id, f"{current_user.first_name} {current_user.last_name}")]
    for friend in friends:
        all_users.append((friend.id, f"{friend.first_name} {friend.last_name}"))

    for uid, name in all_users:
        cursor.execute("INSERT OR REPLACE INTO Users (userID, name) VALUES (?, ?)", (uid, name))

    groups = s.getGroups()
    for group in groups:
        cursor.execute("INSERT OR REPLACE INTO Groups (groupID, group_name) VALUES (?, ?)",
                      (group.id, group.name))

    categories = s.getCategories()
    for category in categories:
        cursor.execute("INSERT OR REPLACE INTO Categories (categoryID, category) VALUES (?, ?)",
                      (category.id, category.name))

        if hasattr(category, 'subcategories') and category.subcategories:
            for subcat in category.subcategories:
                cursor.execute("INSERT OR REPLACE INTO Subcategories (subcategoryID, category) VALUES (?, ?)",
                              (subcat.id, category.name))

    expenses = s.getExpenses()

    cursor.execute("SELECT transactionID FROM Transactions")
    existing_transactions = set(row[0] for row in cursor.fetchall())

    api_transaction_ids = set()

    for expense in expenses:
        expense_id = expense.id
        api_transaction_ids.add(expense_id)

        date = expense.date.split('T')[0]
        date_parts = date.split('-')
        formatted_date = f"{date_parts[2]}.{date_parts[1]}.{date_parts[0]}"

        group_id = expense.group_id
        category_id = expense.category.id if expense.category else None
        description = expense.description
        currency = expense.currency_code
        repeat_interval = expense.repeat_interval if hasattr(expense, 'repeat_interval') else None

        updated = expense.updated_at.replace('T', ' ').split('.')[0] if expense.updated_at else None
        if updated:
            updated_parts = updated.split(' ')[0].split('-')
            updated_time = updated.split(' ')[1]
            updated = f"{updated_parts[2]}.{updated_parts[1]}.{updated_parts[0]} {updated_time}"

        if expense_id in existing_transactions:
            cursor.execute("""UPDATE Transactions 
                            SET date=?, groupID=?, subcategoryID=?, description=?, 
                                currency=?, repeatInterval=?, updated=?
                            WHERE transactionID=?""",
                          (formatted_date, group_id, category_id, description,
                           currency, repeat_interval, updated, expense_id))

            cursor.execute("DELETE FROM TransactionItems WHERE transactionID=?", (expense_id,))
        else:
            cursor.execute("""INSERT INTO Transactions 
                            (transactionID, date, groupID, subcategoryID, description, 
                             currency, repeatInterval, updated)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                          (expense_id, formatted_date, group_id, category_id, description,
                           currency, repeat_interval, updated))

        users = expense.users
        for user in users:
            user_id_exp = user.id
            user_share = float(user.owed_share)

            cursor.execute("""INSERT INTO TransactionItems 
                            (transactionID, userID, amount, baseAmount)
                            VALUES (?, ?, ?, NULL)""",
                          (expense_id, user_id_exp, user_share))

    transactions_to_delete = existing_transactions - api_transaction_ids
    for trans_id in transactions_to_delete:
        cursor.execute("DELETE FROM Transactions WHERE transactionID=?", (trans_id,))
        cursor.execute("DELETE FROM TransactionItems WHERE transactionID=?", (trans_id,))

    conn.commit()
    conn.close()

    print("Splitwise sync completed successfully")

if __name__ == "__main__":
    try:
        sync_splitwise()
    except Exception as e:
        print(f"Error during sync: {str(e)}")
        import traceback
        traceback.print_exc()