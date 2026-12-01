"""RMTI visual components, modelled on a medical-animation studio layout.

Everything is scoped to classes that start with rv- so importing this file never changes the rest of the site.

    from rmti_visual import inject_visual_css, hero, step_cards, fact_cards
"""
from __future__ import annotations

import html
from typing import Iterable, Sequence

import streamlit as st

INK = "#0B1220"
RED = "#D62839"
BLUE = "#3AA0E8"
MUTED = "#5B6575"

_CSS = """
.rv-hero{position:relative;overflow:hidden;border-radius:8px;color:#fff;background:radial-gradient(1200px 400px at 85% -20%,#16365f 0%,#0B1220 60%);
  padding:44px 48px 36px;margin:4px 0 22px;font-family:'Segoe UI',system-ui,sans-serif}
.rv-hero h1{color:#fff!important;font-size:clamp(2rem,3.6vw,3.1rem)!important;line-height:1.08!important;font-weight:800!important;
  letter-spacing:-.02em!important;margin:14px 0 14px!important;padding:0!important;max-width:820px}
.rv-lede{max-width:760px;font-size:1.08rem;line-height:1.55;color:rgba(255,255,255,.88);margin:0}
.rv-chips{display:flex;flex-wrap:wrap;gap:6px}
.rv-chip{background:#fff;color:#0B1220;font-size:12px;font-weight:700;padding:3px 9px;border-radius:2px}
.rv-chip.rv-red{background:#D62839;color:#fff}.rv-chip.rv-blue{background:#3AA0E8;color:#0B1220}
.rv-steps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin:14px 0 26px}
@media(max-width:900px){.rv-steps{grid-template-columns:1fr 1fr}}
.rv-step{background:#0B1220;color:#fff;border-radius:6px;padding:16px 16px 18px;border-top:4px solid #3AA0E8;font-family:'Segoe UI',system-ui,sans-serif}
.rv-step.rv-r{border-top-color:#D62839}
.rv-step .rv-k{font-size:12px;font-weight:800;letter-spacing:.08em;color:#8FC6F2;text-transform:uppercase}
.rv-step h4{margin:6px 0 6px;font-size:1.05rem;color:#fff!important}
.rv-step p{margin:0;font-size:.9rem;line-height:1.45;color:rgba(255,255,255,.82)}
.rv-step .rv-ev{margin-top:10px;font-size:.8rem;color:#8FC6F2}
.rv-facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:6px 0 14px}
@media(max-width:900px){.rv-facts{grid-template-columns:1fr}}
.rv-fact{background:#fff;border:1px solid #E2E8F0;border-radius:6px;padding:16px 18px;font-family:'Segoe UI',system-ui,sans-serif}
.rv-fact h4{margin:0 0 8px;font-size:1rem;color:#0B1220!important}
.rv-fact p{margin:0;font-size:.92rem;line-height:1.5;color:#334155}
.rv-fact i{display:block;margin-top:8px;font-size:.8rem;color:#5B6575}
.rv-note{font-size:.85rem;color:#5B6575;margin:2px 0 14px}
"""


def _e(x: object) -> str:
    return html.escape(str(x), quote=True)


def _html(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def inject_visual_css() -> None:
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)


def hero(title: str, lede: str = "", chips: Sequence[tuple] = ()) -> None:
    """chips = [("Oncology case study", "red"), ("3D + 2D", "")]"""
    chip_html = "".join(f'<span class="rv-chip {("rv-" + c) if c else ""}">{_e(t)}</span>' for t, c in chips)
    lede_html = f'<p class="rv-lede">{_e(lede)}</p>' if lede else ""
    _html(f'<div class="rv-hero"><div class="rv-chips">{chip_html}</div><h1>{_e(title)}</h1>{lede_html}</div>')


def step_cards(steps: Iterable[dict]) -> None:
    """Five chapter cards. Each: key, title, line, evidence (optional), red (optional bool)."""
    out = []
    for s in steps:
        cls = "rv-step rv-r" if s.get("red") else "rv-step"
        ev = f'<div class="rv-ev">{_e(s["evidence"])}</div>' if s.get("evidence") else ""
        out.append(f'<div class="{cls}"><div class="rv-k">{_e(s["key"])}</div><h4>{_e(s["title"])}</h4><p>{_e(s["line"])}</p>{ev}</div>')
    _html(f'<div class="rv-steps">{"".join(out)}</div>')


def fact_cards(facts: Iterable[Sequence[str]]) -> None:
    """facts = [(title, body, citation), ...]"""
    out = "".join(f'<div class="rv-fact"><h4>{_e(t)}</h4><p>{_e(b)}</p><i>{_e(c)}</i></div>' for t, b, c in facts)
    _html(f'<div class="rv-facts">{out}</div>')


def note(text: str) -> None:
    _html(f'<div class="rv-note">{_e(text)}</div>')
