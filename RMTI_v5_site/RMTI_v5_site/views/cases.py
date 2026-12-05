"""Case studies: Dual-layer 3D + 2D RMTI split panels, mechanism flow, and outcomes."""
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import content
import media3d
from engine import TIER_BANDS, TIER_LABELS, core, short
from rmti_ui import add_tier_bands, badge, card, disclaimer, page_header, style_fig

RAW_VIDEOS = "".join(["https://raw.", "githubusercontent.", "com/drmarolla/RMTI_API/main/assets/videos"])

# ---- Outcome-validation series (preprint companion videos). Files live in RMTI_v5_site/media, e.g.
#      rmti_outcome_01_why_test_an_index.mp4 + rmti_outcome_01_why_test_an_index.vtt (same name, captions). -------------
OUTCOME_SERIES = [
    ("01", "Why test an index?", "Abstract, Sec. 1 Introduction, Sec. 2 Data sources",
     "An earlier case study scored four breast cancer subtypes from a review, which proves little. A fair test freezes those scores "
     "and compares them with outside outcomes: the SEER registry, Nelson 2022 and McCarthy 2020."),
    ("02", "The outcome test", "Sec. 3 Methods, Sec. 4.1 Rank test, Sec. 4.2 Magnitude test",
     "The scores were fixed first and mapped to registry groups. RMTI's order matches the five-year survival shortfall "
     "(rank correlation 0.949) and fits adjusted hazard ratios less well (0.632). Magnitudes still need work."),
    ("03", "What the test exposed", "Sec. 4.3-4.6 Results, Sec. 5 Gaps found",
     "The test exposed six gaps in RMTI and three in conventional risk models."),
    ("04", "Limits and what comes next", "Sec. 6 Limitations, Sec. 7 Conclusion",
     "What this first screen can and cannot show, and the next step."),
]

OUTCOME_REFS = [
    ("Nelson DR, Brown J, Morikawa A, Method M. Breast cancer-specific mortality in early breast cancer as defined by high-risk clinical and pathologic characteristics. PLoS ONE 2022;17(2):e0264637.",
     "https://doi.org/10.1371/journal.pone.0264637", "Peer-reviewed"),
    ("National Cancer Institute. SEER Cancer Stat Facts: Female Breast Cancer Subtypes.", "https://seer.cancer.gov/statfacts/html/breast-subtypes.html", "Registry data"),
    ("McCarthy AM, Guan Z, Welch M, et al. Performance of breast cancer risk-assessment models in a large mammography cohort. J Natl Cancer Inst 2020;112(5):489-497.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC7225681/", "Peer-reviewed"),
    ("Moura T et al. Breast cancer and tumor microenvironment: the crucial role of immune cells. Curr Oncol 2025;32(3):143.",
     "https://doi.org/10.3390/curroncol32030143", "Peer-reviewed review"),
]
OUTCOME_KEYS = ("nelson dr", "seer cancer stat", "mccarthy am", "moura t")   # used to skip a source that is already listed


def _outcome_file(num):
    """Path of the outcome video for a series number such as '01', or None when it has not been uploaded."""
    return content.find_media(f"rmti_outcome_{num}")


def _show_video(path, key):
    """st.video with closed captions when a .vtt with the same name sits next to the file."""
    cap = content.find_captions(path)
    try:
        if cap:
            st.video(path, subtitles=cap)
        else:
            st.video(path)
    except TypeError:                       # older Streamlit without the subtitles argument
        st.video(path)
        if cap:
            with open(cap, "rb") as fh:
                st.download_button("Download closed captions (.vtt)", fh.read(), os.path.basename(cap), "text/vtt", key=f"cc_{key}")
    if cap:
        st.caption("Closed captions: use the CC button in the video player.")


def _outcome_series(show_paper_note=True):
    """The ten-part series: videos that are uploaded play with captions, the rest are listed as coming soon."""
    for num, title, sections, blurb in OUTCOME_SERIES:
        f = _outcome_file(num)
        if f:
            with st.container(border=True):
                st.markdown(f"**Video {int(num)}: {title}**")
                st.caption(f"Paper sections: {sections}")
                _show_video(f, f"out{num}")
                st.write(blurb)
        else:
            st.caption(f"Video {int(num)}: coming soon")
    if show_paper_note:
        st.info("Companion to the preprint \"Testing RMTI Against Observed Breast Cancer Outcomes\" (in preparation, not peer reviewed). "
                "The paper will be linked here when it is posted.")


