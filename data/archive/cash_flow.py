import streamlit as st
import pandas as pd
import plotly.express as px

import config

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
    color_discrete_sequence =config.dark_colors,
    title='Total Spending by Category and Payment Method',
    labels={'amount(kes)': 'Amount (KES)'},
    height=600
)

# Show in Streamlit
st.plotly_chart(fig, use_container_width=True)