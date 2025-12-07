import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import sys
import os

import config

# Add parent directory to path to import config and tools
sys.path.append(r"C:\Users\fkiri\WET-Finance App")

from tools import *
from config import *
from config import TRANSACTION_FILE

def main():
    st.title("Activity Log")

    st.write("Record your week's expenditure and income.")
    st.markdown("---")

    # Load categories
    all_categories = load_categories()
    if isinstance(all_categories, list) and all_categories:
        main_categories = list(all_categories[0].keys())
    else:
        main_categories = list(all_categories.keys()) if isinstance(all_categories, dict) else []

    main_categories = sorted(main_categories)
    income_categories = sorted(load_income_categories())
    payment_methods = ["Cash", "M-Pesa", "Bank Transfer", "Credit Card", "Debit Card", "Other"]

    with st.form(key="expense_form"):
        if "edit_index" not in st.session_state:
            st.session_state.edit_index = None

        transaction_type = st.selectbox("Transaction type", ["Money in (credit)", "Money out (debit)"])
        select_transaction_type = st.form_submit_button("Select")
        date = st.date_input("Transaction Date", value=datetime.today())
        amount = st.number_input("Amount(kes)", min_value=0.0, format="%.2f")
        transaction_fees = st.number_input("Transaction Fees", min_value=0.0, format="%.2f", value=0.0)
        payment_method = st.selectbox("Payment Method", payment_methods)

        # Initialize category variables
        category_value = [
            {"Food & Beverages","Transport","Housing & Rent",
             "Shopping","Utilities","Health","Education","Entertainment",
             "Personal Care","Savings & Investment","Debt Repayment",
             "lent out","Gifts & Donations","Miscellaneous"}]
        subcategory_value = [{"Food & Beverages": ["Supermarket", "Market", "Take-out"],
  "Transport": ["Fuel", "Public Transport", "Cab/taxi", "Parking","transit fee"],
  "Housing & Rent": ["Rent", "Maintenance", "Cleaning"],
  "Shopping": ["electronics", "furniture & decor","household items","plants"],
  "Utilities": ["Electricity", "Water", "Internet", "Airtime"],
  "Health": ["Hospital", "Medicine", "Insurance"],
  "Education": ["School fees", "Books", "Tuition"],
  "Entertainment": ["Netflix", "Outings", "Events"],
  "Personal Care": ["Salon", "Toiletries", "Apparel"],
  "Savings & Investment": ["Mshwari", "Sacco", "Chama","MMF"],
  "Debt Repayment": ["Loan", "Fuliza","loan expenses"],
  "lent out": ["private loans","interest"],
  "Gifts & Donations": ["Gifts","Charity", "Family Support"],
  "Miscellaneous": ["Other", "Transaction charges"]}]

        if transaction_type == "Money in (credit)":
            category_value = st.selectbox("Category", load_income_categories())
            subcategory_value = st.text_input("Sub Category", "None")
            item_description = st.text_input("Item Description (Money In)", "")
        else:
            # For expenses, use the main categories and subcategories
            category_value = st.selectbox("Main Category", main_categories)
            select_category = st.form_submit_button("Select Category")

            # Get subcategories for the selected main category
            subcategories = get_subcategories_for_category(category_value)

            if subcategories:
                subcategory_value = st.selectbox("Sub Category", subcategories)
            else:
                subcategory_value = st.text_input("Sub Category", "")

            item_description = st.text_input("Item Description (money out)", "")

        submitted = st.form_submit_button("Save Transaction")

        if submitted:
            try:
                week = date.isocalendar()[1]

                transactions = load_json_data(TRANSACTION_FILE)

                transaction = {
                    "date": date.strftime("%Y-%m-%d"),
                    "week": week,
                    "amount_kes": amount,  # Use underscore consistently
                    "transaction_fees": transaction_fees,
                    "transaction_type": "credit" if transaction_type == "Money in (credit)" else "debit",
                    # Use underscore
                    "category": category_value,
                    "subcategory": subcategory_value,
                    "payment_method": payment_method,  # Use underscore
                    "item_description_money_in": item_description if transaction_type == "Money in (credit)" else "",
                    "item_description_money_out": item_description if transaction_type == "Money out (debit)" else ""
                }

                transactions.append(transaction)
                if save_json_data(TRANSACTION_FILE, transactions):
                    st.success("Transaction saved successfully!")
                else:
                    st.error("Failed to save transaction.")

            except Exception as e:
                st.error(f"An error occurred: {e}")

    # Export functionality
    st.sidebar.subheader("Export Transactions")
    if st.sidebar.button("Export to CSV"):
        export_transactions_to_csv()


# Financial Summary
st.sidebar.markdown("---")
st.sidebar.subheader("Financial Summary")

transactions = load_json_data(TRANSACTION_FILE)
if transactions:
    df = pd.DataFrame(transactions)
    df = standardize_columns(df)

    # Debug: Check what columns we have
    #st.sidebar.write("🔍 Debug - DataFrame columns:", df.columns.tolist())

    # Ensure we have the required columns
    if 'amount_kes' in df.columns and 'transaction_type' in df.columns:
        df['transaction type'] = df['transaction_type'].str.strip().str.lower()

        total_inflow = df[df['transaction_type'].str.contains('debit', na=False)]['amount_kes'].sum()
        total_outflow = df[df['transaction_type'].str.contains('credit', na=False)]['amount_kes'].sum()
        surplus = total_inflow - total_outflow

        vertical_metric_card("Total Inflow", total_inflow, config.main_colors[0])  # dark
        vertical_metric_card("Total Outflow", total_outflow, config.main_colors[1])  # light
        if surplus > 0:
            vertical_metric_card("Surplus", surplus, config.main_colors[2])  # blue
        else:
            vertical_metric_card('Deficit',surplus,config.main_colors[-1])
    else:
        st.sidebar.warning(f"Missing required columns. Available: {df.columns.tolist()}")


if __name__ == "__main__":
    main()