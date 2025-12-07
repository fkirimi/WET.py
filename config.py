from pathlib import Path
import json
import os

# Set base directory explicitly to your project data folder
BASE_DIR = Path(r"C:\Users\fkiri\WET-Finance App\data")
DB_PATH = "assets.db"
TRANSACTION_JSON = "saved_transactions.json"
AV_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY", "YOUR_ALPHA_VANTAGE_KEY")  # Replace with your key

#main_colors are in order: dark blue, grey, faded blue,
main_colors = ['#1e1f33','#404264','#5C6BCE',"#F28C8C", "#E5E57F",
               "#7DDC90", "#5C6BCE", "#C278E3",'#D95555']

'''dark_colors = ['midnightblue', 'darkslateblue', 'darkolivegreen',
               'darkslategray', 'darkblue', 'darkmagenta', 'darkred',
               'darkgreen', 'navy', 'purple', 'maroon', 'saddlebrown']'''

dark_colors = ['#191970', '#483D8B', '#556B2F', '#2F4F4F', '#00008B',
               '#8B008B', '#8B0000', '#006400', '#000080',
               '#800080', '#800000', '#8B4513']

light_colors = ['#B57EDC', '#25FFFF', '#26E3E0', '#4ACADE',
                '#38A6D9', '#4076D9', '#3854BD']

bright_colors = ['#4E7DA6', '#78BFB8', '#F27F1B', '#D95555', '#F2F2F2']

# Ensure directory exists
BASE_DIR.mkdir(parents=True, exist_ok=True)

# Create/define data files inside the /data directory
CATEGORY_FILE = BASE_DIR / "categories.json"
TRANSACTION_FILE = BASE_DIR / "transactions.json"
BUDGET_FILE = BASE_DIR / "budgets.json"
SAVED_TRANSACTIONS_FILE = BASE_DIR / "saved_transactions.json"


# Standard column mappings
STANDARD_COLUMNS = {
    "Transaction Name": "transaction name",
    "Date": "date",
    "Amount(Kes)": "amount(kes)",
    "Category": "category",
    "Sub Category": "subcategory",
    "Status": "status",
    "Transaction Type": "transaction type",
    "Transaction Fees": "transaction fees",
    "item description (money in)": "item description (money in)",
    "item description (money out)": "item description (money out)",
    "Payment Method": "payment method"
}

EXPORT_COLUMNS = [
    'date', 'week', 'transaction_fees', 'transaction_type', 'category',
    'subcategory', 'payment_method', 'item_description_money_in',
    'item_description_money_out', 'amount_kes', 'transaction_fees',
    'transaction_type', 'payment_method'
]

EXPECTED_COLUMNS = [
    "date",
    "week",
    "amount(kes)",
    "transaction fees",
    "transaction type",
    "category",
    "subcategory",
    "payment method",
    "item description (money in)",
    "item description (money out)",
]
# Initialize default categories
DEFAULT_CATEGORIES = {
    "Savings & Investment": ["Mshwari", "Sacco", "Chama", "MMF"],
    "Loan Debt Repayment": ["Loan", "Fuliza", "loan expenses"],
    "Housing & Rent": ["Rent", "Maintenance", "Cleaning"],
    "Food & Beverages": ["Supermarket", "Market", "Take-out"],
    "Shopping": ["electronics", "furniture & decor", "household items", "plants"],
    "Entertainment": ["Netflix", "Outings", "Events"],
    "Gifts & Donations": ["Gifts", "Charity", "Family Support"],
    "Transport": ["Fuel", "Public Transport", "Cab/taxi", "Parking", "transit fee"],
    "Debtors lent out": ["private loans", "interest"],
    "Miscellaneous": ["Other", "Transaction charges"],
    "Utilities": ["Electricity", "Water", "Internet", "Airtime"],
    "Personal Care": ["Salon", "Toiletries", "Apparel"],
    "Health": ["Hospital", "Medicine", "Insurance"],
    "Education": ["School fees", "Books", "Tuition"],
    "Reimbursement": ["Expense claims", "Refunds"]
}


# Initialize files
def initialize_files():
    """Initialize all required data files"""
    files = [TRANSACTION_FILE, BUDGET_FILE, CATEGORY_FILE, SAVED_TRANSACTIONS_FILE]
    for file_path in files:
        if not file_path.exists():
            with open(file_path, 'w') as f:
                json.dump([], f)

    # Initialize categories if empty
    if CATEGORY_FILE.stat().st_size == 0:
        with open(CATEGORY_FILE, 'w') as f:
            json.dump(DEFAULT_CATEGORIES, f, indent=4)


# Call initialization
initialize_files()