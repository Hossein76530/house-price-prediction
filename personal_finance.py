import runpy
import os

def run_file(file_name):
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    target_path = os.path.join(BASE_DIR, file_name)

    if os.path.exists(target_path):
        runpy.run_path(target_path, run_name="__main__")
    else:
        print(f"Error: {file_name} not found at {target_path}")

print("Personal Finance Application Started")

print("Running Splitwise Sync...")
run_file("sync.py")

print("Running Default Currency...")
run_file("base_calc.py")

while True:
    print("PERSONAL FINANCE MENU")
    print("1) Add Income")
    print("2) Unrecorded Transaction")
    print("3) Balance Prediction PDF")
    print("4) Generate Monthly Reports PDF")
    print("0) Exit")

    choice = input("Choose option: ").strip()

    if choice == "1":
        run_file("income.py")
    elif choice == "2":
        run_file("unrec_transact.py")
    elif choice == "3":
        run_file("prediction.py")
    elif choice == "4":
        run_file("reporting.py")
    elif choice == "0":
        print("Exiting Application")
        break
    else:
        print("Invalid choice. Please select 0-4.")