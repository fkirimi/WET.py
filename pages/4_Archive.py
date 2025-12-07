import streamlit as st
import pandas as pd
import plotly.express as px
import os
import sys
from datetime import datetime
import shutil
import glob
import streamlit as st
import pandas as pd
import plotly.express as px

import config


# Add project root to path for local imports
sys.path.append(r"C:\Users\fkiri\Dropbox (Personal)\Frank files\3. PROJECTS\py_2025\WET-Finance App")


from tools import standardize_columns, load_json_data, save_json_data, export_transactions_to_csv
from config import SAVED_TRANSACTIONS_FILE, dark_colors
from tools import find_csv_files

def main():
    st.title("📦 Archive & Data Management")

    # Load your JSON file
    file_path = r"C:\Users\fkiri\Dropbox (Personal)\Frank files\3. PROJECTS\py_2025\WET-Finance App\WET 3.0\saved_transactions.json"
    df = pd.read_json(file_path)

    # Clean and prepare data
    df['amount(kes)'] = pd.to_numeric(df['amount(kes)'], errors='coerce')
    df = df.dropna(subset=['amount(kes)', 'category', 'payment method'])

    # Group by category and payment method
    grouped = df.groupby(['category', 'payment method'], as_index=False)['amount(kes)'].sum()

    # Plotly bar chart
    fig = px.bar(
        grouped,
        x='category',
        y='amount(kes)',
        color='payment method',
        color_discrete_sequence=config.bright_colors,
        title='Total Spending by Category and Payment Method',
        labels={'amount(kes)': 'Amount (KES)'},
        height=600
    )
    st.plotly_chart(fig, use_container_width=True)
    # Show in Streamlit


    with st.sidebar:
        # --- Build candidate search directories ---
        page_dir = os.path.dirname(os.path.abspath(__file__))            # pages/
        project_root = os.path.dirname(page_dir)                         # project root
        cwd = os.getcwd()                                                # current working dir (where process started)
        data_dir = os.path.join(project_root, "data")
        parent_dir = os.path.dirname(project_root)

        search_dirs = [project_root, cwd, data_dir, parent_dir]

        # Allow user to add an extra path if needed
        extra_path = st.text_input("Optional: additional folder to search for CSVs (full path)", value="")
        if extra_path:
            search_dirs.insert(0, extra_path)

        # Find CSV files
        csv_paths = find_csv_files(search_dirs)

        # Helpful debug info (collapsed)
        with st.expander("Show CSV search details (where app looked)"):
            st.write("Search directories (in order):", search_dirs)
            if csv_paths:
                st.write(f"Found {len(csv_paths)} CSV files:")
                for p in csv_paths:
                    st.write(f"- {p}")
            else:
                st.write("No CSV files found in the search directories.")

        # If no CSVs found, allow file upload fallback
        uploaded_file = None
        if not csv_paths:
            st.warning("No CSV files discovered automatically. You can upload a CSV file instead.")
            uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

        # If CSVs exist, let user pick one (show basename)
        selected_disk_csv = None
        if csv_paths:
            # present basenames but keep full path mapping
            basenames = [os.path.relpath(p, project_root) for p in csv_paths]
            sel = st.selectbox("Select a CSV file to import", basenames)
            # map back to full path
            selected_disk_csv = csv_paths[basenames.index(sel)]

        # final source selection: prefer uploaded file if present
        df = None
        csv_was_on_disk = False
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file)
                st.success("✅ CSV uploaded successfully.")
            except Exception as e:
                st.error(f"Failed to read uploaded CSV: {e}")
                return
        elif selected_disk_csv:
            try:
                df = pd.read_csv(selected_disk_csv)
                st.success(f"✅ Loaded CSV from disk: {os.path.basename(selected_disk_csv)}")
                csv_was_on_disk = True
            except Exception as e:
                st.error(f"Failed to read CSV from disk: {e}")
                return
        else:
            st.info("No CSV chosen. Upload a file or place one in the project folder and refresh.")
            return

    # show preview
    st.subheader("Preview")
    st.dataframe(df.head())

    # Standardize columns
    try:
        df = standardize_columns(df)
        st.info(f"Columns standardized. Total records: {len(df)}")
    except Exception as e:
        st.error(f"Column cleaning failed: {e}")
        return

    # Show a confirm import button (prevents accidental double imports)
    if st.button("Import selected CSV into Transactions"):
        # Load existing transactions
        existing_transactions = load_json_data(SAVED_TRANSACTIONS_FILE)
        new_transactions = df.to_dict("records")
        all_transactions = existing_transactions + new_transactions

        if save_json_data(SAVED_TRANSACTIONS_FILE, all_transactions):
            st.success(f"✅ Imported {len(new_transactions)} transactions!")

            # If the CSV came from disk (not uploaded), move it to archive dir
            if csv_was_on_disk and selected_disk_csv:
                archive_dir = os.path.join(project_root, "data", "archive")
                os.makedirs(archive_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                archived_name = f"{os.path.splitext(os.path.basename(selected_disk_csv))[0]}_{timestamp}.csv"
                archived_path = os.path.join(archive_dir, archived_name)
                try:
                    shutil.move(selected_disk_csv, archived_path)
                    st.success(f"📁 Moved '{os.path.basename(selected_disk_csv)}' to archive as `{archived_name}`")
                except Exception as e:
                    st.warning(f"⚠️ Could not move file to archive: {e}")
        else:
            st.error("❌ Failed to save new transactions. See logs for details.")

    # Data summary & small viewer below (same as before)
    st.header("📊 Data Summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Transactions", len(df))

    if "amount_kes" in df.columns:
        total_amount = df["amount_kes"].sum()
        col2.metric("Total Amount (KES)", f"{total_amount:,.2f}")
    else:
        col2.metric("Total Amount", "N/A")

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        valid_dates = df["date"].dropna()
        if not valid_dates.empty:
            date_range = f"{valid_dates.min().date()} → {valid_dates.max().date()}"
        else:
            date_range = "No valid dates"
        col3.metric("Date Range", date_range)
    else:
        col3.metric("Date Range", "N/A")

    # Category breakdown
    if "category" in df.columns:
        st.subheader("🧾 Transactions by Category")
        df["category"] = df["category"].fillna("Uncategorized")
        category_summary = df["category"].value_counts()
        fig = px.bar(df, x="payment_method",
        y="amount_kes",
        color="transaction_type",
        color_discrete_sequence= dark_colors,
        labels={"x": "Category", "y": "Count"},
        title="Category Breakdown",
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    # Viewer filters
    st.subheader("🔍 Transaction Viewer")
    viewer_df = df.copy()
    c1, c2 = st.columns(2)
    if "category" in viewer_df.columns:
        categories = ["All"] + sorted(viewer_df["category"].unique().tolist())
        sel_cat = c1.selectbox("Filter by Category", categories)
        if sel_cat != "All":
            viewer_df = viewer_df[viewer_df["category"] == sel_cat]

    if "date" in viewer_df.columns:
        min_date, max_date = viewer_df["date"].min(), viewer_df["date"].max()
        if pd.notna(min_date) and pd.notna(max_date):
            dr = c2.date_input("Filter by Date Range", (min_date, max_date), min_value=min_date, max_value=max_date)
            if len(dr) == 2:
                s, e = dr
                viewer_df = viewer_df[(viewer_df["date"] >= pd.Timestamp(s)) & (viewer_df["date"] <= pd.Timestamp(e))]

    st.dataframe(viewer_df, use_container_width=True)

    # Quick cleanup tools
    st.subheader("🧹 Data Cleanup Tools")
    d1, d2 = st.columns(2)
    with d1:
        if st.button("Remove Duplicates (preview)"):
            df_clean = df.drop_duplicates()
            st.dataframe(df_clean.head())
    with d2:
        if st.button("Remove Invalid Dates (preview)"):
            tmp = df.copy()
            tmp["date"] = pd.to_datetime(tmp["date"], errors="coerce")
            tmp = tmp[tmp["date"].notna()]
            st.dataframe(tmp.head())

    # Export
    st.subheader("⬇️ Export")
    if st.button("Export All Transactions to CSV"):
        export_transactions_to_csv()
        st.success("✅ Exported all transactions successfully!")

if __name__ == "__main__":
    main()
