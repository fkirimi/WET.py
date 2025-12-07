"""
Asset Manager - Streamlit App (Full App Page)
Features implemented (first full iteration):
- Persistent storage using SQLite (assets, transactions, dividends/interest, disposals)
- Integration with saved_transactions.json (auto-link purchases to assets)
- ROI calculations: dividends/interest vs capital gains, total ROI
- Category dashboards with Plotly pie charts and time series
- Forecasting using numpy (linear projection) with optional statsmodels fallback
- Matplotlib/Plotly dashboard charts
- Placeholder/API hook for live stock prices (AlphaVantage)
- NAV-based fund valuation support (user-entered NAV or calculated from transactions)
- Automatic depreciation schedule generator (straight-line & reducing balance)
- Asset disposal workflow (sell/scrap/transfer) with ledger entries

How to use:
- Save this file as `Asset_Manager_Streamlit_App.py` in your Streamlit app folder.
- Ensure dependencies are installed: streamlit, pandas, numpy, plotly, sqlalchemy (optional), requests
- Run: `streamlit run Asset_Manager_Streamlit_App.py`

Notes:
- AlphaVantage integration requires an API key; paste it in the settings section or set AV_API_KEY env var.
- The app will create `assets.db` (SQLite) in the same folder. It will also read `saved_transactions.json` if present.

"""

import plotly.express as px
import plotly.graph_objects as go

from tools import *


conn = get_conn()


# run auto-link on startup (non-destructive)
try:
    auto_link_transactions(conn)
except Exception:
    pass

# ---------------------
# Streamlit UI
# ---------------------

st.set_page_config(page_title="Asset Manager", layout="wide")
st.title("📦 Asset & Investment Manager")

# Sidebar: Settings & quick actions
with st.sidebar.expander("Settings & Quick Actions", expanded=True):
    st.write("Database: ", DB_PATH)
    st.write("Transaction JSON: ", TRANSACTION_JSON)
    api_key = st.text_input("AlphaVantage API Key (optional)",
                            value=AV_API_KEY if AV_API_KEY != "YOUR_ALPHA_VANTAGE_KEY" else "")
    if api_key:
        AV_API_KEY = api_key
    if st.button("Force re-import transactions from JSON"):
        n = auto_link_transactions(conn)
        st.success(f"Imported {n} transactions (duplicates may be overwritten by tx_id).")

# Main layout
col1, col2 = st.columns([1.2, 1])

with col1:

    with st. expander("➕ Add / Edit Asset"):
        with st.form("asset_form"):
            asset_item = st.text_input("Asset Item")
            asset_category = st.selectbox("Category",
                                          ["Tangible", "Financial", "Property", "Vehicle", "Intangible", "Other"])
            linked_account = st.text_input("Linked Account")
            purchase_date = st.date_input("Purchase Date", value=date.today())
            purchase_cost = st.number_input("Purchase Cost (KES)", min_value=0.0, value=0.0, step=100.0)
            depreciation_method = st.selectbox("Depreciation Method", ["straight_line", "reducing_balance", "none"])
            useful_life_years = st.number_input("Useful Life (years)", min_value=0.0, value=3.0)
            notes = st.text_area("Notes (optional)")
            submit = st.form_submit_button("Save Asset")

        if submit:
            payload = {
                'asset_item': asset_item,
                'asset_category': asset_category,
                'linked_account': linked_account,
                'purchase_date': purchase_date.strftime('%Y-%m-%d'),
                'purchase_cost': purchase_cost,
                'depreciation_method': depreciation_method,
                'useful_life_years': useful_life_years,
                'notes': notes
            }
            aid = add_asset(payload, conn)
            st.success(f"Asset saved: {aid}")

    st.markdown("---")

    with st. expander("🧾 Record Income (Dividend / Interest)"):
        with st.form("income_form"):
            assets_df = pd.read_sql("SELECT asset_id, asset_item FROM assets", conn)
            asset_choice = st.selectbox("Asset", options=assets_df['asset_id'].tolist() if not assets_df.empty else [""],
                                        format_func=lambda x:
                                        assets_df.loc[assets_df['asset_id'] == x, 'asset_item'].values[
                                            0] if x != "" else "")
            income_date = st.date_input("Date", value=date.today(), key='income_date')
            income_type = st.selectbox("Income Type", ["Dividend", "Interest", "Other"])
            income_amount = st.number_input("Amount (KES)", min_value=0.0)
            income_notes = st.text_input("Notes")
            inc_submit = st.form_submit_button("Record Income")
            if inc_submit:
                if asset_choice:
                    inc_payload = {
                        'date': income_date.strftime('%Y-%m-%d'),
                        'income_type': income_type,
                        'amount': income_amount,
                        'asset_id': asset_choice,
                        'notes': income_notes
                    }
                    add_income(inc_payload, conn)
                    st.success("Income recorded")
                else:
                    st.error("No asset selected")

    st.markdown("---")
    with st. expander("♻️ Disposal / Transfer"):
        with st.form("disposal_form"):
            assets_df2 = pd.read_sql("SELECT asset_id, asset_item FROM assets", conn)
            dispose_asset = st.selectbox("Asset to dispose",
                                         options=assets_df2['asset_id'].tolist() if not assets_df2.empty else [""],
                                         format_func=lambda x:
                                         assets_df2.loc[assets_df2['asset_id'] == x, 'asset_item'].values[
                                             0] if x != "" else "")
            disposal_date = st.date_input("Disposal Date", value=date.today())
            disposal_type = st.selectbox("Type", ["Sell", "Scrap", "Transfer"])
            disposal_amount = st.number_input("Proceeds / Recovery Amount (KES)", min_value=0.0)
            disposal_notes = st.text_area("Notes")
            ds_submit = st.form_submit_button("Record Disposal")
            if ds_submit:
                if dispose_asset:
                    rec = {
                        'asset_id': dispose_asset,
                        'date': disposal_date.strftime('%Y-%m-%d'),
                        'disposal_type': disposal_type,
                        'amount': disposal_amount,
                        'notes': disposal_notes
                    }
                    record_disposal(rec, conn)
                    st.success("Disposal recorded")
                else:
                    st.error("No asset selected")


