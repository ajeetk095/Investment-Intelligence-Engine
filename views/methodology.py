import base64
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from config.settings import SIMULATION_END, SIMULATION_START, TICKERS
from ui import components as C
from ui import layout as L

L.page_header("methodology", "How the original MScFE 652 GWP2 study was conducted, and what this app adds.")
DOCS_DIR = Path(__file__).resolve().parents[1] / "assets" / "docs"
SOURCES = {
    "GWP2_SetE_assignment.pdf": ("📋 Project instructions", "Official assignment, constraints and grading rubric."),
    "Project_Report_2.pdf": ("📄 Project Report 2", "The group's full report, tables and references."),
    "GWP2_notebook.ipynb": ("📓 Original notebook", "Original MVO, MVO vs 1/N, Black-Litterman and Kelly implementation."),
}

st.header("Original study")
st.markdown(f"""
**Scenario:** Smart Money Inc. allocates among seven assets ({', '.join(TICKERS)}), estimated on Jan 2023–Jun 2025 data.

| Part | Task | Method |
|---|---|---|
| 1 (Steps 0–4) | Descriptive stats and optimal weights | SLSQP Sharpe optimisation |
| 2 (Step 5) | MVO vs 1/N | {SIMULATION_START[:4]}–{SIMULATION_END[:4]}, up to 5,000 random draws and paired tests (Simulation Lab) |
| 3 (Steps 6–7) | Black-Litterman | Seven views and market-cap prior |
| 4 (Step 8) | Kelly criterion | Full, half and double Kelly (Simulation Lab) |
""")
st.header("What this app adds")
st.markdown("- Adjusted close prices and live FRED risk-free rates when available.\n- VaR/CVaR with bootstrap intervals, block-bootstrap forecasts and a walk-forward validated regime model.\n"
            "- A transparent scoring rule for BUY/HOLD/SELL signals and clear data-source disclaimers.")

st.header("Source documents")
for fname, (label, blurb) in SOURCES.items():
    fpath = DOCS_DIR / fname
    if not fpath.exists():
        st.warning(f"{fname} not found.")
        continue
    with st.expander(f"{label} · {fname}"):
        st.markdown(blurb)
        st.download_button(f"Download {fname}", fpath.read_bytes(), fname, key=f"dl_{fname}")
        if st.toggle("Preview here", key=f"prev_{fname}", help="Loads the file into the page only when you ask, which keeps the page fast."):
            if fname.endswith(".pdf"):
                b64 = base64.b64encode(fpath.read_bytes()).decode()
                components.html(f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="600" title="{label}"></iframe>', height=620)
            else:
                for cell in json.loads(fpath.read_text())["cells"][:60]:
                    src = "".join(cell["source"])
                    (st.markdown if cell["cell_type"] == "markdown" else lambda t: st.code(t, language="python"))(src)
C.notice("Original study figures are reproduced for transparency; this app's numbers use fresh data and will differ.")
