"""Tiny in-session activity log so the Overview can show what the user ran recently."""
from __future__ import annotations

from datetime import datetime

import streamlit as st

_KEY, _MAX = "activity_log", 8


def log(kind: str, detail: str, page_key: str) -> None:
    entries = st.session_state.setdefault(_KEY, [])
    if entries and entries[0]["kind"] == kind and entries[0]["detail"] == detail:
        return
    entries.insert(0, {"kind": kind, "detail": detail, "page": page_key, "at": datetime.now()})
    del entries[_MAX:]


def recent(n: int = 5) -> list[dict]:
    return list(st.session_state.get(_KEY, []))[:n]