with col2:
    with st.expander("Portfolio overview chart"):
        # Load assets and compute values
        assets_df = pd.read_sql("SELECT * FROM assets", conn)
        if not assets_df.empty:
            # Compute current value column
            assets_df['current_value'] = assets_df.apply(lambda r: compute_current_value(r.to_dict()), axis=1)
            assets_df['purchase_cost'] = assets_df['purchase_cost'].astype(float)
            assets_df['gain_loss'] = assets_df['current_value'] - assets_df['purchase_cost']

            # Pie chart: asset distribution
            fig_pie = px.pie(assets_df, names='asset_category', values='current_value',
                             title='Asset Distribution by Category')
            st.plotly_chart(fig_pie, use_container_width=True)


        else:
            st.info("No assets logged yet.")

st.markdown("---")
st.header("Assets Snapshot")
# Table summary
st.dataframe(assets_df[['asset_id',
                        'asset_item',
                        'asset_category',
                        'purchase_cost',
                        'current_value',
                        'gain_loss']])

# Bar: top holdings
fig_bar = px.bar(assets_df.sort_values('current_value', ascending=False).head(10), x='asset_item',
                             y='current_value', title='Top Assets by Current Value')
st.plotly_chart(fig_bar, use_container_width=True)


st.header("🔎 ROI Snapshot")
if not assets_df.empty:
    roi_results = [calculate_roi(aid, conn) for aid in assets_df['asset_id'].tolist()]
    roi_df = pd.DataFrame(roi_results)
    st.dataframe(roi_df)

    with col2:

        with st.expander("Total return by Asset"):
            if not roi_df.empty:

                # Pie of returns split
                fig_returns = px.pie(roi_df, names='asset_id', values='total_return', title='Total Return by Asset')
                st.plotly_chart(fig_returns, use_container_width=True)

    # Forecasting demo: aggregated portfolio value over time
    st.markdown("---")
    st.header("📈 Forecasting (Simple Linear)")
    if not assets_df.empty:
        # Build a simple historical series: sum of purchase_cost by year (proxy)
        # For better forecasting, link actual market values over time.
        txn_df = pd.read_sql("SELECT * FROM transactions", conn)
        # Create annual snapshot (purchase cost additions)
        if not txn_df.empty:
            txn_df['date'] = pd.to_datetime(txn_df['date'])
            annual = txn_df.groupby(txn_df['date'].dt.year)['amount'].sum().reindex(
                range(txn_df['date'].dt.year.min(), txn_df['date'].dt.year.max() + 1), fill_value=0)
            history = annual.values
        else:
            # fallback: use asset purchase costs by purchase year
            assets_df['purchase_year'] = pd.to_datetime(assets_df['purchase_date']).dt.year
            annual = assets_df.groupby('purchase_year')['purchase_cost'].sum().reindex(
                range(int(assets_df['purchase_year'].min()), int(assets_df['purchase_year'].max()) + 1), fill_value=0)
            history = annual.values

        periods = st.slider("Forecast periods (months)", min_value=1, max_value=60, value=12)
        forecasted = simple_linear_forecast(list(history), periods=periods)
        x_full = list(range(len(forecasted)))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(range(len(history))), y=history, mode='lines+markers', name='Historical'))
        fig.add_trace(
            go.Scatter(x=list(range(len(history), len(history) + periods)), y=forecasted[len(history):], mode='lines',
                       name='Forecast'))
        fig.update_layout(title='Simple Linear Forecast of Portfolio Additions', xaxis_title='Period Index',
                          yaxis_title='KES')
        st.plotly_chart(fig, use_container_width=True)

# Lower section: Asset detail and tools
st.markdown("---")
st.header("🔧 Asset Tools & Reports")

colA, colB = st.columns(2)
with colA:
    st.subheader("Lookup Asset")
    aid_lookup = st.text_input("Enter Asset ID (e.g., AS163...) or choose from list")
    if st.button("Load Asset"):
        if not aid_lookup:
            st.error("Provide an asset id")
        else:
            df_a = pd.read_sql("SELECT * FROM assets WHERE asset_id=?", conn, params=(aid_lookup,))
            if df_a.empty:
                st.warning("Asset not found")
            else:
                a = df_a.iloc[0].to_dict()
                st.json(a)
                st.write("Computed current value (depreciation/valuation):", compute_current_value(a))
                st.write("ROI snapshot:", calculate_roi(aid_lookup, conn))

with colB:
    st.subheader("Live Price / NAV Pull")
    symbol = st.text_input("Ticker/Symbol (for AlphaVantage)")
    if st.button("Fetch Live Price") and symbol:
        price = fetch_stock_price_alpha_vantage(symbol, api_key=AV_API_KEY)
        if price:
            st.success(f"Live price for {symbol}: {price}")
        else:
            st.warning("Price not available (check API key or symbol)")

st.markdown("---")
st.caption(
    "This is a fully functional first iteration. You can extend the forecasting model, connect to real market data providers, and add more finance-grade analytics (IRR, XIRR, time-weighted returns).")

# End of app

