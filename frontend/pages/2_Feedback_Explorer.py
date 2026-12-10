import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000/api/v1/feedback"

st.set_page_config(page_title="Feedback Explorer", page_icon="📋", layout="wide")
st.title("Feedback Explorer")
st.caption("Demo data only. All records are fictional.")

try:
    options = requests.get(f"{API}/filters", timeout=5).json()
except requests.RequestException:
    st.error("Backend is not reachable. Is the FastAPI server running?")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
product = c1.selectbox("Product", [""] + options["products"])
channel = c2.selectbox("Channel", [""] + options["channels"])
status = c3.selectbox("Status", [""] + options["statuses"])
search = c4.text_input("Search message or ID")

page = st.number_input("Page", min_value=1, value=1, step=1)

params = {"page": page, "page_size": 25}
for key, value in {"product": product, "channel": channel, "status": status, "search": search}.items():
    if value:
        params[key] = value

resp = requests.get(API, params=params, timeout=10)
if resp.status_code != 200:
    st.error(f"Request failed: {resp.status_code}")
    st.stop()

data = resp.json()
st.write(f"**{data['total']}** matching records. Showing page {data['page']}.")

if data["items"]:
    df = pd.DataFrame(data["items"])[
        ["external_id", "created_at", "product", "channel", "status", "message"]
    ]
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("No records match these filters.")