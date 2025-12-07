import streamlit as st
import pandas as pd
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import *
from config import *


def main():
    st.title("Budget Management")

    # Load data
    categories_data = load_categories()
    if isinstance(categories_data, list) and categories_data:
        categories = list(categories_data[0].keys())
    else:
        categories = list(categories_data.keys())

    categories = sorted(categories)

    current_year = datetime.now().year
    months = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]

    selected_month = st.selectbox("Select Month", months, index=datetime.now().month - 1)
    selected_week = st.selectbox("Select Week", [f"Week {i}" for i in range(1, 53)],
                                 index=min(datetime.now().isocalendar().week - 1, 51))

    period_key = f"{selected_month} {current_year} - {selected_week}"

    # Initialize budget data
    budgets = load_budgets()
    period_budget = next((b for b in budgets if b.get('period') == period_key), {
        'period': period_key,
        'overall_budget': 0,
        'items': []
    })

    # Overall budget
    overall_budget = st.number_input(
        f"Set overall weekly budget for {period_key} (Kes):",
        min_value=0,
        step=1000,
        value=period_budget['overall_budget']
    )

    # Add budget items
    with st.form("add_budget_item"):
        st.subheader("Add Budget Item")
        category = st.selectbox("Category", categories)
        select_category = st.form_submit_button("Select Category")
        subcategories = get_subcategories_for_category(category)
        subcategory = st.selectbox("Subcategory", [""] + subcategories) if subcategories else st.text_input(
            "Subcategory")
        amount = st.number_input("Amount (Kes)", min_value=0, step=100)

        if st.form_submit_button("Add to Budget"):
            new_item = {
                'category': category,
                'subcategory': subcategory,
                'amount': amount
            }
            period_budget['items'].append(new_item)
            period_budget['overall_budget'] = overall_budget

            # Update budgets list
            if period_budget not in budgets:
                budgets.append(period_budget)

            if save_json_data(BUDGET_FILE, budgets):
                st.success("Budget item added!")
            else:
                st.error("Failed to save budget item.")

    # Display and edit budget items
    if period_budget['items']:
        st.subheader(f"Budget Items for {period_key}")
        df = pd.DataFrame(period_budget['items'])
        edited_df = st.data_editor(df, num_rows="dynamic")

        if st.button("Save Changes"):
            period_budget['items'] = edited_df.to_dict('records')
            if save_json_data(BUDGET_FILE, budgets):
                st.success("Budget updated!")

    # Budget progress
    if period_budget['items']:
        total_allocated = sum(item['amount'] for item in period_budget['items'])
        allocation_percent = (total_allocated / overall_budget * 100) if overall_budget > 0 else 0

        st.sidebar.subheader("Budget Progress")
        st.sidebar.progress(min(allocation_percent / 100, 1.0))
        st.sidebar.write(f"KES {total_allocated:,.0f} of KES {overall_budget:,.0f} allocated")

        if allocation_percent > 100:
            st.sidebar.warning("Budget exceeded!")
        elif allocation_percent >= 80:
            st.sidebar.info("Close to budget limit")
        else:
            st.sidebar.success("Within budget")


if __name__ == "__main__":
    main()