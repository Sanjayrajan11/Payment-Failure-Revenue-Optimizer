"""PayGuard Streamlit application entrypoint."""

import subprocess
import sys
import logging
import os
import streamlit as st
from dotenv import load_dotenv
from src.utils.common import ROOT, DISCLAIMER, setup_logging
from src.dashboard.views import PAGES, load_data, render


@st.cache_resource(show_spinner=False)
def ensure_dataset(path):
    """Complete one cold start before any session reads its outputs."""
    pending = path.with_name(path.name + ".building")
    if path.exists() and not pending.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pending.touch()
    env = os.environ.copy()
    env.setdefault("DATASET_SIZE", env.get("DEMO_DATASET_SIZE", "60000"))
    with st.spinner("First launch: generating the demo dataset (about a minute)..."):
        result = subprocess.run(
            [sys.executable, "run_pipeline.py"], cwd=ROOT, env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    if result.returncode or not path.exists():
        st.error("Dataset generation failed.")
        st.code((result.stderr or result.stdout or "Missing pipeline output.")[-2000:])
        st.stop()
    pending.unlink()


load_dotenv(ROOT / ".env")

st.set_page_config(page_title="PayGuard Analytics", page_icon="🛡️", layout="wide")
setup_logging()
logging.info("Dashboard startup")
st.markdown(
    '<style>.stApp {background: #0b1220;} [data-testid="stMetric"] {background:#152238;padding:18px;border-radius:12px;border:1px solid #263a55;} h1 {letter-spacing:-1px;}</style>',
    unsafe_allow_html=True,
)
st.sidebar.title("PayGuard Analytics")
st.sidebar.caption("Payment intelligence & recovery")
st.sidebar.caption("Hosted demo runs a reduced dataset. The full pipeline generates the complete dataset — see the README.")
page = st.sidebar.radio(
    "Workspace", PAGES, format_func=lambda x: f"{PAGES.index(x) + 1:02d}  {x}"
)
path = ROOT / os.getenv("DATA_PATH", "data/processed/analytics.parquet")
ensure_dataset(path)
all_data = load_data(str(path), path.stat().st_mtime)
partition = st.sidebar.selectbox(
    "Evaluation period", ["All", "Test", "Validation", "Train"]
)
methods = st.sidebar.multiselect(
    "Payment methods", sorted(all_data.payment_method.unique())
)
gateways = st.sidebar.multiselect("Gateways", sorted(all_data.payment_gateway.unique()))
dates = st.sidebar.date_input(
    "Date range",
    value=(
        all_data.transaction_timestamp.min().date(),
        all_data.transaction_timestamp.max().date(),
    ),
)
d = all_data
if partition != "All":
    d = d[d.evaluation_partition == partition]
if methods:
    d = d[d.payment_method.isin(methods)]
if gateways:
    d = d[d.payment_gateway.isin(gateways)]
if isinstance(dates, (tuple, list)) and len(dates) == 2:
    d = d[(d.transaction_date >= str(dates[0])) & (d.transaction_date <= str(dates[1]))]
if d.empty:
    st.warning("No transactions match the filters.")
    st.stop()
render(page, d, all_data)
st.divider()
st.caption(DISCLAIMER)
