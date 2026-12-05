"""Global application shell: header, page header (breadcrumb + title), footer."""
from __future__ import annotations

import streamlit as st

from config.settings import DATA_NOTICE
from services import market
from ui import nav
from ui.theme import apply_theme

_PAGE_OBJECTS: dict[str, st.Page] = {}


def register_pages(pages: dict[str, st.Page]) -> None:
    _PAGE_OBJECTS.update(pages)


def nav_page(key: str):
    """The st.Page for a registry key (falls back to its script path outside the router, e.g. in tests)."""
    return _PAGE_OBJECTS.get(key) or nav.BY_KEY[key].path


def app_header() -> None:
    """Lightweight global header: brand + menu. No page-specific controls."""
    apply_theme()
    c_brand, _, c_menu = st.columns([6, 3, 2], vertical_alignment="center")
    c_brand.markdown(f'<div class="af-brand" role="banner">{nav.APP_ICON} {nav.APP_NAME} <small>v{nav.APP_VERSION}</small></div>',
                     unsafe_allow_html=True)
    with c_menu.popover("☰ Menu", use_container_width=True):
        if st.button("↻ Refresh data", key="hdr_refresh", help="Clear cached prices and reload from the providers."):
            market.refresh()
            st.rerun()
        st.page_link(nav_page("methodology"), label="Research methodology", icon="📚")
        st.page_link(nav_page("about"), label="About & contact", icon="👤")
        st.link_button("Source on GitHub", nav.REPO_URL, use_container_width=True)
    st.markdown('<a class="af-skip" href="#af-main">Skip to content</a><span id="af-main"></span>', unsafe_allow_html=True)


def page_header(key: str, description: str = "", *, title: str | None = None) -> None:
    p = nav.BY_KEY[key]
    crumbs = f"{nav.APP_NAME} › {p.group} › <b>{p.title}</b>" if key != "home" else f"{nav.APP_NAME} › <b>{p.title}</b>"
    st.markdown(f'<nav class="af-crumbs" aria-label="Breadcrumb">{crumbs}</nav>', unsafe_allow_html=True)
    st.title(f"{p.icon} {title or p.title}")
    if description:
        st.write(description)


def footer() -> None:
    st.divider()
    c1, c2, c3 = st.columns([3, 2, 2])
    c1.caption(f"**{nav.APP_NAME}** v{nav.APP_VERSION} · © 2025–2026 Ajeet Kumar · MIT licence")
    with c2:
        st.caption("Help & support")
        st.page_link(nav_page("methodology"), label="Methodology", icon="📚")
        st.page_link(nav_page("about"), label="Contact", icon="✉️")
    with c3:
        st.caption("Project")
        st.link_button("GitHub", nav.REPO_URL)
    st.caption("This application is for educational and research purposes only. It is not investment advice; model estimates are "
               "uncertain and are not guarantees.")
    st.caption(DATA_NOTICE + " Attribution: Yahoo Finance (market data), FRED / Federal Reserve Bank of St. Louis (macro data).")
    st.caption("Terms: provided as-is under the MIT licence. Privacy: no accounts and no tracking; the contact form sends only what "
               "you type to the developer.")
