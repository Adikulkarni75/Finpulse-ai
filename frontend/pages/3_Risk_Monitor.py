import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Risk Monitor", page_icon="🚨", layout="wide")
st.title("Risk Monitor")
st.caption("Demo data only. An alert means an unusual complaint PATTERN. "
           "It does not prove a system outage or failure.")

try:
    alerts = requests.get(f"{API}/risks", timeout=10).json()
except requests.RequestException:
    st.error("Backend is not reachable. Is the FastAPI server running?")
    st.stop()

if st.button("Run detection now"):
    r = requests.post(f"{API}/risks/detect", timeout=60)
    st.success(f"Detection finished: {r.json()['new_alerts']} new alert(s).")
    st.rerun()

status_filter = st.selectbox("Status", ["", "new", "acknowledged", "reviewed"])
if status_filter:
    alerts = [a for a in alerts if a["status"] == status_filter]

st.write(f"**{len(alerts)}** alert(s)")
if not alerts:
    st.info("No alerts for this filter.")
    st.stop()

for a in alerts:
    icon = "🔴" if a["severity"] == "high" else "🟠"
    title = f"{icon} {a['product']} / {a['category']} on {a['alert_day'][:10]} ({a['status']})"
    with st.expander(title, expanded=a["status"] == "new"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Observed", int(a["observed"]))
        c2.metric("Expected", a["expected"])
        c3.metric("Change vs baseline", f"{a['pct_change']}%")
        c4.metric("Z-score", a["z_score"])
        st.write(f"**Method:** {a['method']}  |  **Comparison:** previous "
                 f"{a['baseline_days']} days  |  **Severity:** {a['severity']}")
        st.write("**Why it triggered:** observed volume is far above the rolling "
                 "average, and above the minimum-volume rule.")
        st.write("**Suggested action:** review the sample complaints below and check "
                 "whether other operational evidence supports the pattern.")
        sample = a["evidence"]["sample_records"] if a.get("evidence") else []
        if sample:
            st.write("**Sample complaints:**")
            st.dataframe(pd.DataFrame(sample), hide_index=True, use_container_width=True)
        b1, b2, _ = st.columns([1, 1, 4])
        if b1.button("Acknowledge", key=f"ack-{a['id']}"):
            requests.patch(f"{API}/risks/{a['id']}", json={"status": "acknowledged"}, timeout=10)
            st.rerun()
        if b2.button("Mark reviewed", key=f"rev-{a['id']}"):
            requests.patch(f"{API}/risks/{a['id']}", json={"status": "reviewed"}, timeout=10)
            st.rerun()