import glob
import numpy as np
import requests
import sqlite3
import streamlit as st
import pandas as pd
from datetime import datetime, date
from config import *

from pathlib import Path
from typing import Optional, Dict, Any, List

def init_db(conn: sqlite3.Connection):
    c = conn.cursor()
    # Assets table
    c.execute('''
        CREATE TABLE IF NOT EXISTS assets (
            asset_id TEXT PRIMARY KEY,
            asset_item TEXT,
            asset_category TEXT,
            linked_account TEXT,
            purchase_date TEXT,
            purchase_cost REAL,
            depreciation_method TEXT,
            useful_life_years REAL,
            disposal_date TEXT,
            disposal_value REAL,
            notes TEXT
        )
    ''')
    # Transactions table (imported or user logged)
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id TEXT PRIMARY KEY,
            date TEXT,
            transaction_type TEXT,
            category TEXT,
            subcategory TEXT,
            amount REAL,
            linked_account TEXT,
            units REAL,
            unit_price REAL,
            related_asset_id TEXT
        )
    ''')
    # Income (dividends/interest)
    c.execute('''
        CREATE TABLE IF NOT EXISTS incomes (
            income_id TEXT PRIMARY KEY,
            date TEXT,
            income_type TEXT,
            amount REAL,
            asset_id TEXT,
            notes TEXT
        )
    ''')
    # Disposals ledger
    c.execute('''
        CREATE TABLE IF NOT EXISTS disposals (
            disposal_id TEXT PRIMARY KEY,
            asset_id TEXT,
            date TEXT,
            disposal_type TEXT,
            amount REAL,
            notes TEXT
        )
    ''')
    conn.commit()

def get_conn(path=DB_PATH):
    conn = sqlite3.connect(path, check_same_thread=False)
    init_db(conn)
    return conn

def repair_json_file(filepath: Path):
    """
    Attempt to repair a corrupted JSON file by removing invalid lines.
    Returns a cleaned list or empty list.
    """
    repaired_data = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # Try to fix line-by-line
        for line in lines:
            try:
                # Try parsing partial JSON objects
                obj = json.loads(line)
                repaired_data.append(obj)
            except json.JSONDecodeError:
                # Skip broken lines
                continue

        # Save repaired version (backup original first)
        backup_path = filepath.with_suffix('.bak')
        filepath.rename(backup_path)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(repaired_data, f, indent=2, ensure_ascii=False)

        print(f"✅ Repaired JSON saved to {filepath}, backup created at {backup_path}")

    except Exception as e:
        print(f"❌ Failed to repair JSON file {filepath}: {e}")
        return []

    return repaired_data

def vertical_metric_card(label, value, color):
    st.sidebar.markdown(
        f"""
        <div style="
            background-color:{color};
            padding:10px;
            border-radius:10px;
            font-weight:bold;
            color:lightskyblue;
            margin-bottom:10px;
            text-align:center;
        ">
            {label}<br><span style="font-size:15px;">KES {value:,.2f}</span>
        </div>
        """, unsafe_allow_html=True
    )

def horizontal_metric_card(label, value, color):
    try:
        numeric_value = float(value)
        formatted_value = f"{numeric_value:,.2f}"
    except (ValueError, TypeError):
        formatted_value = value  # fallback to raw value if conversion fails

    st.markdown(
        f"""
            <div style="
                background-color:{color};
                padding:18px;
                border-radius:15px;
                font-weight:600;
                color:lightskyblue;
                text-align:center;
                box-shadow:0px 4px 10px rgba(0,0,0,0.2);
            ">
                <div style="font-size:15px;">{label}</div>
                <div style="font-size:20px; margin-top:4px;">KES {formatted_value}</div>
            </div>
            """, unsafe_allow_html=True
    )

def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r'[ /]+', '_', regex=True)
        .str.replace(r'[^\w_]', '', regex=True)
    )

    # remove trailing _1, _2 duplicates
    df.columns = df.columns.str.replace(r'_\d+$', '', regex=True)

    rename_map = {
        'amountkes': 'amount_kes',
        'transactionfees': 'transaction_fees',
        'transactiontype': 'transaction_type',
        'paymentmethod': 'payment_method',
        'itemdescriptionmoneyin': 'item_description_money_in',
        'itemdescriptionmoneyout': 'item_description_money_out',
    }

    df = df.rename(columns=rename_map)
    df = df.loc[:, ~df.columns.duplicated(keep='first')]

    # Add missing expected columns
    expected_cols = [
        'date', 'week', 'amount_kes', 'transaction_fees', 'transaction_type',
        'category', 'subcategory', 'payment_method',
        'item_description_money_in', 'item_description_money_out'
    ]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = pd.NA

    # Convert types
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['amount_kes'] = pd.to_numeric(df['amount_kes'], errors='coerce')

    df = df[expected_cols]
    return df

def debug_standardize_columns_df(df: pd.DataFrame):
    """Debug helper for inspecting data type and column issues."""
    print("\n🔍 Debugging standardized DataFrame")
    print("Columns:", list(df.columns))

    if 'amount(kes)' in df.columns:
        print("🔹 amount(kes) dtype:", df['amount(kes)'].dtype)
        print("🔹 Sample values:", df['amount(kes)'].head().to_list())
    else:
        print("⚠️ 'amount(kes)' column missing!")

    if 'date' in df.columns:
        print("🔹 date dtype:", df['date'].dtype)
        print("🔹 Sample values:", df['date'].head().to_list())
    else:
        print("⚠️ 'date' column missing!")

    return df

def load_json_data(filepath):
    """
    Safely load JSON data with automatic repair if the file is corrupted.
    """
    # If filepath is not absolute, assume it's inside the data folder
    base_dir = Path(r"C:\Users\fkiri\WET-Finance App\data")
    filepath = Path(filepath)
    if not filepath.is_absolute():
        filepath = base_dir / filepath  # join to data folder

    if not filepath.exists():
        print(f"⚠️ File not found: {filepath}")
        return []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    except json.JSONDecodeError:
        print(f"⚠️ Corrupted JSON detected: {filepath}. Attempting automatic repair...")
        return repair_json_file(filepath)

    except Exception as e:
        print(f"❌ Unexpected error loading {filepath}: {e}")
        return []

def save_json_data(filepath, data):
    """
    Safely save JSON data, converting non-serializable types.
    """
    from datetime import datetime
    import numpy as np

    def convert(obj):
        if isinstance(obj, (datetime, pd.Timestamp)):
            return obj.isoformat()
        if isinstance(obj, (float, np.floating)) and np.isnan(obj):
            return None
        return obj

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=convert)
        return True
    except Exception as e:
        print(f"❌ Error saving to {filepath}: {e}")
        return False

def find_csv_files(search_dirs):
    """Return a sorted list of csv file paths found (searches recursively)."""
    files = []
    for d in search_dirs:
        if not os.path.exists(d):
            continue
        # recursive search for csv files
        files.extend(glob.glob(os.path.join(d, "**", "*.csv"), recursive=True))
    # dedupe and sort by modification time (newest first)
    files = sorted(list(dict.fromkeys(files)), key=lambda p: os.path.getmtime(p), reverse=True)
    return files

def load_categories():
    """Load categories from file"""
    return load_json_data(CATEGORY_FILE)

def get_subcategories_for_category(category):
    """Get subcategories for a specific category"""
    categories_data = load_categories()

    # Handle case where data is a list
    if isinstance(categories_data, list) and categories_data:
        # Flatten list until we reach a dict
        while isinstance(categories_data, list) and categories_data:
            categories_data = categories_data[0]

    # Ensure we have a dictionary before calling .get()
    if isinstance(categories_data, dict):
        return categories_data.get(category, [])
    else:
        print("⚠️ Warning: categories_data is not a dict:", type(categories_data))
        return []

def load_income_categories():
    """Load income categories"""
    try:
        if os.path.exists(CATEGORY_FILE):
            with open(CATEGORY_FILE, 'r') as file:
                categories_data = json.load(file)
                return categories_data.get("income_categories", [])
        else:

            return [
                "Bonus", "Debtors", "Dividends", "Honorarium", "Loan",
                "Reimbursement", "Salary", "Savings", "Scholarship Fund",
                "Stipend", "Windfall"
            ]
    except (json.JSONDecodeError, Exception) as e:
        st.error(f"Error loading categories: {str(e)}")
        # Return default categories on error
        return [
            "Bonus", "Debtors", "Dividends", "Honorarium", "Loan",
            "Reimbursement", "Salary", "Savings", "Scholarship Fund",
            "Stipend", "Windfall"
        ]

def clean_dataframe_for_export(df):
    """Clean dataframe for export by handling missing values and dates"""
    df_clean = df.copy()

    # Handle dates
    if 'date' in df_clean.columns:
        df_clean['date'] = pd.to_datetime(df_clean['date'], errors='coerce')
        df_clean = df_clean[df_clean['date'].notna()]
        df_clean['week'] = df_clean['date'].dt.isocalendar().week
        df_clean['date'] = df_clean['date'].dt.strftime("%Y-%m-%d")

    # Fill missing values
    for col in EXPORT_COLUMNS:
        if col not in df_clean.columns:
            if "description" in col or col == "payment method":
                df_clean[col] = ""
            elif col in ["amount(kes)", "transaction fees"]:
                df_clean[col] = 0.0
            elif col == "week":
                df_clean[col] = ""
            else:
                df_clean[col] = ""

    return df_clean

def export_transactions_to_csv():
    """Export transactions to CSV with proper cleaning"""
    transactions = load_json_data(TRANSACTION_FILE)

    if not transactions:
        st.warning("No transactions found to export.")
        return

    df = pd.DataFrame(transactions)
    df = standardize_columns(df)
    df = clean_dataframe_for_export(df)

    # Ensure all export columns exist and in correct order
    for col in EXPORT_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    df = df[EXPORT_COLUMNS]

    # Convert to CSV
    csv_data = df.to_csv(index=False)

    st.download_button(
        label="Download CSV",
        data=csv_data,
        file_name="transactions_export.csv",
        mime="text/csv"
    )

def load_budgets():
    """Load budgets from file"""
    return load_json_data(BUDGET_FILE)

def save_budgets(budgets_data):
    """Save budgets to file"""
    return save_json_data(BUDGET_FILE, budgets_data)

def safe_num(x):
    try:
        return float(x)
    except Exception:
        return 0.0

def compute_progress_for_items(items, overall_budget):
    """
    Returns a list of records with computed fields:
    - amount
    - pct_of_overall
    - pct_display (bounded 0..100)
    """
    rows = []
    total_allocated = 0.0
    for it in items:
        amt = safe_num(it.get("amount", 0))
        total_allocated += amt
        rows.append({"category": it.get("category"),
                     "subcategory": it.get("subcategory"),
                     "amount": amt})
    # compute percent relative to overall_budget
    for r in rows:
        if overall_budget > 0:
            pct = (r["amount"] / overall_budget) * 100
        else:
            pct = 0.0
        r["pct_of_overall"] = pct
        r["pct_display"] = max(0.0, min(pct, 100.0))
    return rows, total_allocated

def generate_id(prefix: str) -> str:
    return f"{prefix}{int(datetime.utcnow().timestamp() * 1000)}"


def load_transactions_from_json(path=TRANSACTION_JSON) -> pd.DataFrame:
    try:
        with open(path, "r") as f:
            data = json.load(f)
        df = pd.DataFrame(data)
        if not df.empty:
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
        return df
    except Exception:
        return pd.DataFrame()


# ---------------------
# Depreciation & Valuation
# ---------------------

def straight_line_depreciation(cost, useful_life_years, years_elapsed):
    try:
        annual = cost / useful_life_years
    except Exception:
        return cost
    val = max(cost - annual * years_elapsed, 0)
    return val


def reducing_balance_depreciation(cost, rate, years_elapsed):
    return cost * ((1 - rate) ** years_elapsed)


def compute_current_value(asset_row: Dict[str, Any], as_of: Optional[date] = None):
    as_of = as_of or date.today()
    cost = float(asset_row['purchase_cost'])
    purchase_date = datetime.strptime(asset_row['purchase_date'], "%Y-%m-%d").date()
    years_elapsed = (as_of - purchase_date).days / 365.25
    method = asset_row.get('depreciation_method', 'straight_line')
    useful = float(asset_row.get('useful_life_years') or 1)
    if method == 'straight_line':
        return straight_line_depreciation(cost, useful, years_elapsed)
    elif method == 'reducing_balance':
        # using 20% default rate
        return reducing_balance_depreciation(cost, 0.2, years_elapsed)
    else:
        return cost


# ---------------------
# ROI / Returns Calculations
# ---------------------

def calculate_roi(asset_id: str, conn: sqlite3.Connection, as_of: Optional[date] = None) -> Dict[str, Any]:
    as_of = as_of or date.today()
    c = conn.cursor()

    # Purchase cost
    c.execute("SELECT purchase_cost, purchase_date FROM assets WHERE asset_id=?", (asset_id,))
    row = c.fetchone()
    if not row:
        return {}
    purchase_cost, purchase_date = row

    # Sum incomes (dividends/interest)
    c.execute("SELECT SUM(amount) FROM incomes WHERE asset_id=?", (asset_id,))
    income_sum = c.fetchone()[0] or 0.0

    # Current market/tracked value: if transactions linked as investments, use market value, else depreciation model
    c.execute("SELECT SUM(units*unit_price) FROM transactions WHERE related_asset_id=?", (asset_id,))
    market_sum = c.fetchone()[0]

    if market_sum is None:
        # fallback to depreciation/current value
        c.execute(
            "SELECT purchase_cost, depreciation_method, useful_life_years, purchase_date FROM assets WHERE asset_id=?",
            (asset_id,))
        a = c.fetchone()
        asset_row = {
            'purchase_cost': a[0],
            'depreciation_method': a[1],
            'useful_life_years': a[2],
            'purchase_date': a[3]
        }
        market_val = compute_current_value(asset_row, as_of)
    else:
        market_val = market_sum

    capital_gain = market_val - purchase_cost
    total_return = capital_gain + income_sum
    roi_pct = (total_return / purchase_cost) * 100 if purchase_cost else None

    return {
        'asset_id': asset_id,
        'purchase_cost': purchase_cost,
        'current_value': market_val,
        'income_earned': income_sum,
        'capital_gain': capital_gain,
        'total_return': total_return,
        'roi_pct': roi_pct
    }


# ---------------------
# Forecasting
# ---------------------

def simple_linear_forecast(history: List[float], periods: int = 12):
    # Fit linear regression to index vs values
    y = np.array(history)
    x = np.arange(len(y))
    if len(y) < 2:
        return np.array(list(y) + [y[-1] if len(y) else 0] * periods)
    A = np.vstack([x, np.ones(len(x))]).T
    m, c = np.linalg.lstsq(A, y, rcond=None)[0]
    future_x = np.arange(len(x), len(x) + periods)
    forecast = m * future_x + c
    return np.concatenate([y, forecast])


# ---------------------
# External Price Hooks (AlphaVantage)
# ---------------------

def fetch_stock_price_alpha_vantage(symbol: str, api_key: str = AV_API_KEY) -> Optional[float]:
    # This is a simple placeholder using AlphaVantage TIME_SERIES_INTRADAY or GLOBAL_QUOTE
    if api_key in (None, "", "YOUR_ALPHA_VANTAGE_KEY"):
        return None
    try:
        url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}"
        r = requests.get(url, timeout=10)
        data = r.json()
        price = data.get('Global Quote', {}).get('05. price')
        if price:
            return float(price)
    except Exception:
        return None
    return None


# ---------------------
# CRUD Operations
# ---------------------

def add_asset(payload: Dict[str, Any], conn: sqlite3.Connection):
    c = conn.cursor()
    asset_id = payload.get('asset_id') or generate_id('AS')
    c.execute('''
        INSERT OR REPLACE INTO assets (asset_id, asset_item, asset_category, linked_account, purchase_date, purchase_cost, depreciation_method, useful_life_years, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        asset_id,
        payload.get('asset_item'),
        payload.get('asset_category'),
        payload.get('linked_account'),
        payload.get('purchase_date'),
        payload.get('purchase_cost'),
        payload.get('depreciation_method'),
        payload.get('useful_life_years'),
        payload.get('notes')
    ))
    conn.commit()
    return asset_id


