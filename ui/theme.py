"""Design tokens and the single global stylesheet (dark-first, matching .streamlit/config.toml)."""
from __future__ import annotations

import streamlit as st

TOKENS = {
    "bg": "#0b1220", "bg_a": "rgba(34,211,238,.10)", "bg_b": "rgba(167,139,250,.10)",
    "sidebar": "linear-gradient(180deg,#121f34,#111827)", "header": "rgba(11,18,32,.82)",
    "text": "#e5eef9", "muted": "#b3c0d6", "link": "#67e8f9", "link_hover": "#c4b5fd",
    "surface": "rgba(17,24,39,.88)", "field": "#172238", "field_text": "#f1f5f9", "border": "#34435e", "line": "#293750",
    "metric_value": "#67e8f9", "table": "#111a2d",
    "btn": "linear-gradient(135deg,#0891b2,#6366f1)", "btn_border": "rgba(103,232,249,.45)",
    "card": "linear-gradient(135deg,rgba(56,189,248,.13),rgba(167,139,250,.13))", "card_border": "rgba(148,163,184,.26)",
    "hero": "linear-gradient(120deg,rgba(34,211,238,.18),rgba(99,102,241,.22) 55%,rgba(167,139,250,.16))",
    "hero_border": "rgba(103,232,249,.30)", "shadow": "rgba(0,0,0,.28)", "tab_on": "#67e8f9", "focus": "#93c5fd",
    "good": "#6ee7b7", "bad": "#fca5a5",
}
SCALE = "--af-r-sm:10px;--af-r-md:16px;--af-r-lg:22px;--af-s2:.8rem;--af-s3:1.35rem;--af-s4:2rem;"

