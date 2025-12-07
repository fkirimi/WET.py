import streamlit as st
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Weekly Expense Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("<h1 style='text-align:center; color:#F27F1B;'>Weekly Expense Tracker (WET)</h1>", unsafe_allow_html=True)

now = datetime.now()
st.markdown(
        f"""
        <div style='text-align: center;'>
            <h3>{now.strftime('%A, %d %B %Y')}</h3>
            <h5 style='color:#2E86C1;'>{now.strftime('%H:%M')}</h5>
            <h5>Week {now.isocalendar().week}</h5>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("---")

# Define custom CSS for both modes
dark_mode = st.checkbox("🌙 Dark Mode", value=False)
if not dark_mode:
    st.markdown("""
        <style>
        .stApp {
            filter: invert(90%) hue-rotate(180deg);
        }
        img {
            filter: invert(1) hue-rotate(180deg);
        }
        </style>
    """, unsafe_allow_html=True)

# Main content
#st.title("Karibu WET")


st.markdown(
    "<h1>Karibu <span style='color:#F27F1B;'>WET</span></h1>",
    unsafe_allow_html=True
)
st.markdown("""
This is your personal finance dashboard.  
Use the sidebar to navigate to **Activity Log**, **Budget**, **Honey Pot**, or **Archive**.
""")
