import sqlite3
from datetime import datetime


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
        print("Settings file not found. Please run sync first.")
        return None


def setup_income_categories(cursor):
    cursor.execute("SELECT categoryID FROM Categories WHERE categoryID=100")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO Categories (categoryID, category) VALUES (100, 'Income')")

    subcategories = [
        (101, 100, 'Salary'),
        (102, 100, 'Business'),
        (103, 100, 'Gifts'),
        (104, 100, 'Grants'),
        (105, 100, 'Other')
    ]

    for subcat_id, cat_id, subcat_name in subcategories:
        cursor.execute("SELECT subcategoryID FROM Subcategories WHERE subcategoryID=?", (subcat_id,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO Subcategories (subcategoryID, category) VALUES (?, ?)",
                           (subcat_id, 'Income'))


def get_next_transaction_id(cursor):
    cursor.execute("SELECT MAX(transactionID) FROM Transactions")
    result = cursor.fetchone()[0]
    if result is None:
        return 1
    return result + 1


def input_income():
    user_id = read_settings()
    if user_id is None:
        return

    db_name = f'{user_id}.sqlite'

    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        setup_income_categories(cursor)
        conn.commit()

        print("\nIncome Categories:")
        print("1. Salary")
        print("2. Business")
        print("3. Gifts")
        print("4. Grants")
        print("5. Other")

        while True:
            try:
                category_choice = input("\nSelect income category (1-5): ").strip()
                if category_choice in ['1', '2', '3', '4', '5']:
                    subcategory_id = 100 + int(category_choice)
                    break
                else:
                    print("Invalid choice. Please enter a number between 1 and 5.")
            except ValueError:
                print("Invalid input. Please enter a number.")

        while True:
            date_input = input("Enter date (dd.mm.yyyy): ").strip()
            try:
                datetime.strptime(date_input, '%d.%m.%Y')
                break
            except ValueError:
                print("Invalid date format. Please use dd.mm.yyyy")

        while True:
            try:
                amount = float(input("Enter amount in EUR: ").strip())
                if amount > 0:
                    break
                else:
                    print("Amount must be positive.")
            except ValueError:
                print("Invalid amount. Please enter a number.")

        description = input("Enter description (optional): ").strip()
        if not description:
            category_names = {101: 'Salary', 102: 'Business', 103: 'Gifts',
                              104: 'Grants', 105: 'Other'}
            description = f"Income - {category_names[subcategory_id]}"

        transaction_id = get_next_transaction_id(cursor)

        now = datetime.now()
        updated = now.strftime('%d.%m.%Y %H:%M:%S')

        cursor.execute("""INSERT INTO Transactions
                          (transactionID, date, groupID, subcategoryID, description,
                           currency, repeatInterval, updated)
                          VALUES (?, ?, NULL, ?, ?, 'EUR', NULL, ?)""",
                       (transaction_id, date_input, subcategory_id, description, updated))

        cursor.execute("""INSERT INTO TransactionItems
                              (transactionID, userID, amount, baseAmount)
                          VALUES (?, ?, ?, ?)""",
                       (transaction_id, user_id, amount, amount))

        conn.commit()
        conn.close()

        print("\nIncome added successfully!")

    except sqlite3.Error as e:
        print(f"Database error: {str(e)}")
    except Exception as e:
        print(f"Error: {str(e)}")


if __name__ == "__main__":
    input_income()