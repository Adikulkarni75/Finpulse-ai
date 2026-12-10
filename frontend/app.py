import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="FinPulse AI", page_icon="📊", layout="wide")
st.title("FinPulse AI")
st.caption("Fintech customer intelligence platform. Demo project using fictional data.")

try:
    response = requests.get(f"{API_URL}/health/db", timeout=3)
    response.raise_for_status()
    st.success(f"Backend and database connected: {response.json()}")
except requests.RequestException:
    st.error("Backend is not reachable. Is the FastAPI server running?")