CSS = """
:root{__VARS__}
.stApp{background:radial-gradient(ellipse at 8% 0%,var(--af-bg_a),transparent 36%),
  radial-gradient(ellipse at 95% 8%,var(--af-bg_b),transparent 32%),var(--af-bg);color:var(--af-text)}
[data-testid="stHeader"]{background:var(--af-header);backdrop-filter:blur(12px)}
[data-testid="stSidebar"]{background:var(--af-sidebar);border-right:1px solid var(--af-line)}
.block-container{padding-top:4.2rem;padding-bottom:3rem;max-width:1240px}
.stApp :is(h1,h2,h3,h4,h5,h6,p,li,label,small,[data-testid="stMarkdownContainer"]){color:var(--af-text)}
.stApp h1{font-size:clamp(1.7rem,3vw,2.25rem);letter-spacing:-.03em;margin-bottom:.2rem}
.stApp h2{font-size:1.45rem}.stApp h3{font-size:1.2rem}
.stApp [data-testid="stCaptionContainer"],.stApp .stCaption{color:var(--af-muted)}
.stApp a{color:var(--af-link)}.stApp a:hover{color:var(--af-link_hover)}
.stApp input,.stApp textarea,[data-baseweb="select"]>div,[data-baseweb="input"]>div{
  background:var(--af-field)!important;color:var(--af-field_text)!important;border-color:var(--af-border)!important;border-radius:var(--af-r-sm)!important}
.stApp [role="listbox"],.stApp [role="option"]{background:var(--af-field);color:var(--af-field_text)}
.stApp [data-testid="stExpander"],.stApp [data-testid="stAlert"],.stApp [data-testid="stVerticalBlockBorderWrapper"]{
  background:var(--af-surface);border-color:var(--af-line);border-radius:var(--af-r-md)}
.stApp [data-testid="stAlert"] :is(p,span){color:inherit}
[data-testid="stMetric"]{padding:.8rem 1rem;border-radius:var(--af-r-md);border:1px solid var(--af-card_border);background:var(--af-card)}
[data-testid="stMetricValue"]{font-size:1.5rem;font-weight:700;color:var(--af-metric_value)}
[data-testid="stMetricLabel"]{font-weight:600;color:var(--af-muted)}
[data-testid="stDataFrame"],[data-testid="stTable"]{border-radius:12px;overflow:hidden;background:var(--af-table)}
.stApp hr{border-color:var(--af-line)}
.stButton button,.stDownloadButton button,.stLinkButton a,.stFormSubmitButton button,[data-testid="stPageLink"] a{
  border-radius:11px!important;font-weight:650!important;transition:transform .18s ease,box-shadow .18s ease!important;
  background:var(--af-btn)!important;color:#fff!important;border:1px solid var(--af-btn_border)!important}
.stButton button *,.stDownloadButton button *,.stLinkButton a *,.stFormSubmitButton button *,[data-testid="stPageLink"] a *{color:#fff!important}
[data-testid="stPageLink"] a{display:inline-flex}[data-testid="stPageLink"]{margin-top:.55rem}
.stButton button:hover,.stDownloadButton button:hover,.stLinkButton a:hover,[data-testid="stPageLink"] a:hover{
  transform:translateY(-1px);box-shadow:0 5px 16px rgba(34,211,238,.22)!important}
.stApp [data-testid="stTabs"] button{font-weight:600;color:var(--af-muted)}
.stApp [data-testid="stTabs"] button[aria-selected="true"]{color:var(--af-tab_on)}
:is(a,button,input,textarea,select,[role="tab"],[role="option"]):focus-visible{outline:3px solid var(--af-focus)!important;outline-offset:2px}
.af-skip{position:absolute;left:-999px;top:0;background:var(--af-focus);color:#0b1220!important;padding:.5rem .9rem;border-radius:0 0 8px 0;z-index:99999}
.af-skip:focus{left:0}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
.af-brand{display:flex;align-items:center;gap:.6rem;font-weight:800;font-size:1.2rem;letter-spacing:-.02em}
.af-brand small{font-weight:600;font-size:.72rem;color:var(--af-muted);border:1px solid var(--af-line);border-radius:999px;padding:.05rem .5rem}
.af-crumbs{font-size:.85rem;color:var(--af-muted);margin:0 0 .3rem}.af-crumbs b{color:var(--af-text);font-weight:600}
.af-hero{position:relative;overflow:hidden;padding:1.8rem 1.9rem;border-radius:var(--af-r-lg);background:var(--af-hero);
  border:1px solid var(--af-hero_border);margin:0 0 var(--af-s3);box-shadow:0 14px 40px var(--af-shadow)}
.af-hero:after{content:"";position:absolute;width:220px;height:220px;right:-70px;top:-110px;border-radius:50%;
  background:radial-gradient(circle,rgba(34,211,238,.26),transparent 70%);pointer-events:none}
.af-hero h2{margin:0 0 .45rem;font-size:clamp(1.6rem,3.4vw,2.4rem);letter-spacing:-.03em}
.af-hero p{margin:0;font-size:1.05rem;max-width:64ch}
.af-card{padding:1.05rem 1.15rem;border-radius:var(--af-r-md);border:1px solid var(--af-card_border);background:var(--af-card);
  height:100%;line-height:1.5;box-shadow:0 8px 24px var(--af-shadow)}
.af-card b{font-size:1.02rem}.af-card span{font-size:.9rem;color:var(--af-muted)}
.af-pill{display:inline-block;padding:.15rem .65rem;border-radius:999px;font-size:.8rem;border:1px solid var(--af-card_border);margin:.5rem .3rem 0 0}
.af-empty{text-align:center;padding:2rem 1rem;border:1px dashed var(--af-border);border-radius:var(--af-r-md);color:var(--af-muted)}
.af-avatar{width:140px;height:140px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:2.6rem;font-weight:800;
  background:var(--af-btn);color:#fff;margin:0 auto}
@media (max-width:700px){.af-hero{padding:1.2rem}.block-container{padding-left:1rem;padding-right:1rem}}
"""


def apply_theme() -> None:
    variables = SCALE + "".join(f"--af-{k}:{v};" for k, v in TOKENS.items())
    st.markdown("<style>" + CSS.replace("__VARS__", variables) + "</style>", unsafe_allow_html=True)