try:                                        # verified citations, narrated scenario values and chapter captions
    import content_oncology as CO
    CO.apply(content)
except ImportError:                         # pragma: no cover  (file not copied yet: the page keeps its old content)
    CO = None

STUDIO_CLIPS = {
    "liver": (
        "case_liver.mp4",
        "Clinical Oncology · Hepatocellular Carcinoma (HCC)",
        "Main 3D + 2D: BCLC & ALBI Trajectory",
        (
            ("L · Likelihood", "Cirrhosis & etiology incidence rate", "#0284C7"),
            ("E · Exposure", "At-risk cohort reach & staging", "#EF4444"),
            ("V · Vulnerability", "ALBI hepatic reserve & portal invasion", "#F59E0B"),
            ("1 − ρ · Resilience", "Second-line systemic & surveillance delivery", "#10B981"),
        ),
        "Upgrading surveillance and second-line systemic delivery (ρ) intercepts progression before hepatic reserve (V) collapses, cutting residual risk R from 0.258 (Tier 3 High) to 0.107 (Tier 2 Moderate).",
    ),
    "lung": (
        "case_lung.mp4",
        "Clinical Oncology · Non-Small Cell Lung Cancer",
        "Main 3D + 2D: LDCT Screening Interception",
        (
            ("L · Likelihood", "Smoking & occupational carcinogenesis", "#0284C7"),
            ("E · Exposure", "Target screening population coverage", "#EF4444"),
            ("V · Vulnerability", "Late-stage nodal/metastatic burden", "#F59E0B"),
            ("1 − ρ · Resilience", "Low-dose CT screening & rapid resection", "#10B981"),
        ),
        "Structured LDCT screening shifts Stage IV diagnosis from 35–44% down to 13% (Sabakhtarishvili et al., 2025), compressing residual risk R from 0.281 to 0.112.",
    ),
    "breast": (
        "case_breast.mp4",
        "Clinical Oncology · HR-Positive Breast Cancer",
        "Main 3D + 2D: Endocrine & Targeted Trajectory",
        (
            ("L · Likelihood", "HR+/HER2− metastatic progression hazard", "#0284C7"),
            ("E · Exposure", "Post-endocrine treatment cohort", "#EF4444"),
            ("V · Vulnerability", "Visceral crisis & genomic resistance", "#F59E0B"),
            ("1 − ρ · Resilience", "Timely second-line targeted therapy access", "#10B981"),
        ),
        "Closing the 30% pre-second-line attrition gap (O'Shaughnessy et al., 2026) raises system resilience ρ and lowers residual risk R from 0.234 to 0.098.",
    ),
    "urban": (
        "case_african_cities.mp4",
        "Disaster Science · Six Sub-Saharan African Cities",
        "Main 3D + 2D: Urban Flood & Heat Governance",
        (
            ("L · Likelihood", "Extreme rainfall, flood & heatwave frequency", "#0284C7"),
            ("E · Exposure", "Transit corridors, clinics & dense settlements", "#EF4444"),
            ("V · Vulnerability", "Drainage deficit & baseline health fragility", "#F59E0B"),
            ("1 − ρ · Resilience", "$50M green-grey infrastructure & health continuity", "#10B981"),
        ),
        "Allocating targeted resilience upgrades (ρ) across Bamako, Lagos, and Lilongwe cuts composite residual risk R by up to 48% and maximizes Expected Annual Loss (EAL) avoided per million residents.",
    ),
}


