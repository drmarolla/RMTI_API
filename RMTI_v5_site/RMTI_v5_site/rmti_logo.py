# Copyright 2026 Cesar Marolla. Apache-2.0.
"""Animated, clickable RMTI logo for the sidebar.

The mark IS the equation: three bars rise one after another (L blue, E red, V amber), then the green resilience ring
closes around them and absorbs part of the risk, then the cycle repeats. Hover glows and enlarges it; a click opens the
home page. Same 260 x 64 box as the old logo, so it drops in without touching the layout.

In app.py replace the old logo block (the _NS and _SVG lines, st.logo(...) and the style markdown right after it) with:

    import rmti_logo
    rmti_logo.install()

Colours match the site's equation bar (L #38BDF8, E #F87171, V #FBBF24, rho #34D399).
"""
from __future__ import annotations

import base64

HOME_URL = "https://risk-mechanism-theory-index.streamlit.app/"
_NS = "".join(["http://", "www.w3.", "org/2000/svg"])
_CIRC = 175.9          # circumference of the r = 28 resilience ring


def _bar(x, h, color, begin):
    """A bar that grows from the baseline (y = 44) to height h, holds, then drops, once per 7 s cycle."""
    y = 44 - h
    return (f'<rect x="{x}" y="{y}" width="5.5" height="{h}" rx="2.5" fill="{color}">'
            f'<animate attributeName="height" values="3;3;{h};{h};3" keyTimes="0;{begin};{begin + 0.14:.2f};0.90;1" dur="7s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="41;41;{y};{y};41" keyTimes="0;{begin};{begin + 0.14:.2f};0.90;1" dur="7s" repeatCount="indefinite"/>'
            f'</rect>')


def svg() -> str:
    return (
        f'<svg xmlns="{_NS}" viewBox="0 0 260 64" width="260" height="64">'
        '<circle cx="32" cy="32" r="25" fill="rgba(56,189,248,0.12)" stroke="#38BDF8" stroke-width="2.2"/>'
        '<circle cx="32" cy="32" r="20" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="1" stroke-dasharray="4 3">'
        '<animateTransform attributeName="transform" type="rotate" from="0 32 32" to="360 32 32" dur="30s" repeatCount="indefinite"/></circle>'
        + _bar(20, 16, "#38BDF8", 0.04) + _bar(29.25, 25, "#F87171", 0.14) + _bar(38.5, 21, "#FBBF24", 0.24) +
        f'<circle cx="32" cy="32" r="28" fill="none" stroke="#34D399" stroke-width="2.6" stroke-linecap="round" '
        f'stroke-dasharray="{_CIRC}" stroke-dashoffset="{_CIRC}" transform="rotate(-90 32 32)">'
        f'<animate attributeName="stroke-dashoffset" values="{_CIRC};{_CIRC};{_CIRC * 0.34:.1f};{_CIRC * 0.34:.1f};{_CIRC}" '
        'keyTimes="0;0.40;0.62;0.90;1" dur="7s" repeatCount="indefinite"/></circle>'
        '<text x="68" y="31" font-family="Arial, sans-serif" font-weight="900" font-size="25" letter-spacing="1.4" fill="#FFFFFF">RMTI</text>'
        '<text x="69" y="45" font-family="Arial, sans-serif" font-weight="700" font-size="9.5" letter-spacing="0.6" fill="#E2E8F0">RISK MECHANISM</text>'
        '<text x="69" y="56" font-family="Arial, sans-serif" font-weight="700" font-size="9.5" letter-spacing="0.6" fill="#93C5FD">THEORY INDEX</text>'
        '</svg>')


def data_uri() -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg().encode()).decode()


CSS = """
<style>
@keyframes rmtiGlow { 0%,100% { filter: drop-shadow(0 0 3px rgba(56,189,248,.30)); } 50% { filter: drop-shadow(0 0 8px rgba(56,189,248,.70)); } }
[data-testid="stSidebarHeader"] { padding-top: 10px !important; padding-bottom: 10px !important; }
[data-testid="stSidebarHeader"] img, [data-testid="stLogo"] {
  height: 54px !important; width: auto !important; max-width: 245px !important; cursor: pointer !important;
  transition: transform .25s ease, filter .25s ease !important; animation: rmtiGlow 5s ease-in-out infinite; }
[data-testid="stSidebarHeader"] img:hover, [data-testid="stLogo"]:hover {
  transform: scale(1.07) !important;
  filter: drop-shadow(0 0 14px rgba(56,189,248,1)) drop-shadow(0 0 4px rgba(255,255,255,.8)) !important; }
@media (prefers-reduced-motion: reduce) { [data-testid="stSidebarHeader"] img, [data-testid="stLogo"] { animation: none !important; } }
</style>
"""


def install(link: str = HOME_URL) -> None:
    import streamlit as st
    st.logo(data_uri(), size="large", link=link)
    st.markdown(CSS, unsafe_allow_html=True)


def preview_html() -> str:
    """A page to open in any browser to see the animation on the dark sidebar colour."""
    return ('<!doctype html><meta charset="utf-8"><title>RMTI logo preview</title>'
            '<body style="margin:0;background:#0B1120;display:grid;place-items:center;height:100vh">'
            f'<div style="padding:40px;transform:scale(2.2)"><img src="{data_uri()}" alt="RMTI"></div></body>')


if __name__ == "__main__":
    import sys
    open("rmti_logo_preview.html", "w", encoding="utf-8").write(preview_html())
    open("rmti_logo.svg", "w", encoding="utf-8").write(svg())
    print("wrote rmti_logo_preview.html and rmti_logo.svg", file=sys.stderr)