def add_transaction(tx: Dict[str, Any], conn: sqlite3.Connection):
    c = conn.cursor()
    tx_id = tx.get('tx_id') or generate_id('TX')
    c.execute('''
        INSERT OR REPLACE INTO transactions (tx_id, date, transaction_type, category, subcategory, amount, linked_account, units, unit_price, related_asset_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        tx_id,
        tx.get('date'),
        tx.get('transaction_type'),
        tx.get('category'),
        tx.get('subcategory'),
        tx.get('amount'),
        tx.get('linked_account'),
        tx.get('units'),
        tx.get('unit_price'),
        tx.get('related_asset_id')
    ))
    conn.commit()
    return tx_id


def add_income(rec: Dict[str, Any], conn: sqlite3.Connection):
    c = conn.cursor()
    income_id = rec.get('income_id') or generate_id('IN')
    c.execute('''
        INSERT OR REPLACE INTO incomes (income_id, date, income_type, amount, asset_id, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        income_id,
        rec.get('date'),
        rec.get('income_type'),
        rec.get('amount'),
        rec.get('asset_id'),
        rec.get('notes')
    ))
    conn.commit()
    return income_id


def record_disposal(rec: Dict[str, Any], conn: sqlite3.Connection):
    c = conn.cursor()
    disposal_id = rec.get('disposal_id') or generate_id('DP')
    c.execute('''
        INSERT OR REPLACE INTO disposals (disposal_id, asset_id, date, disposal_type, amount, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        disposal_id,
        rec.get('asset_id'),
        rec.get('date'),
        rec.get('disposal_type'),
        rec.get('amount'),
        rec.get('notes')
    ))
    # Also mark asset disposal date & value
    c.execute('UPDATE assets SET disposal_date=?, disposal_value=? WHERE asset_id=?',
              (rec.get('date'), rec.get('amount'), rec.get('asset_id')))
    conn.commit()
    return disposal_id


# ---------------------
# Integration: Auto-link purchases from saved_transactions.json
# ---------------------

def auto_link_transactions(conn: sqlite3.Connection, json_path=TRANSACTION_JSON):
    df = load_transactions_from_json(json_path)
    if df.empty:
        return 0
    inserted = 0
    for _, r in df.iterrows():
        tx_payload = {
            'tx_id': r.get('tx_id') or None,
            'date': r.get('date').strftime('%Y-%m-%d') if pd.notnull(r.get('date')) else None,
            'transaction_type': r.get('transaction_type'),
            'category': r.get('category'),
            'subcategory': r.get('subcategory'),
            'amount': r.get('amount_kes') or r.get('amount') or 0,
            'linked_account': r.get('linked_account') or r.get('account'),
            'units': r.get('units') or None,
            'unit_price': r.get('unit_price') or None,
            'related_asset_id': None
        }
        add_transaction(tx_payload, conn)
        inserted += 1
    return inserted
