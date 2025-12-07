import plotly.express as px

import config
from tools import *


def main():
    st.title("🍯 Honey Pot")
    st.write("Financial dashboard for tracking net worth and cashflow")

    # Load transactions
    transactions = load_json_data(TRANSACTION_FILE)

    if not transactions:
        st.info("No transactions yet. Start by adding transactions in the Activity Log.")
        return

    df = pd.DataFrame(transactions)
    df = standardize_columns(df)

    # Sidebar: Opening balance
    st.sidebar.subheader("Set Opening Balance")
    opening_balance = st.sidebar.number_input(
        "Enter Opening Balance (Kes)",
        min_value=0.0,
        format="%.2f",
        value=st.session_state.get('opening_balance', 0.0)
    )

    if st.sidebar.button("Save Opening Balance"):
        st.session_state.opening_balance = opening_balance
        st.sidebar.success("Opening balance saved!")

    opening_balance = st.session_state.get('opening_balance', 0.0)

    # Display metrics
    try:
        df = standardize_columns(df)
        print(df.columns)
        # Normalize transaction_type for consistent filtering
        if 'transaction_type' in df.columns:
            df["transaction_type"] = df["transaction_type"].str.strip().str.lower()

        # Create filtered dataframes safely with case-insensitive matching
        income_df = df[df["transaction_type"].str.contains("debit|money in", case=False, na=False)].copy()
        expense_df = df[df["transaction_type"].str.contains("credit|money out", case=False, na=False)].copy()

        # Convert amounts to numeric
        if 'amount_kes' in df.columns:
            df['amount_kes'] = pd.to_numeric(df['amount_kes'], errors='coerce')
        if 'transaction_fees' in df.columns:
            df['transaction_fees'] = pd.to_numeric(df['transaction_fees'], errors='coerce')

        # Calculate metrics with NaN handling
        total_inflow = income_df["amount_kes"].sum() if not income_df.empty else 0.0
        total_outflow = expense_df["amount_kes"].sum() if not expense_df.empty else 0.0
        net_flow = total_inflow - total_outflow

        transaction_costs = df["transaction_fees"].sum() if 'transaction_fees' in df.columns else 0.0

        total_saved = expense_df[
            (expense_df["category"].str.contains("savings & investment", case=False, na=False))
            ]["amount_kes"].sum() if not expense_df.empty else 0.0

        net_worth = (opening_balance + net_flow + total_saved) - transaction_costs
        # Create three columns for horizontal layout

        col1, col2, col3 = st.columns(3, gap="small")

        with col1:
            horizontal_metric_card("Total Inflow", total_inflow, config.main_colors[0])  # dark
            st.markdown(f"<span style='color:mediumseagreen; "
                        f"font-weight:regular;'>Total saved:</span> KES {total_saved:,.2f}",
                        unsafe_allow_html=True)

        with col2:
            horizontal_metric_card("Total Outflow", total_outflow, config.main_colors[1])  # light
            st.markdown(f"<span style='color:mediumseagreen; "
                        f"font-weight:regular;'>Transaction_fees:</span> KES {transaction_costs:,.2f}",
                        unsafe_allow_html=True)

        with col3:
            if net_worth > 0:
                # Calculate delta safely and format currency
                try:
                    # Display metric card
                    horizontal_metric_card(
                        "Net Flow",
                        f"{float(net_flow):.2f}",
                        config.bright_colors[2]
                    )

                    delta_value = net_worth + float(opening_balance)
                    st.markdown(f"<span style='color:mediumseagreen; "
                                f"font-weight:regular;'> Networth:</span> KES {delta_value:,.2f}",
                                unsafe_allow_html=True)
                except (TypeError, ValueError):
                    delta_text = "N/A"

            else:
                horizontal_metric_card(
                    "Net Flow",
                    f"{float(net_flow):.2f}",
                    config.main_colors[-1])

        # Charts
        st.sidebar.subheader("Category Breakdown")

        with st.sidebar:
            # Common legend + layout style
            common_layout = dict(
                legend=dict(
                    orientation="h",  # horizontal legend
                    yanchor="bottom",  # anchor to bottom
                    y=-0.7,  # position slightly below chart
                    xanchor="center",  # center horizontally
                    x=0.5,  # midpoint
                    font=dict(size=10),  # smaller legend font
                    bgcolor="rgba(0,0,0,0)",  # transparent background
                ),
                margin=dict(t=50, b=70),  # balance top/bottom spacing

            )

            # ---- INCOME CHART ----
            if not income_df.empty and 'category' in income_df.columns:
                income_by_cat = income_df.groupby('category')['amount_kes'].sum().reset_index()
                total_income = income_by_cat['amount_kes'].sum()

                fig_income = px.pie(
                    income_by_cat,
                    values='amount_kes',
                    names='category',
                    title='Income by Category',
                    color_discrete_sequence=config.bright_colors,
                    hole=0.4
                )
                fig_income.update_layout(
                    annotations=[dict(
                        text=f"Total<br>kes {total_income:,.0f}",
                        x=0.5, y=0.5,
                        showarrow=False,
                        font=dict(color='white', family='Arial', size=12)
                    )],
                    **common_layout
                )

                st.plotly_chart(fig_income, use_container_width=True)

            # ---- EXPENSE CHART ----
            if not expense_df.empty and 'category' in expense_df.columns:
                expense_by_cat = expense_df.groupby('category')['amount_kes'].sum().reset_index()
                total_expense = expense_by_cat['amount_kes'].sum()

                fig_expense = px.pie(
                    expense_by_cat,
                    values='amount_kes',
                    names='category',
                    title='Expenses by Category',
                    color_discrete_sequence=config.bright_colors,
                    hole=0.4
                )

                fig_expense.update_layout(
                    annotations=[dict(
                        text=f"Total<br>kes {total_expense:,.0f}",
                        x=0.5, y=0.5,
                        showarrow=False,
                        font=dict(color='white', family='Arial', size=12)
                    )],

                    **common_layout
                )

                st.plotly_chart(fig_expense, use_container_width=True)

        # Monthly bar chart
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df = df.dropna(subset=['date'])  # remove invalid dates

            # Create a proper month column
            df['month'] = df['date'].dt.to_period('M').dt.to_timestamp()

            # Group by actual datetime month (keeps order)
            monthly_summary = (
                df.groupby(['month', 'transaction_type'])['amount_kes']
                .sum()
                .reset_index()
                .sort_values('month')
            )

            # Pivot table for easier plotting
            melted_df = monthly_summary.pivot(
                index='month', columns='transaction_type', values='amount_kes'
            ).fillna(0)

            melted_df['net'] =  melted_df.get('debit', 0) - melted_df.get('credit', 0)
            melted_df = melted_df.reset_index()

            st.subheader("📅 Monthly Cashflow Overview")

            # Melt for grouped bar chart
            melted_long = melted_df.melt(
                id_vars=['month'],
                value_vars=['debit', 'credit', 'net'],
                var_name='flow_type',
                value_name='amount_kes'
            )

            # Format x-axis labels as “Jan 2025”
            melted_long['month_str'] = melted_long['month'].dt.strftime('%b %Y')

            # Create bar chart with correct chronological order
            fig = px.bar(
                melted_long,
                x='month_str',
                y='amount_kes',
                color='flow_type',
                color_discrete_sequence=bright_colors,
                barmode='group',
                title='Monthly Inflow, Outflow, and Net Flow',
                category_orders={"month_str": melted_long['month_str'].unique().tolist()}  # preserve order
            )

            st.plotly_chart(fig, use_container_width=True)

        # Recent transactions
        st.subheader("🧾 Recent Transactions")
        recent_df = df.copy()
        recent_df['date'] = pd.to_datetime(recent_df['date'], errors='coerce')
        recent_df = recent_df.sort_values('date', ascending=False).head(5)
        recent_df['date'] = recent_df['date'].dt.strftime('%b %d, %Y')

        display_cols = ['date', 'transaction_type', 'amount_kes', 'category', 'payment method']
        if 'item description (money in)' in recent_df.columns:
            display_cols.append('item description (money in)')
        elif 'item description (money out)' in recent_df.columns:
            display_cols.append('item description (money out)')

        display_cols = [col for col in display_cols if col in recent_df.columns]
        st.dataframe(recent_df[display_cols], use_container_width=True)

    except Exception as e:
        st.error(f"Error processing data: {e}")


if __name__ == "__main__":
    main()