def _dual_layer_panel(key, r_before=None, r_after=None):
    if key not in STUDIO_CLIPS:
        return
    filename, domain_tag, subtitle, steps, outcome_text = STUDIO_CLIPS[key]
    video_url = f"{RAW_VIDEOS}/{filename}"
    accent = "#0284C7" if key == "urban" else "#DC2626"
    col_3d, col_2d = st.columns((1.55, 1.0), gap="medium")
    with col_3d:
        components.html(f"""
        <style>
          *{{box-sizing:border-box;margin:0;padding:0;font-family:sans-serif}}
          .card{{background:#FFF;border:1px solid #E2E8F0;border-radius:16px;overflow:hidden}}
          .bar{{display:flex;justify-content:space-between;padding:11px 18px;background:#F8FAFC;border-bottom:1px solid #E2E8F0}}
          .tag{{font-size:11px;font-weight:800;text-transform:uppercase;color:{accent}}}
          video{{width:100%;height:420px;object-fit:contain;background:#FFF;display:block}}
        </style>
        <div class="card">
          <div class="bar"><span class="tag">{domain_tag}</span><span style="font-size:12px;color:#475569;font-weight:600">Main 3D + 2D</span></div>
          <video autoplay loop muted playsinline controls><source src="{video_url}" type="video/mp4"></video>
        </div>
        """, height=470)
    with col_2d:
        with st.container(border=True):
            st.markdown(f"**{subtitle}**")
            st.caption("R = L · E · V · (1 − ρ)")
            for title, desc, clr in steps:
                st.markdown(f'<div style="border-left:4px solid {clr};padding:6px 10px;margin-bottom:8px;background:#F8FAFC;border-radius:0 8px 8px 0;"><div style="font-size:12.5px;font-weight:800;color:#0F172A;">{title}</div><div style="font-size:12px;color:#475569;">{desc}</div></div>', unsafe_allow_html=True)
            if r_before is not None and r_after is not None:
                fig = go.Figure(go.Bar(x=("Baseline R", "Post-Resilience R"), y=(r_before, r_after), marker_color=("#EF4444", "#10B981"), text=(f"{r_before:.3f}", f"{r_after:.3f}"), textposition="outside"))
                fig.update_layout(height=150, margin=dict(l=10, r=10, t=10, b=20), yaxis=dict(range=(0, max(r_before, r_after) * 1.35), visible=False), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, use_container_width=True)
    with st.container(border=True):
        st.markdown("**RMTI Process & Quantified Outcome**")
        st.write(outcome_text)


def _narrated_player(key, label):
    """The 3D clip, its narration and chapter buttons that jump both. False means 'not available, use the fallback'."""
    m = media3d.media(key)
    if not (m["ready"] and CO is not None and key in CO.CHAPTERS):
        return False
    try:
        from rmti_player import case_player
        sc = CO.scenario(key)
        ch = CO.CHAPTERS[key]
        case_player(
            title=f"{content.CASES[key]['title']}: from tumor events to trajectory",
            kicker="Oncology case study \u00b7 Main 3D + 2D",
            rho_now=sc["rho_now"], rho_after=sc["rho_after"], IR=sc["IR"],
            tier_bands=TIER_BANDS, tier_labels=TIER_LABELS,
            chapters=[(k, cap) for k, _t, cap, _ev in ch],
            factors=[(k, t, ev) for k, t, _cap, ev in ch if k in ("L", "E", "V", "rho")],
            video=m["urls"]["video"], audio=m["urls"]["audio"], cues_url=m["urls"]["cues"],
            note="Scenario values (tag S) back-solved from the narrated R values; the cited figures are published aggregates. "
                 "Research prototype, not a medical device.",
            height=720)
        return True
    except Exception as exc:                # noqa: BLE001  never take the whole page down for a player problem
        st.caption(f"Narrated player unavailable ({type(exc).__name__}); showing the standard panel.")
        return False


def _video(key, label):
    c = content.CASES.get(key, {})
    if not _narrated_player(key, label):
        _dual_layer_panel(key, c.get("r_before"), c.get("r_after"))
    f = content.find_media(key)
    if f and content.find_captions(f):
        cap = content.find_captions(f)
        with open(cap, "rb") as fh:
            st.download_button("Download closed captions (.vtt)", fh.read(), os.path.basename(cap), "text/vtt", key=f"vtt_{key}")


def _series_banner():
    """Slim pointer to the Video library, shown at the top of the liver and lung pages."""
    with st.container(border=True):
        a, b = st.columns((4, 1.2), vertical_alignment="center")
        a.markdown("**New: Outcome validation series.** Four short videos test RMTI against real breast cancer outcomes "
                   "(SEER, Nelson 2022, McCarthy 2020), ahead of the preprint.")
        try:
            from views import home
            b.page_link(home.PAGES["videos"], label="Watch Video 1", icon=":material/play_circle:")
        except Exception:                   # never take a case page down for a link
            b.caption("See Case studies > Video library")


