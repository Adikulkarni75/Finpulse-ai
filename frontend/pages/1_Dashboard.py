import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
st.title("Executive Dashboard")
st.caption("Demo data only. All records are fictional. Figures come from the database.")

try:
    options = requests.get(f"{API}/feedback/filters", timeout=5).json()
except requests.RequestException:
    st.error("Backend is not reachable. Is the FastAPI server running?")
    st.stop()

SENTIMENTS = ["Positive", "Neutral", "Negative", "Mixed"]
PRIORITIES = ["High", "Medium", "Normal", "Low"]

with st.sidebar:
    st.header("Filters")
    product = st.selectbox("Product", [""] + options["products"])
    channel = st.selectbox("Channel", [""] + options["channels"])
    status = st.selectbox("Status", [""] + options["statuses"])
    sentiment = st.selectbox("Sentiment", [""] + SENTIMENTS)
    priority = st.selectbox("Priority", [""] + PRIORITIES)
    date_from = st.date_input("From", value=None)
    date_to = st.date_input("To", value=None)

params = {k: v for k, v in {
    "product": product, "channel": channel, "status": status,
    "sentiment": sentiment, "priority": priority,
    "date_from": date_from.isoformat() if date_from else None,
    "date_to": date_to.isoformat() if date_to else None,
}.items() if v}

resp = requests.get(f"{API}/analytics/overview", params=params, timeout=15)
if resp.status_code != 200:
    st.error(f"Request failed: {resp.status_code}")
    st.stop()
d = resp.json()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total feedback", d["total"])
c2.metric("Negative %", f"{d['negative_pct']}%")
c3.metric("High priority", d["high_priority"])
c4.metric("Unresolved", d["unresolved"])
c5.metric("Needs review", d["needs_review"])

if d["total"] == 0:
    st.info("No records match these filters.")
    st.stop()

trend = pd.DataFrame(d["trend"])
trend["day"] = pd.to_datetime(trend["day"])
trend["negative_pct"] = (100 * trend["negative"] / trend["total"]).round(1)

left, right = st.columns(2)
left.plotly_chart(px.line(trend, x="day", y="total", title="Complaint volume per day"),
                  use_container_width=True)
right.plotly_chart(px.line(trend, x="day", y="negative_pct",
                           title="Negative sentiment % per day"),
                   use_container_width=True)

a, b = st.columns(2)
a.plotly_chart(px.bar(pd.DataFrame(d["by_product"]), x="label", y="count",
                      title="Feedback by product"), use_container_width=True)
b.plotly_chart(px.pie(pd.DataFrame(d["by_sentiment"]), names="label", values="count",
                      title="Sentiment distribution"), use_container_width=True)

cat = pd.DataFrame(d["by_category"]).sort_values("count")
st.plotly_chart(px.bar(cat, x="count", y="label", orientation="h",
                       title="Top complaint categories"), use_container_width=True)
st.plotly_chart(px.bar(pd.DataFrame(d["by_channel"]), x="label", y="count",
                       title="Feedback by channel"), use_container_width=True)