def _refs(key):
    rows = []
    refs = list(content.CASES[key]["refs"])
    if key == "breast":                     # add the outcome-validation sources once; skip any already listed
        have = " ".join(r[0].lower() for r in refs)
        refs += [r for r, k in zip(OUTCOME_REFS, OUTCOME_KEYS) if k not in have]
    for cite, url, kind in refs:
        link = f' <a href="{url}" target="_blank">open</a>' if url else ""
        rows.append(f'<div class="card" style="margin-bottom:.6rem"><p><b>{kind}</b> · {cite}{link}</p></div>')
    st.markdown("".join(rows), unsafe_allow_html=True)


def _gbd_tab():
    g = content.GBD_BREAST
    st.markdown("**Global context, GBD 2023** (Lancet Oncology 2026;27:302-326).")
    a, b, c3, d4 = st.columns(4)
    a.metric("Incident cases, 2023", f"{g['cases_m']:.2f} million")
    b.metric("Deaths, 2023", f"{g['deaths_k']:,} thousand")
    c3.metric("DALYs, 2023", f"{g['dalys_m']:.1f} million")
    d4.metric("Forecast cases, 2050", f"{g['cases_2050_m']:.2f} million", f"{g['deaths_2050_m']:.2f} million deaths", delta_color="off")
    fig = go.Figure()
    fig.add_bar(x=g["groups"], y=g["asir"], name="Incidence (ASIR)", marker_color="#38BDF8")
    fig.add_bar(x=g["groups"], y=g["asmr"], name="Mortality (ASMR)", marker_color="#EF4444")
    fig.update_layout(barmode="group", yaxis_title="Rate per 100,000", title="2023 by World Bank income group")
    st.plotly_chart(style_fig(fig, 420), width="stretch")


def _hcc_guidance_tab():
    G = content.HCC_GUIDE
    cols = st.columns(3, gap="medium")
    for i, (t, b) in enumerate(G["facts"]):
        cols[i % 3].markdown(card(t, b), unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(G["tests"], columns=("Test", "Sensitivity", "Specificity")), hide_index=True, width="stretch")


def case_page(key):
    c = content.CASES[key]
    page_header(f"{c['title']}: from tumor events to trajectory", f"Published case study: {c['study']}. {c['finding']}", "Oncology case studies")
    if key in ("liver", "lung"):
        _series_banner()
    names = ["3D + 2D Mechanism", "Tumor stages", "RMTI assessment", "Trajectory"]
    if key == "liver":
        names.append("Surveillance guidance")
    if key == "breast":
        names.append("Global burden")
        names.append("Outcome validation")
    names.append("Sources")
    tabs = st.tabs(names)
    it = iter(tabs)
    with next(it):
        _video(key, c["title"].lower())
    with next(it):
        cols = st.columns(4, gap="medium")
        for col, (name, text) in zip(cols, c["stages"]):
            col.markdown(card(name, text), unsafe_allow_html=True)
    with next(it):
        st.dataframe(pd.DataFrame(c["mapping"], columns=("Lever", "Published data used")), hide_index=True, width="stretch")
        a, b = st.columns(2)
        a.metric("R at first review", f"{c['r_before']:.3f}")
        a.markdown(badge(core.tier(c["r_before"])), unsafe_allow_html=True)
        b.metric("R after improvement", f"{c['r_after']:.3f}", f"{(c['r_after'] / c['r_before'] - 1) * 100:.0f}%", delta_color="inverse")
        b.markdown(badge(core.tier(c["r_after"])), unsafe_allow_html=True)
    with next(it):
        g1, g2 = st.columns((1, 2.2), gap="large")
        with g1:
            L = st.slider("L", 0.0, 1.0, 0.5, 0.01, key=f"{key}L")
            E = st.slider("E", 0.0, 1.0, 0.5, 0.01, key=f"{key}E")
        pts = []
        with g2:
            cols = st.columns(4)
            for i, col in enumerate(cols):
                v = col.slider(f"V cycle {i + 1}", 0.0, 1.0, round(0.60 - 0.04 * i, 2), 0.01, key=f"{key}V{i}")
                r = col.slider(f"ρ cycle {i + 1}", 0.0, 0.95, round(0.20 + 0.12 * i, 2), 0.01, key=f"{key}R{i}")
                pts.append(core.score(L, E, v, r)["R_raw"])
        fig = go.Figure()
        add_tier_bands(fig)
        fig.add_trace(go.Scatter(x=list(range(1, 5)), y=pts, mode="lines+markers", line=dict(color="#0F172A", width=4), marker=dict(size=13)))
        fig.update_layout(xaxis=dict(title="Review cycle", dtick=1), yaxis_title="Residual risk R", yaxis_range=(0, max(0.4, max(pts) * 1.2)), showlegend=False)
        st.plotly_chart(style_fig(fig, 360), width="stretch")       
    if key == "liver":
        with next(it):
            _hcc_guidance_tab()
    if key == "breast":
        with next(it):
            _gbd_tab()
        with next(it):
            st.markdown("**Does RMTI agree with real outcomes?** This series tests the breast cancer scores on this page against "
                        "registry survival and published risk-model results.")
            _outcome_series()
    with next(it):
        _refs(key)
    disclaimer()


def johnson_page():
    J = content.JOHNSON
    page_header("HCC progression: the pathway matters for surveillance", "Johnson et al. (BJC Reports, 2024) followed 2,592 non-cirrhotic chronic liver disease patients.", "Oncology case studies")
    k0, k1, k2, k3 = st.columns(4, gap="medium")
    k0.metric("HCC developed", f"{J['hcc']}", f"{J['hcc'] / J['n']:.0%} of cohort", delta_color="off")
    k1.metric("Never passed through cirrhosis", f"{J['no_cirrhosis']}", "28% of HCC", delta_color="off")
    k2.metric("HBV that skipped cirrhosis", f"{J['hbv_direct']} of {J['hbv_total']}", "69%", delta_color="off")
    k3.metric("HCC per 1,000 patient-years", f"{J['rate_noncirr']} vs {J['rate_cirr']}", "non-cirrhotic vs cirrhotic", delta_color="off")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        fig = go.Figure(go.Bar(x=("Passed through cirrhosis", "Remained non-cirrhotic"), y=(J["via_cirrhosis"], J["no_cirrhosis"]), marker_color=("#0284C7", "#EF4444"), text=(J["via_cirrhosis"], J["no_cirrhosis"]), textposition="outside"))
        fig.update_layout(title="Pathway to HCC (n = 172)", yaxis_title="Patients")
        st.plotly_chart(style_fig(fig, 400), width="stretch")
    with c2:
        fig = go.Figure(go.Bar(x=("Hepatitis B", "Hepatitis C"), y=(J["hbv_direct"] / J["hbv_total"] * 100, J["hcv_noncirr"] / J["hcv_total"] * 100), marker_color=("#EF4444", "#38BDF8"), text=(f"{J['hbv_direct']}/{J['hbv_total']}", f"{J['hcv_noncirr']}/{J['hcv_total']}"), textposition="outside"))
        fig.update_layout(title="HCC without cirrhosis, by aetiology", yaxis_title="% of HCC cases", yaxis_range=(0, 100))
        st.plotly_chart(style_fig(fig, 400), width="stretch")
    with st.container(border=True):
        st.markdown("**RMTI Process & Clinical Outcome**")
        st.write("28% of all HCC cases (and 69% of HBV-related HCC) bypassed cirrhosis entirely. RMTI decouples Exposure (E) and Resilience (ρ) from cirrhosis-only gating.")
    disclaimer()


def urban_page():
    from views import urban_cases
    urban_cases.render()

def videos_page():
    page_header("Video library", "Narrated walkthroughs of the framework and the case studies.", "Case studies")
    st.subheader("Outcome validation series: testing RMTI against real outcomes")
    st.caption("Four short videos that follow the preprint. Videos appear here as they are released.")
    st.caption("Page build 2026-12-05-c")          # if you can read this line on the live site, this file is the one running
    _outcome_series()
    sets = [m for m in media3d.all_media() if m["ready"]]
    if sets:
        st.subheader("Narrated 3D walkthroughs")
        for m in sets:
            st.markdown(f"**{m['title']}** \u00b7 {m['total_seconds']:.0f} s")
            st.video(m["paths"]["narrated"] or m["urls"]["narrated"])
    others = [f for f in content.all_videos() if "rmti_outcome_" not in os.path.basename(f).lower()]
    if others:
        st.subheader("Case study videos")
    for f in others:
        st.markdown(f"**{os.path.basename(f)}**")
        _show_video(f, os.path.basename(f))
    disclaimer()


def liver():
    case_page("liver")


def lung():
    case_page("lung")


def breast():
    case_page("breast")

