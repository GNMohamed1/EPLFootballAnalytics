"""Pitchside - Premier League Analysis (Streamlit).
Every number comes from data/payload.json, the same data file the HTML dashboard uses."""
import base64, json, math, re
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Pitchside | Premier League Analysis", page_icon="⚽", layout="wide", initial_sidebar_state="collapsed")
ROOT = Path(__file__).parent
D = json.loads((ROOT / "data" / "payload.json").read_text(encoding="utf-8"))
SEASONS, SHORT = D["meta"]["seasons"], D["meta"]["short"]
TEAMS = D["meta"]["teams"]
ZN = D["meta"]["zones"]
COL = {"teal": "#2A8C9B", "tealL": "#9CC3CB", "green": "#2E9E5B", "away": "#8B7FD4", "orange": "#C9A227", "sky": "#4CC3DA", "red": "#EE2742", "grey": "#8FA9AF",
       "ink": "#DCEBEE", "muted": "#8FB0B6", "grid": "#16414B", "axis": "#4D7078"}
ZC = {"UCL": "teal", "UEL": "sky", "UECL": "green", "REL": "red", "": "grey"}
POSC = {"FW": "teal", "MF": "sky", "DF": "muted", "GK": "away"}
POSN = {"FW": "Forward", "MF": "Midfielder", "DF": "Defender", "GK": "Goalkeeper"}
PAL = ["teal", "green", "orange", "sky", "red", "grey"]
col = lambda n: COL.get(n, n)
BADGE = {"Manchester Utd": "Manchester United", "Newcastle": "Newcastle United", "Nottingham": "Nottingham Forest", "Tottenham": "Tottenham Hotspur",
         "West Ham": "West Ham United", "Wolves": "Wolverhampton Wanderers"}


@st.cache_data
def b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


@st.cache_data
def badge(team):
    p = ROOT / "assets" / "badges" / f"{BADGE.get(team, team)}.png"
    return "data:image/png;base64," + b64(p) if p.exists() else None


def _get(path):
    t = D
    for k in path.split("/"):
        t = t[k]
    return t


@st.cache_data
def rows(path):
    t = _get(path)
    return pd.DataFrame(t["rows"], columns=t["cols"])


def tbl(t):
    return pd.DataFrame(t["rows"], columns=t["cols"])


# ------------------------------------------------------------------ style
bg_cover = b64(ROOT / "assets" / "img0.jpg")
bg_page = b64(ROOT / "assets" / "img1.jpg")
logo = b64(ROOT / "assets" / "logo.png")
st.markdown(f"""<style>
:root{{--gold:#C9A227;--goldb:#E8C766;--base:#05181D;--card:#0B2B33;--line:#16414B;--ink:#EAF4F5;--muted:#8FB0B6;--teal:#2A8C9B}}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stToolbar"],[data-testid="stDecoration"],header[data-testid="stHeader"]{{display:none!important}}
.stApp{{background:linear-gradient(180deg,rgba(5,24,29,.93),rgba(5,24,29,.97)),url(data:image/jpeg;base64,{bg_page}) center/cover fixed;color:var(--ink)}}
.block-container{{padding:0 1.2rem 1.5rem;max-width:1700px}}
.st-key-topbar{{background:#092C33;border-bottom:3px solid var(--gold);margin:0 -1.2rem 12px;padding:6px 1.2rem;position:sticky;top:0;z-index:50}}
.brand{{display:flex;align-items:center;gap:8px}}
.brand .logo{{height:30px;width:auto;display:block;flex:0 0 auto}}
.brand b{{font:700 .98rem/1.15 'Segoe UI',sans-serif;letter-spacing:.06em;color:#fff;display:block;white-space:nowrap}}
.brand small{{font-size:.6rem;color:#99C2CA;letter-spacing:.04em}}
.st-key-navbox [role=radiogroup],.st-key-scopebox [role=radiogroup],[class*="st-key-sub_"] [role=radiogroup]{{gap:2px;flex-wrap:nowrap}}
.st-key-navbox label,.st-key-scopebox label,[class*="st-key-sub_"] label{{margin:0;cursor:pointer}}
.st-key-navbox label>div>div:first-child,.st-key-scopebox label>div>div:first-child,[class*="st-key-sub_"] label>div>div:first-child{{display:none}}
.st-key-navbox label{{padding:.75rem .34rem;color:#B2D1D7;transition:background .14s,color .14s;border-bottom:3px solid transparent}}
.st-key-navbox label p{{font-weight:600;font-size:.74rem;letter-spacing:.05em;text-transform:uppercase;white-space:nowrap}}
.st-key-navbox label:hover{{background:#12444E;color:#fff}}
.st-key-navbox label:has(input:checked){{background:#12444E;color:#fff;border-bottom-color:var(--gold)}}
.st-key-scopebox label{{border:1px solid #245C67;border-radius:3px;padding:.3rem .4rem;color:#BFDBE1;transition:all .14s}}
.st-key-scopebox label p{{font-size:.8rem;font-weight:600}}
.st-key-scopebox label:hover{{border-color:#63A4B1;color:#fff}}
.st-key-scopebox label:has(input:checked){{background:var(--gold);border-color:var(--gold);color:#0b1a1d}}
.st-key-scopebox [role=radiogroup]{{justify-content:flex-end}}
[class*="st-key-sub_"] label{{padding:.45rem .9rem;color:var(--muted);border-bottom:3px solid transparent;transition:color .12s}}
[class*="st-key-sub_"] label:hover{{color:#fff}}
[class*="st-key-sub_"] label:has(input:checked){{color:#fff;border-bottom-color:var(--gold)}}
[class*="st-key-sub_"] label p{{font-weight:600}}
[data-testid="stVerticalBlockBorderWrapper"]{{background:rgba(8,36,44,.42);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border:1px solid var(--line)!important;border-radius:6px;transition:border-color .2s,box-shadow .2s}}
[data-testid="stVerticalBlockBorderWrapper"]:hover{{border-color:#24606c!important}}
.ptitle{{font:700 .95rem 'Segoe UI',sans-serif;color:var(--ink);letter-spacing:.02em}}
.ptitle small{{color:var(--muted);font-weight:400;margin-left:.5rem;font-size:.75rem}}
.champs{{width:100%;border-collapse:collapse;font-size:.82rem}}.champs th{{text-align:left;color:var(--muted);font-weight:600;padding:.45rem .5rem;border-bottom:1px solid var(--line)}}.champs td{{padding:.55rem .5rem;border-bottom:1px solid var(--line);vertical-align:top}}
.pfoot{{color:var(--muted);font-size:.74rem;padding:.2rem .2rem 0}}
div[class*="st-key-x_"] button{{background:transparent;border:1px solid var(--line);color:var(--muted);padding:.1rem .5rem;min-height:0;font-size:.72rem;float:right}}
div[class*="st-key-x_"] button:hover{{border-color:var(--gold);color:var(--goldb)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.7rem;margin:.2rem 0 .7rem}}
.kpi{{background:rgba(8,36,44,.42);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:6px;padding:.7rem .9rem;transition:transform .2s,border-color .2s,box-shadow .2s;animation:psUp .6s ease-out both}}
.kpi:hover{{transform:translateY(-3px);border-color:var(--gold);box-shadow:0 8px 20px rgba(0,0,0,.35)}}
.kpi b{{display:block;font:700 1.7rem/1.1 'Segoe UI',sans-serif;color:var(--goldb);font-variant-numeric:tabular-nums}}
.kpi span{{font-size:.68rem;color:var(--muted);text-transform:uppercase;letter-spacing:.06em}}
.kpi:nth-child(2){{animation-delay:.05s}}.kpi:nth-child(3){{animation-delay:.1s}}.kpi:nth-child(4){{animation-delay:.15s}}.kpi:nth-child(5){{animation-delay:.2s}}.kpi:nth-child(6){{animation-delay:.25s}}.kpi:nth-child(7){{animation-delay:.3s}}
@keyframes psUp{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
.block-container [data-testid="stVerticalBlockBorderWrapper"]{{animation:psUp .55s ease-out both}}
.qhead .t{{font:700 1.15rem 'Segoe UI';color:var(--ink)}} .qhead .ar{{direction:rtl;text-align:right;color:var(--muted);margin-top:.15rem}}
.tag{{display:inline-block;padding:.05rem .45rem;border-radius:3px;font-size:.68rem;font-weight:700;color:#06181c;margin-right:.5rem;text-transform:uppercase;letter-spacing:.04em}}
.headline{{background:#0F333C;border-left:3px solid var(--gold);padding:.55rem .8rem;margin:.5rem 0;border-radius:3px}}
.cover{{height:78vh;min-height:520px;margin-top:6px;border-radius:8px;border:1px solid rgba(201,162,39,.35);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;
 background:linear-gradient(180deg,rgba(3,17,21,.78),rgba(3,17,21,.35) 45%,rgba(3,17,21,.85)),url(data:image/jpeg;base64,{bg_cover}) center/cover;animation:psFade 1.1s ease-out both}}
.cover .eyebrow{{color:var(--gold);letter-spacing:.28em;font-size:.8rem;font-weight:700;text-transform:uppercase;margin-top:1rem}}
.cover .sub{{font:700 1.5rem Georgia,serif;color:#fff;margin-top:.8rem}}
.cover h1{{font:700 4rem/1.05 Georgia,serif;color:var(--goldb);margin:.2rem 0 1rem;animation:psUp 1s .15s ease-out both}}
.cover .team small{{letter-spacing:.2em;color:var(--muted);font-size:.7rem}} .cover .team div{{color:#b9cfd3;font-family:Georgia,serif}}
.cover .ball{{animation:psSpin 14s linear infinite}}
.cover .mark{{height:92px;width:auto;display:block;margin:0 auto;filter:drop-shadow(0 6px 20px rgba(0,0,0,.6))}}
@keyframes psSpin{{to{{transform:rotate(360deg)}}}}
@keyframes psFade{{from{{opacity:0}}to{{opacity:1}}}}
.st-key-enter,.st-key-enter [data-testid=stButton],.st-key-enter [data-testid=stElementContainer]{{width:100%!important}}
.st-key-enter [data-testid=stButton]{{display:flex;justify-content:center}}
.st-key-enter [data-testid=stButton] button{{width:auto!important;min-width:0}}
.brand small{{white-space:nowrap;font-size:.6rem}}
.st-key-enter{{display:flex;justify-content:center;margin-top:calc(-39vh - 1.1rem);position:relative;z-index:5}}
.st-key-enter button{{background:var(--gold);color:#101a1c;border:0;border-radius:999px;padding:.7rem 2.2rem;font-weight:800;letter-spacing:.14em;text-transform:uppercase;transition:transform .15s,box-shadow .15s}}
.st-key-enter button:hover{{transform:translateY(-2px) scale(1.03);box-shadow:0 8px 22px rgba(201,162,39,.4);color:#000;background:var(--goldb)}}
.coverfoot{{text-align:center;color:var(--muted);font-size:.75rem;margin-top:.8rem}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style>""", unsafe_allow_html=True)


EXTRA_CSS = """<style>
html,body,.stApp,[data-testid=stAppViewContainer],[data-testid=stMain]{height:100vh!important;overflow:hidden!important}
[data-testid=stMainBlockContainer]{height:100vh;display:flex;flex-direction:column;overflow:hidden;padding:0 1.2rem 10px!important;max-width:1760px}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]{flex:1 1 auto;min-height:0;gap:.5rem}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stElementContainer]:has(iframe[height="0"]){display:none}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child:has(>[data-testid=stHorizontalBlock]){flex:1 1 0;min-height:0}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]{height:100%;align-items:stretch}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]>[data-testid=stColumn]{display:flex;flex-direction:column;min-height:0}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]>[data-testid=stColumn]>[data-testid=stVerticalBlock]{flex:1 1 0;min-height:0}
[data-testid=stColumn]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child:has(>[data-testid=stHorizontalBlock]){flex:1 1 0;min-height:0}
[data-testid=stColumn]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]{height:100%;align-items:stretch}
[data-testid=stColumn]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]>[data-testid=stColumn]{display:flex;flex-direction:column;min-height:0}
[data-testid=stColumn]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:last-child>[data-testid=stHorizontalBlock]>[data-testid=stColumn]>[data-testid=stVerticalBlock]{flex:1 1 0;min-height:0}
[data-testid=stLayoutWrapper]:has(>[class*="st-key-card_"]){flex:1 1 0;min-height:0}
[class*="st-key-card_"]{background:rgba(8,36,44,.42);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:6px;height:100%;min-height:0;overflow:hidden;padding:.55rem .7rem!important;gap:.3rem!important}
[data-testid=stLayoutWrapper]:has(>[class*="st-key-fill"]){flex:1 1 0;min-height:0}
[class*="st-key-card_"]>[data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock]){flex:0 0 auto!important;min-height:2rem!important}
[class*="st-key-card_"]>[data-testid=stLayoutWrapper]:has(>[data-testid=stHorizontalBlock]) [data-testid=stColumn]{min-height:2rem!important}
[class*="st-key-fill"]{flex:1 1 0;min-height:0;height:100%;display:flex;flex-direction:column}
[class*="st-key-fill"]>[data-testid=stElementContainer]{flex:1 1 0;min-height:0}
[class*="st-key-fillx_"]>[data-testid=stElementContainer]:has([data-testid=stMarkdownContainer]){flex:0 0 auto}
[class*="st-key-card_notes_"]{overflow-y:auto!important}
[class*="st-key-fillv_"],[class*="st-key-fillh_"],[class*="st-key-filll_"],[class*="st-key-fills_"],[class*="st-key-fillm_"]{position:relative;min-height:90px}
[class*="st-key-fillv_"]>[data-testid=stElementContainer],[class*="st-key-fillh_"]>[data-testid=stElementContainer],[class*="st-key-filll_"]>[data-testid=stElementContainer],[class*="st-key-fills_"]>[data-testid=stElementContainer],[class*="st-key-fillm_"]>[data-testid=stElementContainer]{position:absolute;inset:0;overflow:hidden}
[class*="st-key-fill"] [data-testid=stPlotlyChart],[class*="st-key-fill"] .stPlotlyChart,[class*="st-key-fill"] [data-testid=stFullScreenFrame],[class*="st-key-fill"] [data-testid=stDataFrame]{height:100%!important}
.st-key-topbar{width:100%!important;margin-left:0!important;margin-right:0!important;margin-top:-16px!important;padding:6px 1.4rem!important;position:relative!important;background:rgba(6,32,38,.58)!important;backdrop-filter:blur(7px);margin-bottom:6px!important}
.st-key-labq{flex:1 1 0;min-height:0;overflow-y:auto;background:rgba(8,36,44,.42);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:6px;padding:.4rem .6rem}
[data-testid=stLayoutWrapper]:has(>.st-key-labq){flex:1 1 0;min-height:0}
.kpis{margin:0 0 .45rem!important}.kpi span{line-height:1.3!important;display:block}.kpi{padding:.45rem .8rem!important}.kpi b{font-size:1.35rem!important}
[data-testid=stMarkdownContainer] p{margin-bottom:.2rem}
.cover{height:calc(100vh - 118px)!important;min-height:360px!important;margin-top:0!important;position:relative;overflow:hidden}
.cover h1{font-size:clamp(2.2rem,5.2vw,4rem)!important}
.st-key-enter{margin-top:calc(-.30*(100vh - 118px) - 1.3rem)!important}
.coverfoot{position:fixed;bottom:12px;left:0;right:0;margin:0!important;z-index:3}
.fig{position:absolute;bottom:9%;height:46%;opacity:.62;stroke:#E8C766;fill:none;stroke-width:5;stroke-linecap:round;stroke-linejoin:round;filter:drop-shadow(0 0 8px rgba(201,162,39,.35));animation:psFloat 5s ease-in-out infinite}
.fig circle.f{fill:#E8C766;stroke:none}.fig.l{left:5%}.fig.r{right:5%;animation-delay:1.3s}.fig.m{left:25%;height:34%;bottom:12%;opacity:.42;animation-delay:.6s}.fig.m2{right:25%;left:auto;height:34%;bottom:12%;opacity:.42;animation-delay:2s}
@keyframes psFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}
.ph{position:absolute;width:104px;text-align:center;animation:psFloat 5s ease-in-out infinite}.ph.pl{left:4.5%}.ph.pr{right:4.5%}
.ph img{width:96px;height:96px;border-radius:50%;object-fit:cover;border:3px solid #E8C766;box-shadow:0 4px 18px rgba(0,0,0,.55)}
.ph span{display:block;margin-top:.3rem;font-size:.72rem;color:#EAF4F5;text-shadow:0 1px 4px #000;font-weight:600}
@media (max-width:900px){.ph{display:none}}
/* position filter chips follow the position colour ramp (chips colour by order FW, MF, DF, GK) */
.st-key-pf_pos span[data-tag]{border:0!important;font-weight:600!important}
.st-key-pf_pos span[data-tag],.st-key-pf_pos span[data-tag] span{color:#06181c!important}
.st-key-pf_pos span[data-tag] button svg{stroke:#06181c!important}
.st-key-pf_pos span[data-tag][aria-label="Forward"]{background:#2A8C9B!important}
.st-key-pf_pos span[data-tag][aria-label="Midfielder"]{background:#4CC3DA!important}
.st-key-pf_pos span[data-tag][aria-label="Defender"]{background:#8FB0B6!important}
.st-key-pf_pos span[data-tag][aria-label="Goalkeeper"]{background:#8B7FD4!important}
/* every chart draws in */
[class*="st-key-fillv_"] .barlayer .point:nth-child(2) path{animation-delay:0.05s}[class*="st-key-fillh_"] .barlayer .point:nth-child(2) path{animation-delay:0.05s}[class*="st-key-fillv_"] .barlayer .point:nth-child(3) path{animation-delay:0.10s}[class*="st-key-fillh_"] .barlayer .point:nth-child(3) path{animation-delay:0.10s}[class*="st-key-fillv_"] .barlayer .point:nth-child(4) path{animation-delay:0.15s}[class*="st-key-fillh_"] .barlayer .point:nth-child(4) path{animation-delay:0.15s}[class*="st-key-fillv_"] .barlayer .point:nth-child(5) path{animation-delay:0.20s}[class*="st-key-fillh_"] .barlayer .point:nth-child(5) path{animation-delay:0.20s}[class*="st-key-fillv_"] .barlayer .point:nth-child(6) path{animation-delay:0.25s}[class*="st-key-fillh_"] .barlayer .point:nth-child(6) path{animation-delay:0.25s}[class*="st-key-fillv_"] .barlayer .point:nth-child(7) path{animation-delay:0.30s}[class*="st-key-fillh_"] .barlayer .point:nth-child(7) path{animation-delay:0.30s}[class*="st-key-fillv_"] .barlayer .point:nth-child(8) path{animation-delay:0.35s}[class*="st-key-fillh_"] .barlayer .point:nth-child(8) path{animation-delay:0.35s}[class*="st-key-fillv_"] .barlayer .point:nth-child(9) path{animation-delay:0.40s}[class*="st-key-fillh_"] .barlayer .point:nth-child(9) path{animation-delay:0.40s}[class*="st-key-fillv_"] .barlayer .point:nth-child(10) path{animation-delay:0.45s}[class*="st-key-fillh_"] .barlayer .point:nth-child(10) path{animation-delay:0.45s}[class*="st-key-fillv_"] .barlayer .point:nth-child(11) path{animation-delay:0.50s}[class*="st-key-fillh_"] .barlayer .point:nth-child(11) path{animation-delay:0.50s}[class*="st-key-fillv_"] .barlayer .point:nth-child(12) path{animation-delay:0.55s}[class*="st-key-fillh_"] .barlayer .point:nth-child(12) path{animation-delay:0.55s}[class*="st-key-fillv_"] .barlayer .point:nth-child(13) path{animation-delay:0.60s}[class*="st-key-fillh_"] .barlayer .point:nth-child(13) path{animation-delay:0.60s}[class*="st-key-fillv_"] .barlayer .point:nth-child(14) path{animation-delay:0.65s}[class*="st-key-fillh_"] .barlayer .point:nth-child(14) path{animation-delay:0.65s}[class*="st-key-fillv_"] .barlayer .point:nth-child(15) path{animation-delay:0.70s}[class*="st-key-fillh_"] .barlayer .point:nth-child(15) path{animation-delay:0.70s}[class*="st-key-fillv_"] .barlayer .point:nth-child(16) path{animation-delay:0.75s}[class*="st-key-fillh_"] .barlayer .point:nth-child(16) path{animation-delay:0.75s}[class*="st-key-fillv_"] .barlayer .point:nth-child(17) path{animation-delay:0.80s}[class*="st-key-fillh_"] .barlayer .point:nth-child(17) path{animation-delay:0.80s}[class*="st-key-fillv_"] .barlayer .point:nth-child(18) path{animation-delay:0.85s}[class*="st-key-fillh_"] .barlayer .point:nth-child(18) path{animation-delay:0.85s}[class*="st-key-fillv_"] .barlayer .point:nth-child(19) path{animation-delay:0.90s}[class*="st-key-fillh_"] .barlayer .point:nth-child(19) path{animation-delay:0.90s}[class*="st-key-fillv_"] .barlayer .point:nth-child(20) path{animation-delay:0.95s}[class*="st-key-fillh_"] .barlayer .point:nth-child(20) path{animation-delay:0.95s}[class*="st-key-fillv_"] .barlayer .point:nth-child(21) path{animation-delay:1.00s}[class*="st-key-fillh_"] .barlayer .point:nth-child(21) path{animation-delay:1.00s}[class*="st-key-fillv_"] .barlayer .point:nth-child(22) path{animation-delay:1.05s}[class*="st-key-fillh_"] .barlayer .point:nth-child(22) path{animation-delay:1.05s}[class*="st-key-fillv_"] .barlayer .point:nth-child(23) path{animation-delay:1.10s}[class*="st-key-fillh_"] .barlayer .point:nth-child(23) path{animation-delay:1.10s}[class*="st-key-fillv_"] .barlayer .point:nth-child(24) path{animation-delay:1.15s}[class*="st-key-fillh_"] .barlayer .point:nth-child(24) path{animation-delay:1.15s}
@keyframes psGrowY{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes psGrowX{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes psDraw{from{stroke-dashoffset:5000}to{stroke-dashoffset:0}}
@keyframes psPop{from{transform:scale(0);opacity:0}to{transform:scale(1);opacity:1}}
@keyframes psFadeIn{from{opacity:0}to{opacity:1}}
[class*="st-key-fillv_"] .barlayer .point path{transform-box:fill-box;transform-origin:50% 100%;animation:psGrowY .9s cubic-bezier(.2,.8,.2,1) both}
[class*="st-key-fillh_"] .barlayer .point path{transform-box:fill-box;transform-origin:0 50%;animation:psGrowX .9s cubic-bezier(.2,.8,.2,1) both}
[class*="st-key-filll_"] .scatterlayer .js-line,[class*="st-key-fills_"] .scatterlayer .js-line{stroke-dasharray:5000;animation:psDraw 1.5s ease-out both}
[class*="st-key-filll_"] .scatterlayer .points,[class*="st-key-fills_"] .scatterlayer .points{animation:psFadeIn 1s ease-out both}
[class*="st-key-fillm_"] .heatmaplayer,[class*="st-key-fillm_"] .barlayer{animation:psFadeIn 1s ease-out both}
[class*="st-key-fill"] .textpoint,[class*="st-key-fill"] .annotation{animation:psFadeIn 1.4s ease-out both}
/* B: nothing cut off */
[class*="st-key-card_"]>[data-testid=stElementContainer]:has(.pfoot){flex:0 0 auto!important;min-height:fit-content}
.pfoot{line-height:1.3;font-size:.72rem;padding:.15rem .2rem .1rem}
[class*="st-key-card_"]>[data-testid=stElementContainer]:has(.pfoot),[class*="st-key-card_"]>[data-testid=stElementContainer]:has(.pfoot) [data-testid=stMarkdown],[class*="st-key-card_"]>[data-testid=stElementContainer]:has(.pfoot) [data-testid=stMarkdownContainer]{height:auto!important;min-height:max-content!important;flex:0 0 auto!important;overflow:visible!important}
[data-testid=stLayoutWrapper]:has(>[class*="st-key-card_fit_"]){flex:0 0 auto!important}
[class*="st-key-card_fit_"]{height:auto!important}
[class*="st-key-card_fit_"]>[data-testid=stLayoutWrapper]:has(>[class*="st-key-fill"]),[class*="st-key-card_fit_"] [class*="st-key-fill"],[class*="st-key-card_fit_"] [class*="st-key-fill"]>[data-testid=stElementContainer]{flex:0 0 auto!important;height:auto!important;min-height:0!important}
div[class*="st-key-x_"] button{white-space:nowrap!important;min-width:max-content;padding:.1rem .45rem!important}
div[class*="st-key-x_"] button p{white-space:nowrap}
.pleg{display:flex;gap:.85rem;flex-wrap:wrap;font-size:.72rem;color:#8FB0B6;margin:-.1rem 0 .1rem}
.pleg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:middle}
.tscroll{max-height:calc(100vh - 410px);min-height:140px;overflow:auto}
.cmp{width:100%;border-collapse:collapse;font-size:.83rem}.cmp th{color:var(--muted);font-weight:600;text-align:right;padding:.4rem .5rem;border-bottom:1px solid var(--line);vertical-align:bottom}.cmp th:first-child{text-align:left}.cmp th img{margin-bottom:.2rem}
.cmp td{padding:.38rem .5rem;border-bottom:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums}.cmp td.mt{text-align:left;color:var(--ink)}.cmp td.best{background:rgba(42,140,155,.28);font-weight:700}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stElementContainer],[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]>[data-testid=stLayoutWrapper]:not(:last-child){flex-shrink:0}
[class*="st-key-card_"]>[data-testid=stElementContainer]{flex-shrink:0}
[data-testid=stMarkdown]:has(.pfoot,.kpis,.champs,.cmp,.tscroll) [data-testid=stMarkdownContainer]{margin-bottom:0!important}
[class*="st-key-labq"]{max-height:calc(100vh - 335px);overflow:auto;padding-right:4px}
[class*="st-key-card_notes_"]{max-height:calc(100vh - 330px);overflow:auto}
.nscroll{max-height:calc(100vh - 560px);min-height:56px;overflow:auto}
[class*="st-key-card_"]{min-height:0}
[class*="st-key-fillx_"]{min-height:0;overflow:hidden}
</style>"""
st.markdown(EXTRA_CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ state and top bar
PAGES = ["Start", "Overview", "Teams", "Players", "Compare", "Goalkeepers", "Matches & Referees", "Analytics Lab"]
SCOPES = ["All 5"] + SHORT
st.session_state.setdefault("page", "Start")
st.session_state.setdefault("scope", "All 5")
with st.container(key="topbar"):
    c1, c2, c3 = st.columns([1.9, 6.3, 3.6], vertical_alignment="center")
    c1.markdown(f'<div class="brand"><img class="logo" alt="" src="data:image/png;base64,{logo}"><div><b>PITCHSIDE</b><small>PREMIER LEAGUE · DATA STUDIO</small></div></div>', unsafe_allow_html=True)
    with c2.container(key="navbox"):
        st.radio("Page", PAGES, key="page", horizontal=True, label_visibility="collapsed")
    if st.session_state.page != "Start":
        with c3.container(key="scopebox"):
            st.radio("Scope", SCOPES, key="scope", horizontal=True, label_visibility="collapsed")
page = st.session_state.page

_BG = {"Start": ("img0", "center", "rgba(3,17,21,.35)"), "Overview": ("img1", "center 30%", "rgba(10,70,82,.30)"), "Teams": ("img2", "center", "rgba(20,45,100,.30)"),
       "Players": ("img0", "left center", "rgba(20,100,60,.28)"), "Compare": ("img2", "right center", "rgba(130,95,10,.26)"), "Goalkeepers": ("img1", "center 70%", "rgba(80,40,120,.28)"),
       "Matches & Referees": ("img0", "right bottom", "rgba(120,30,35,.26)"), "Analytics Lab": ("img2", "left bottom", "rgba(10,90,100,.30)")}
_img, _pos, _tint = _BG[page]
st.markdown(f"""<style>.stApp{{background:linear-gradient(180deg,rgba(5,24,29,.22) 0,rgba(5,24,29,.62) 110px,rgba(5,24,29,.80) 100%),linear-gradient({_tint},{_tint}),url(data:image/jpeg;base64,{b64(ROOT / "assets" / (_img + ".jpg"))}) {_pos}/cover fixed!important}}</style>""", unsafe_allow_html=True)
# count-up for KPI cards (hidden frame; only touches the number text and restores the exact value when done)
components.html("""<script>
(function(){try{var d=window.parent.document;
 function run(){d.querySelectorAll('.kpi b.cu').forEach(function(el){if(el.dataset.done) return; var t=(el.textContent||'').trim(); el.dataset.done='1';
  var m=t.match(/^([^0-9\\-]*)(-?[0-9][0-9,]*\\.?[0-9]*)(.*)$/); if(!m) return; var raw=m[2].replace(/,/g,''), target=parseFloat(raw); if(isNaN(target)) return;
  var dec=(raw.split('.')[1]||'').length, comma=m[2].indexOf(',')>-1, t0=performance.now(), dur=900;
  function fmt(v){var s=v.toFixed(dec); if(comma){var p=s.split('.'); p[0]=p[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g,','); s=p.join('.');} return m[1]+s+m[3];}
  (function step(now){var k=Math.min(1,(now-t0)/dur), e=1-Math.pow(1-k,3); el.textContent=k<1?fmt(target*e):t; if(k<1) requestAnimationFrame(step);})(t0);});}
 var rt=null; function fix(){d.querySelectorAll('.js-plotly-plot').forEach(function(p){var fl=p._fullLayout; var bg=p.querySelector('.nsewdrag'); if(!fl||!bg||!fl._size) return; var r=bg.getBoundingClientRect(); if(r.height>0&&Math.abs(r.height-fl._size.h)>6&&!p.dataset.kick){p.dataset.kick='1'; var pe=p.parentElement; pe.style.height='97%'; window.parent.dispatchEvent(new Event('resize')); setTimeout(function(){pe.style.height=''; window.parent.dispatchEvent(new Event('resize')); setTimeout(function(){delete p.dataset.kick},800)},150);}});}
 function later(){clearTimeout(rt); rt=setTimeout(fix,350);} 
 setInterval(fix,1200); d.addEventListener('click',function(){[400,1000,1800,3000].forEach(function(t){setTimeout(function(){window.parent.dispatchEvent(new Event('resize'))},t)})},true);
 run(); later(); [200,500,1000,2000].forEach(function(t){setTimeout(run,t)}); new MutationObserver(function(){run();later()}).observe(d.body,{childList:true,subtree:true});}catch(e){}})();
</script>""", height=0)

SCOPE = "all" if st.session_state.scope == "All 5" else SEASONS[SHORT.index(st.session_state.scope)]
multi = SCOPE == "all"
scope_name = "All 5 seasons" if multi else SCOPE.replace("-", "/")
sh = lambda s: SHORT[SEASONS.index(s)] if s in SEASONS else s
n0 = lambda v: "–" if v is None else f"{round(v):,}"
n1 = lambda v: "–" if v is None else f"{v:.1f}"
n2 = lambda v: "–" if v is None else f"{v:.2f}"
_ctr = [0]


def nk(p="k"):
    _ctr[0] += 1
    import zlib
    sig = repr((page, st.session_state.get("scope"), sorted((k, str(v)) for k, v in st.session_state.items() if str(k).startswith("sub_") or str(k).startswith("sel_"))))
    return f"{p}{_ctr[0]}_{zlib.crc32(sig.encode()) % 100000}"


# ------------------------------------------------------------------ charts: one renderer for every spec (same spec format as the HTML)
FM = {"d0": (",.0f", ""), "d1": (",.1f", ""), "d2": (",.2f", ""), "d3": (",.3f", ""), "pct0": (",.0f", "%"), "pct1": (",.1f", "%"),
      "signed0": ("+,.0f", ""), "signed1": ("+,.1f", ""), "signed2": ("+,.2f", ""), "signed3": ("+,.3f", "")}


def _yrange(vals, spec, pad=.08):
    """Plotly drops a range whose other end is None, so a spec that only pins ymin (usually 0) was
    silently ignored and the axis autoranged. Fill the open end from the data instead."""
    vs = [v for v in vals if v is not None]
    lo, hi = spec.get("ymin"), spec.get("ymax")
    if lo is None and hi is None:
        return None
    if not vs:
        return [lo, hi]
    mn, mx = min(vs), max(vs)
    b0 = lo if lo is not None else mn
    b1 = hi if hi is not None else mx
    span = (b1 - b0) or (abs(b1) or 1)
    if lo is None:
        lo = b0 - span * pad
    if hi is None:
        hi = b1 + span * pad
    return [lo, hi]


def base_layout(fig, h):
    nleg = sum(1 for tr_ in fig.data if tr_.showlegend is not False and tr_.name)
    _ref = any((a.yref == "paper" and a.yanchor == "bottom") or (a.text and "league mean" in str(a.text)) for a in fig.layout.annotations)
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", **({"height": h} if h else {}), margin=dict(l=8, r=(95 if any(a.xanchor == "left" for a in fig.layout.annotations) else (30 if fig.layout.xaxis.ticktext else 12)), t=40 if nleg > 1 else (30 if _ref else 10), b=8),
                      font=dict(color=COL["ink"], size=12),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, font=dict(size=11)), hoverlabel=dict(bgcolor="#0F333C", font_color="#EAF4F5"))
    fig.update_xaxes(gridcolor=COL["grid"], zerolinecolor=COL["grid"], linecolor=COL["axis"])
    fig.update_yaxes(gridcolor=COL["grid"], zerolinecolor=COL["grid"], linecolor=COL["axis"])
    return fig


def a5(cats, vals, lbl="All 5"):
    """Append an overall row/bar for the multi-season view (average of the per-season values)."""
    vs = [v for v in vals if v is not None]
    if not multi or len(vs) < 2:
        return list(cats), list(vals), None
    return list(cats) + [lbl], list(vals) + [sum(vs) / len(vs)], None


def _hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(c1, c2, t):
    a, b = _hex2rgb(c1), _hex2rgb(c2)
    return "#%02X%02X%02X" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _lum(h):
    def f(v):
        v = v / 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = _hex2rgb(h)
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + .05) / (lo + .05)


def _celltxt(bg):
    return "#05181D" if _contrast(bg, "#05181D") >= _contrast(bg, "#EAF4F5") else "#EAF4F5"


def _scale3(t, stops):
    t = 0 if t is None else max(0.0, min(1.0, t))
    i = 0 if t <= .5 else 1
    return _mix(stops[i], stops[i + 1], (t - (0 if i == 0 else .5)) / .5)


def tiptext(tip):
    return "".join(f"<br>{k}: {v}" for k, v in (tip or []))


def _labfix(sp):
    """Payload lab specs still use the pre-rename colour names (green was teal, navy was green)."""
    if not sp: return sp
    m = {"green": "teal", "navy": "away"}
    out = dict(sp)
    if out.get("series"):
        out["series"] = [dict(x, color=m.get(x.get("color"), x.get("color"))) for x in out["series"]]
    if out.get("colors"):
        out["colors"] = [m.get(c, c) for c in out["colors"]]
    if out.get("rows"):
        out["rows"] = [dict(r, color=m.get(r.get("color"), r.get("color"))) if isinstance(r, dict) and "color" in r else r for r in out["rows"]]
    if out.get("groups"):
        out["groups"] = [dict(g, color=m.get(g.get("color"), g.get("color"))) for g in out["groups"]]
    if out.get("color"):
        out["color"] = m.get(out["color"], out["color"])
    if out.get("panels"):
        out["panels"] = [_labfix(x) for x in out["panels"]]
    return out

def build(spec, h=None):
    t = spec["type"]
    fm, suf = FM.get(spec.get("fmt", "d0"), FM["d0"])
    fig = go.Figure()
    if t == "vbar":
        cats = [str(c) for c in spec["cats"]]
        tips = spec.get("tips")
        for i, s in enumerate(spec["series"]):
            vals = s["vals"]
            base = col(s.get("color", PAL[i % 6]))
            colr = [col(c) for c in spec["colors"]] if spec.get("colors") else base
            if spec.get("hl") is not None and not spec.get("colors"):
                colr = [base if j == spec["hl"] else base + "55" for j in range(len(vals))]
            fig.add_trace(go.Bar(x=cats, y=vals, name=s["name"], marker_color=colr,
                                 text=[(f"{v:{fm}}{suf}" if v not in (None, 0) else "") if spec.get("stacked") else (f"{v:{fm}}{suf}" if v is not None else "") for v in vals] if len(cats) <= 12 else None,
                                 textposition="outside", cliponaxis=False, textfont=dict(size=11),
                                 customdata=[tiptext(tips[j]) if tips else "" for j in range(len(cats))],
                                 hovertemplate="%{x}<br>" + s["name"] + ": %{y:" + fm + "}" + suf + "%{customdata}<extra></extra>"))
        for ln in spec.get("lines", []):
            fig.add_trace(go.Scatter(x=cats, y=ln["vals"], name=ln["name"], mode="lines", line=dict(color=col(ln.get("color", "green")), width=2)))
        fig.update_layout(barmode="stack" if spec.get("stacked") else "group", bargap=.25, showlegend=not (spec.get("stacked") and spec.get("series")))
        _rg = _yrange([v for s in spec["series"] for v in s.get("vals", [])] + [v for ln in spec.get("lines", []) for v in ln.get("vals", [])], spec, .12)
        if _rg:
            fig.update_yaxes(range=_rg)
        fig.update_yaxes(ticksuffix=suf, title=spec.get("yTitle"))
        fig.update_xaxes(title=spec.get("xTitle"), type="category")
        if len(cats) > 14:
            fig.update_xaxes(nticks=12)
    elif t == "hbar":
        rw = spec["rows"]
        labels = [r["label"] for r in rw]
        if spec.get("stacked"):
            for i, s in enumerate(spec["series"]):
                v = [r["vals"][i] for r in rw]
                fig.add_trace(go.Bar(y=labels, x=v, orientation="h", name=s["name"], marker_color=col(s["color"]), showlegend=False,
                                     text=[f"{x:{fm}}{suf}" for x in v] if spec.get("inside") else None, textposition="inside", insidetextanchor="middle",
                                     customdata=[tiptext(r.get("tip")) for r in rw], hovertemplate="%{y}<br>" + s["name"] + ": %{x:" + fm + "}" + suf + "%{customdata}<extra></extra>"))
            fig.update_layout(barmode="stack", showlegend=False)
            for i, r in enumerate(rw):
                if r.get("divider"):
                    fig.add_hline(y=i - .5, line=dict(color=COL["axis"], width=1))
            for r in rw:
                if r.get("text"):
                    fig.add_annotation(x=sum(r["vals"]), y=r["label"], text=r["text"], showarrow=False, xanchor="left", xshift=4, font=dict(size=11, color=COL["muted"]))
        else:
            fig.add_trace(go.Bar(y=labels, x=[r["v"] for r in rw], orientation="h", marker_color=[col(r.get("color", "teal")) for r in rw],
                                 text=[r.get("text") or f"{r['v']:{fm}}{suf}" for r in rw], textposition="outside", cliponaxis=False, name="", showlegend=False,
                                 customdata=[tiptext(r.get("tip")) for r in rw], hovertemplate="%{y}: %{x:" + fm + "}" + suf + "%{customdata}<extra></extra>"))
            for lg in spec.get("legend", []):
                fig.add_trace(go.Bar(y=[None], x=[None], name=lg["name"], marker_color=col(lg["color"]), orientation="h"))
        fig.update_yaxes(autorange="reversed", categoryorder="array", categoryarray=labels, automargin=True)
        if spec.get("xmin") is not None or spec.get("xmax") is not None:
            fig.update_xaxes(range=[spec.get("xmin"), spec.get("xmax")])
        fig.update_xaxes(ticksuffix=suf, title=spec.get("xTitle"))
        if spec.get("xmax") == 100 and suf == "%":
            fig.update_xaxes(tickvals=[0, 25, 50, 75, 100], ticktext=["0%", "25%", "50%", "75%", "100%"])
        if spec.get("ref"):
            fig.add_vline(x=spec["ref"]["v"], line=dict(color=COL["orange"], dash="dash", width=1), annotation_text=spec["ref"]["label"], annotation_font_color=COL["orange"], annotation_position="top", annotation_yshift=8, annotation_yanchor="bottom")
        fig.update_layout(bargap=.3)
    elif t == "line":
        if spec["series"] and "pts" in spec["series"][0] and "cats" not in spec:
            import datetime as _dt
            for i, s in enumerate(spec["series"]):
                xs = [_dt.date(1970, 1, 1) + _dt.timedelta(days=int(p[0])) for p in s["pts"]]
                fig.add_trace(go.Scatter(x=xs, y=[p[1] for p in s["pts"]], name=s["name"], mode="lines", line=dict(color=col(s.get("color", PAL[i % 6])), width=2.2),
                                         hovertemplate="%{x|%b %Y}: %{y:.0f}<extra>" + s["name"] + "</extra>"))
            fig.update_yaxes(title=spec.get("yTitle"))
            fig.update_xaxes(type="date")
            return fig
        cats = [str(c) for c in spec["cats"]]
        if spec.get("endLabels"):
            for i, se in enumerate(spec["series"]):
                vs = se["vals"]
                if not vs or vs[-1] is None:
                    continue
                fig.add_annotation(x=cats[-1], y=vs[-1], text=se["name"], showarrow=False, xanchor="left", xshift=7,
                                   font=dict(size=10, color=col(se.get("color", PAL[i % 6]))))
            fig.update_layout(showlegend=False)
        if spec.get("avgline"):
            fig.add_hline(y=spec["avgline"]["v"], line=dict(color=COL["orange"], dash="dash", width=1.4),
                          annotation_text="avg %.1f" % spec["avgline"]["v"],
                          annotation_position="top right", annotation_font=dict(size=10, color=COL["orange"]))
        for i, s in enumerate(spec["series"]):
            show = spec.get("labels")
            fig.add_trace(go.Scatter(x=cats, y=s["vals"], name=s["name"], mode="lines+markers+text" if show else ("lines" if spec.get("markers") is False else "lines+markers"),
                                     line=dict(color=col(s.get("color", PAL[i % 6])), width=2.5), marker=dict(size=7), connectgaps=False,
                                     text=[f"{v:{fm}}" if v is not None else "" for v in s["vals"]] if show else None, textposition="top center", textfont=dict(size=10),
                                     hovertemplate="%{x}: %{y:" + fm + "}" + suf + "<extra>" + s["name"] + "</extra>"))
        if spec.get("yReverse"):
            fig.update_yaxes(autorange="reversed")
        _rg = _yrange([v for s in spec["series"] for v in s.get("vals", [])], spec, .08)
        if _rg:
            r0, r1 = _rg
            fig.update_yaxes(range=[r1, r0] if spec.get("yReverse") else [r0, r1])
        if spec.get("yTicks"):
            fig.update_yaxes(tickvals=spec["yTicks"])
        fig.update_yaxes(title=spec.get("yTitle"), ticksuffix=suf)
        fig.update_xaxes(type="date" if spec.get("xDate") else "category")
    elif t == "scatter":
        pts = spec["points"]
        groups = spec.get("groups") or [{"name": None, "color": spec.get("color", "teal")}]
        _xall = [p["x"] for p in pts]; _yall = [p["y"] for p in pts]
        _x0, _x1 = min(_xall), max(_xall); _y0, _y1 = min(_yall), max(_yall)
        _xr = (_x1 - _x0) or 1; _yr = (_y1 - _y0) or 1
        _seen, _kept = set(), []
        for _i in (spec.get("annotate") or []):
            _tm = re.sub(r"\s+\d{2}/\d{2}$", "", str(pts[_i].get("label") or ""))
            if _tm in _seen:
                continue
            if any((((pts[_i]["x"] - pts[_k]["x"]) / _xr) ** 2 + ((pts[_i]["y"] - pts[_k]["y"]) / _yr) ** 2) ** .5 < .09 for _k in _kept):
                continue
            _seen.add(_tm); _kept.append(_i)
        ann = set(_kept)
        xf, yf = FM.get(spec.get("xfmt", "d0"))[0], FM.get(spec.get("yfmt", "d0"))[0]
        for g in groups:
            idx = [i for i, p in enumerate(pts) if (g["name"] is None or p.get("group") == g["name"])]
            if not idx:
                continue
            _lab = bool(spec.get("labelAll"))
            show = [True] * len(idx)
            fig.add_trace(go.Scatter(x=[pts[i]["x"] for i in idx], y=[pts[i]["y"] for i in idx], mode="markers+text" if _lab else "markers", name=g["name"] or "", showlegend=g["name"] is not None,
                                     marker=dict(color=col(g["color"]), size=[max(5, min(26, (pts[i].get("r") or 5) * 1.3)) if spec.get("sizeBy") else 8 for i in idx], opacity=.85, line=dict(width=0)),
                                     text=[pts[i]["label"] for i in idx] if _lab else None, textposition="top center", cliponaxis=False, textfont=dict(size=10, color=COL["ink"]),
                                     customdata=[pts[i]["label"] + tiptext(pts[i].get("tip")) for i in idx], hovertemplate="%{customdata}<br>x: %{x:" + xf + "}  y: %{y:" + yf + "}<extra></extra>"))
        if not spec.get("labelAll"):
            for _i in sorted(ann):
                _pp = pts[_i]
                _short = re.sub(r"\s+\d{2}/\d{2}$", "", str(_pp.get("label") or ""))
                _t = (_pp["x"] - _x0) / _xr
                fig.add_annotation(x=_pp["x"], y=_pp["y"], text=_short, showarrow=False, yanchor="bottom", yshift=6,
                                   xanchor="left" if _t > .72 else "center", xshift=(4 if _t > .72 else 0),
                                   font=dict(size=10, color=COL["ink"]))
        xs = [p["x"] for p in pts]
        if spec.get("trend") and xs:
            tr = spec["trend"]; x0, x1 = min(xs), max(xs)
            fig.add_trace(go.Scatter(x=[x0, x1], y=[tr["m"] * x0 + tr["b"], tr["m"] * x1 + tr["b"]], mode="lines", line=dict(color=COL["muted"], dash="dash", width=1.5), showlegend=False, hoverinfo="skip"))
            if tr.get("r") is not None:
                fig.add_annotation(xref="paper", yref="paper", x=.01, y=.99, showarrow=False, xanchor="left", yanchor="top", text=f"r = {tr['r']:+.2f}, n = {tr.get('n', len(pts))}", font=dict(color=COL["muted"]))
        if spec.get("curve"):
            c = spec["curve"]
            fig.add_trace(go.Scatter(x=[p[0] for p in c["pts"]], y=[p[1] for p in c["pts"]], mode="lines", name=c.get("name"), line=dict(color=COL["orange"], width=2)))
        if spec.get("diag") and xs:
            lo = min(min(xs), min(p["y"] for p in pts)); hi = max(max(xs), max(p["y"] for p in pts))
            fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(color=COL["muted"], dash="dot", width=1), showlegend=False, hoverinfo="skip"))
        if spec.get("refX") is not None:
            fig.add_vline(x=spec["refX"], line=dict(color=COL["axis"], dash="dot", width=1))
        if spec.get("refY") is not None:
            fig.add_hline(y=spec["refY"], line=dict(color=COL["axis"], dash="dot", width=1))
        if spec.get("yReverse"):
            fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(title=spec.get("xTitle"), automargin=True); fig.update_yaxes(title=spec.get("yTitle"), automargin=True)
    elif t == "forest":
        rows = spec["rows"][::-1]
        fig.add_vline(x=0, line=dict(color=COL["muted"], dash="dot", width=1))
        fig.add_trace(go.Scatter(x=[r["r"] for r in rows], y=[r["label"] for r in rows], mode="markers+text",
                                 error_x=dict(type="data", symmetric=False, array=[r["hi"] - r["r"] for r in rows], arrayminus=[r["r"] - r["lo"] for r in rows], color=col("gold") if "gold" in COL else "#C9A227", thickness=2, width=5),
                                 marker=dict(size=10, color=["#2A8C9B" if r["r"] >= 0 else "#c23a3a" for r in rows]),
                                 text=[f'{r["r"]:+.2f}' for r in rows], textposition="top center", textfont=dict(size=10, color=COL["ink"]),
                                 customdata=[[r["lo"], r["hi"], r["n"]] for r in rows], showlegend=False,
                                 hovertemplate="%{y}<br>r = %{x:+.3f} (95%% CI %{customdata[0]:+.2f} to %{customdata[1]:+.2f}), n = %{customdata[2]}<extra></extra>"))
        fig.update_xaxes(range=[spec.get("xmin", -1), spec.get("xmax", 1) + .12], title="Pearson r (dot) with 95% confidence range")
        fig.update_yaxes(automargin=True)
    elif t == "heat":
        vals = spec["vals"]; rank = spec.get("rank")
        txt = spec.get("text") or [[(f"{v:{fm}}{suf}" if v is not None else "") for v in r] for r in vals]
        cs = [[0, "#2E9E5B"], [.5, "#C9A227"], [1, "#c23a3a"]] if rank else [[0, "#0B2B33"], [1, "#1F6B78"]]
        stops = [cs[0][1], cs[1][1], cs[2][1]] if len(cs) == 3 else [cs[0][1], cs[1][1]]
        if len(stops) == 2:
            stops = [stops[0], _mix(stops[0], stops[1], .5), stops[1]]
        fig.add_trace(go.Heatmap(z=vals, x=[str(c) for c in spec["cols"]], y=spec["rows"], text=txt, colorscale=cs, zmin=spec.get("min"), zmax=spec.get("max"),
                                 showscale=False, xgap=2, ygap=2, hovertemplate="%{y} · %{x}: %{text}<extra></extra>"))
        _flat = [v for r in vals for v in r if v is not None]
        lo_v = spec.get("min") if spec.get("min") is not None else (min(_flat) if _flat else 0)
        hi_v = spec.get("max") if spec.get("max") is not None else (max(_flat) if _flat else 1)
        rng = (hi_v - lo_v) or 1
        for ri, row in enumerate(vals):
            for ci, v in enumerate(row):
                if txt[ri][ci]:
                    fig.add_annotation(x=str(spec["cols"][ci]), y=spec["rows"][ri], text=txt[ri][ci], showarrow=False,
                                       font=dict(size=11, color=(_celltxt(_scale3((v - lo_v) / rng, stops)) if rank else "#EAF4F5")))
        fig.update_yaxes(autorange="reversed", automargin=True, title=spec.get("yTitle")); fig.update_xaxes(side="top", title=spec.get("xTitle"))
    return base_layout(fig, h)


def draw(spec, h=None):
    if not spec:
        st.info("Not enough data in this scope")
        return
    ht = "stretch" if h is None else "content"
    if spec["type"] == "panels":
        cols = st.columns(spec.get("weights") or [1] * len(spec["panels"]))
        for c, sp in zip(cols, spec["panels"]):
            with c:
                if sp.get("title"):
                    st.markdown(f'<div class="pfoot" style="text-transform:uppercase;letter-spacing:.08em">{sp["title"]}</div>', unsafe_allow_html=True)
                st.plotly_chart(build(sp, h), width="stretch", height=ht, key=nk("pc"), config={"displaylogo": False, "displayModeBar": False})
        return
    st.plotly_chart(build(spec, h), width="stretch", height=ht, key=nk("pc"), config={"displaylogo": False, "displayModeBar": False})


@st.dialog("Question map", width="large")
def qmap():
    st.dataframe(pd.DataFrame(D["lab"]["where"]), hide_index=True, width="stretch")


@st.dialog("Expanded view", width="large")
def expand(title, small, spec):
    st.markdown(f'<div class="ptitle">{title}<small>{small or ""}</small></div>', unsafe_allow_html=True)
    draw(spec, 600)


KIND = {"hbar": "h", "vbar": "v", "line": "l", "scatter": "s", "heat": "m", "forest": "s", "panels": "v"}


def panel(title, small=None, spec=None, h=None, foot=None, body=None, fit=False):
    """A card with a title, an Expand button and the chart (or any content through body()). It stretches to the free height of the screen."""
    with st.container(border=True, key=nk("card_fit_" if fit else "card_")):
        a, b = st.columns([3.3, 1], vertical_alignment="center")
        a.markdown(f'<div class="ptitle">{title}<small>{small or ""}</small></div>', unsafe_allow_html=True)
        if spec is not None and spec.get("type") != "custom" and b.button("↗ Expand", key=nk("x_"), help="Expand chart"):
            expand(title, small, spec)
        if (spec or {}).get("stacked") and spec.get("series"):
            st.markdown('<div class="pleg">' + "".join(f'<span><i style="background:{COL.get(x.get("color"), x.get("color"))}"></i>{x["name"]}</span>' for x in spec["series"]) + "</div>", unsafe_allow_html=True)
        with st.container(key=nk("fill" + KIND.get((spec or {}).get("type", ""), "x") + "_")):
            if body:
                body()
            else:
                draw(spec, h if spec.get("type") == "panels" else None)
        if foot:
            st.markdown(f'<div class="pfoot">{foot}</div>', unsafe_allow_html=True)


def kpis(items):
    cells = "".join(f'<div class="kpi"><b class="cu">{v}</b><span>{l}</span></div>' for l, v in items)
    st.markdown(f'<div class="kpis">{cells}</div>', unsafe_allow_html=True)


def show_table(df, height=None, badges=None, widths=None, fixed=None):
    cfg = {c: st.column_config.Column(c, width=w) for c, w in (widths or {}).items()}
    if badges and badges in df.columns:
        df = df.copy()
        df.insert(0, " ", df[badges].map(badge))
        cfg[" "] = st.column_config.ImageColumn(" ", width="small")
    st.dataframe(df, hide_index=True, width="stretch", height=(fixed or "stretch"), column_config=cfg)


def sub_tabs(names, key):
    return st.radio("tab", names, key="sub_" + key, horizontal=True, label_visibility="collapsed")


def recon_note():
    """A3: match goals = player-table goals + own goals + unexplained (all numbers computed from the payload)."""
    g = D["extra"]["goal_split"][SCOPE]
    un = g["match"] - g["own"] - g["players_table"]
    txt = f'Goal reconciliation ({scope_name}): {g["match"]:,} match goals = {g["players_table"]:,} player-table goals + {g["own"]:,} own goals + {un} unexplained.'
    if un:
        tr = rows("teams/rows"); pr = rows("players/rows")
        tr = tr if multi else tr[tr.season == SCOPE]
        pr = pr if multi else pr[pr.season == SCOPE]
        pg = pr.groupby(["season", "team"]).goals.sum().rename("pg").reset_index()
        m = tr.merge(pg, on=["season", "team"], how="left")
        bad = m[m.goals_stat != m.pg]
        txt += f' Credited to scorers {g["credited"]:,} vs player table {g["players_table"]:,}.'
        if len(bad):
            txt += " Gap found in: " + "; ".join(f"{r.team} {sh(r.season)} (team stats {int(r.goals_stat)}, players {int(r.pg)})" for r in bad.itertuples()) + "."
    return txt


def team_rows():
    r = rows("teams/rows")
    return r if multi else r[r.season == SCOPE]


def player_agg():
    return rows("players/agg/" + SCOPE)


def farthest(pts, k):
    n = len(pts)
    if not n:
        return []
    mx = sum(p["x"] for p in pts) / n
    my = sum(p["y"] for p in pts) / n
    sx = (sum((p["x"] - mx) ** 2 for p in pts) / max(1, n - 1)) ** .5 or 1
    sy = (sum((p["y"] - my) ** 2 for p in pts) / max(1, n - 1)) ** .5 or 1
    sc = sorted(((((p["x"] - mx) / sx) ** 2 + ((p["y"] - my) / sy) ** 2, i) for i, p in enumerate(pts)), reverse=True)
    return [i for _, i in sc[:k]]


def pearson(xs, ys):
    n = len(xs)
    if n < 4:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if not sxx or not syy:
        return None
    return {"r": sxy / (sxx * syy) ** .5, "n": n, "m": sxy / sxx, "b": my - sxy / sxx * mx}



PH = [("haaland", "Erling Haaland", "pl", 14), ("salah", "Mohamed Salah", "pl", 40), ("watkins", "Ollie Watkins", "pl", 66),
      ("isak", "Alexander Isak", "pr", 14), ("son", "Son Heung-min", "pr", 40), ("bowen", "Jarrod Bowen", "pr", 66)]
FIGS = {"all": "".join(f'<div class="ph {side}" style="top:{top}%;animation-delay:{n * .4}s"><img src="data:image/jpeg;base64,{b64(ROOT / "assets" / "players" / (k + ".jpg"))}" alt="{nm}"><span>{nm}</span></div>' for n, (k, nm, side, top) in enumerate(PH))}
# ================================================================== START
if page == "Start":
    k = D["overview"]["kpis"]["all"]
    st.markdown(f"""<div class="cover">
<img class="mark" alt="Pitchside" src="data:image/png;base64,{logo}">
<div class="eyebrow">Five seasons · 2021-22 to 2025-26 · 27 clubs</div>
<div class="sub">Five seasons of the Premier League,</div><h1>Premier League Analysis</h1>
<div class="team"><small>PROJECT TEAM</small><div>Nabil Sadek · Abdelmasih Magdy · Mohamed Ahmed · Ali Ahmed</div></div><div style="height:4.5rem"></div>{FIGS["all"]}</div>""", unsafe_allow_html=True)
    with st.container(key="enter"):
        st.button("Enter dashboard →", on_click=lambda: st.session_state.update(page="Overview"))
    st.markdown(f'<div class="coverfoot">{k["matches"]:,} matches · {k["goals"]:,} goals · 27 clubs · 2,820 player-seasons · Pitchside Premier League dataset · player photos: Wikimedia Commons (CC BY-SA)</div>', unsafe_allow_html=True)

# ================================================================== OVERVIEW
elif page == "Overview":
    k = D["overview"]["kpis"][SCOPE]
    o = D["overview"]
    hd = D["extra"]["ha_diff"][SCOPE]
    hl = None if multi else SEASONS.index(SCOPE)
    tov = sub_tabs(["Summary", "Trends", "Points race"], "overview")
    if tov == "Summary":
        kpis([("Matches", n0(k["matches"])), ("Goals (match total)", n0(k["goals"])), ("Goals per match", n2(k["gpm"])), ("Home wins (% of all matches)", f'{k["home"]:.0f}%'),
              ("Yellow cards / match", n2(k["yellow"])), ("Red cards / match", n2(k["red"])), ("Home − away goals (5-season total)" if multi else "Home − away goals (season total)", ("+" if hd > 0 else "") + n0(hd))])
        a, b, c = st.columns([.9, .9, 1.5])
        with a:
            _c, _v, _ = a5(SHORT, [r["v"] for r in o["goals"]])
            panel("Goals per match", "by season", {"type": "vbar", "cats": _c, "fmt": "d2", "ymin": 0, "hl": hl, "colors": (["teal"] * 5 + ["tealL"]) if len(_c) > 5 else None, "series": [{"name": "Goals per match", "color": "teal", "vals": _v}]}, 300, foot=recon_note())
        with b:
            hrows = [{"label": sh(r["season"]), "vals": [r["H"], r["D"], r["A"]]} for r in o["hda"]]
            if multi and len(o["hda"]) > 1:
                _a = [sum(r[k] for r in o["hda"]) / len(o["hda"]) for k in ("H", "D", "A")]
                _a = [round(_a[0]), round(_a[1])]
                _a.append(100 - _a[0] - _a[1])
                hrows.append({"label": "All 5 seasons", "vals": _a, "divider": True})
            panel("Home / Draw / Away", "share of matches", {"type": "hbar", "stacked": True, "inside": True, "fmt": "pct0", "xmax": 100, "series": [{"name": "Home win", "color": "teal"}, {"name": "Draw", "color": "grey"}, {"name": "Away win", "color": "away"}],
                                                           "rows": hrows}, 300)
        with c:
            def champs():
                df = pd.DataFrame(o["champions"])
                df["Season"] = df.season.map(sh)
                df["Champion (pts)"] = df.champion + " (" + df.pts.astype(str) + ")"
                df["Runner-up (pts)"] = df.runner + " (" + df.runner_pts.astype(str) + ")"
                df["Relegated"] = df.relegated.map(", ".join)
                df = df.rename(columns={"Champion (pts)": "Champion", "Runner-up (pts)": "Runner-up"})
                hdr = "".join(f"<th>{c}</th>" for c in ["Season", "Champion", "Runner-up", "Relegated"])
                body_rows = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in df[["Season", "Champion", "Runner-up", "Relegated"]].itertuples(index=False))
                st.markdown(f'<table class="champs"><tr>{hdr}</tr>{body_rows}</table>', unsafe_allow_html=True)
            panel("Season champions", "and relegated teams", body=champs, fit=True)
    elif tov == "Trends":
        a, b, c = st.columns(3)
        with a:
            panel("Share of goals by half", None, {"type": "vbar", "cats": SHORT, "fmt": "pct0", "hl": hl, "ymin": 0, "series": [{"name": "First half", "color": "teal", "vals": [r["first"] for r in o["halves"]]}, {"name": "Second half", "color": "orange", "vals": [r["second"] for r in o["halves"]]}]}, 300)
        with b:
            panel("Competitive balance", "points", {"type": "line", "cats": SHORT, "fmt": "d1", "labels": True, "ymin": 0, "series": [{"name": "Top 4 vs rest (avg points gap)", "color": "orange", "vals": [r["gap"] for r in o["parity"]]}, {"name": "Std. dev. of points", "color": "teal", "vals": [r["std"] for r in o["parity"]]}]}, 300)
        with c:
            top = player_agg()
            top = top[top.pos_group != "GK"].sort_values("goals", ascending=False).head(8)
            panel("Top scorers", scope_name + " · player goals", {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Open-play goals (non-penalty)", "color": "teal"}, {"name": "Penalties", "color": "orange"}],
                                                                  "rows": [{"label": r.label, "vals": [r.npg, r.pk], "text": str(r.goals), "tip": [["Team", r.team], ["Minutes", n0(r.minutes)]]} for r in top.itertuples()]}, 330)
    else:
        # animated season play (Plotly frames + Play button + season slider)
        tr = rows("teams/rows")
        pmax = float(tr.pts.max()) * 1.1

        def season_df(s):
            return tr[tr.season == s].sort_values("pts", ascending=False).head(12).iloc[::-1]

        def bar(s):
            d = season_df(s)
            return go.Bar(x=d.pts, y=d.team, orientation="h", marker_color=COL["orange"], text=d.pts, textposition="outside", cliponaxis=False)

        figp = go.Figure(data=[bar(SEASONS[0])], frames=[go.Frame(name=sh(s), data=[bar(s)]) for s in SEASONS])
        base_layout(figp, None)
        figp.update_layout(margin=dict(l=8, r=12, t=50, b=60), xaxis=dict(range=[0, pmax]),
                           updatemenus=[dict(type="buttons", showactive=False, x=0, y=1.13, xanchor="left", direction="left",
                                             buttons=[dict(label="▶ Play seasons", method="animate", args=[None, dict(frame=dict(duration=1200, redraw=True), transition=dict(duration=700, easing="cubic-in-out"), fromcurrent=True)]),
                                                      dict(label="❚❚ Pause", method="animate", args=[[None], dict(frame=dict(duration=0), mode="immediate")])])],
                           sliders=[dict(active=0, x=0.05, len=0.9, y=-0.02, currentvalue=dict(prefix="Season ", font=dict(color=COL["ink"])), font=dict(color=COL["muted"]),
                                         steps=[dict(label=sh(s), method="animate", args=[[sh(s)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=500))]) for s in SEASONS])])
        panel("Points race", "top 12 clubs each season, press Play", {"type": "custom"}, body=lambda: st.plotly_chart(figp, width="stretch", height="stretch", key=nk("race"), config={"displaylogo": False, "displayModeBar": False}))


# ================================================================== TEAMS
elif page == "Teams":
    t = sub_tabs(["Table", "Attack", "Attack scatter", "Defense", "Defense scatter", "Team profile"], "teams")
    A = rows("teams/agg/" + SCOPE)

    def team_scatter(xk, yk, xT, yT, tk, title, small=None):
        rs = team_rows()
        pts = [{"x": r[xk], "y": r[yk], "label": r["team"], "group": ZN.get(r.get("zone") or "", "Mid-table"), "tip": [["Position", r["rank"]], ["Season", sh(r["season"])]]} for _, r in rs.iterrows()]
        _far = farthest(pts, 3 if multi else 6)
        if multi:
            _seen, _keep = set(), []
            for _i in _far:
                _l = pts[_i]["label"]
                if _l not in _seen:
                    _seen.add(_l); _keep.append(_i)
            _far = _keep
        sp = {"type": "scatter", "points": pts, "xTitle": xT, "yTitle": yT, "trend": D["teams"]["trend"][SCOPE][tk], "color": "teal", "annotate": _far}
        sp["groups"] = [{"name": ZN[z], "color": ZC[z]} for z in ZN]
        panel(title, small, sp, 330, foot="Correlation, not causation. Team-seasons of the same club are not independent.")

    def rank_bars(key, title, small=None, asc=False, fmt="d2"):
        a = A[A.ok == 1].sort_values(key, ascending=asc).head(10)
        sp = {"type": "hbar", "fmt": fmt, "rows": [{"label": r.team + (f" ({r.n})" if multi else ""), "v": getattr(r, key), "color": "teal" if i == 0 else "tealL", "tip": [["Seasons", r.n], ["Points", r.pts], ["Goals for / against", f"{r.gf} / {r.ga}"]]} for i, r in enumerate(a.itertuples())]}
        panel(title, small or ("(seasons played) · teams with 3+ seasons" if multi else None), sp, 330)

    if t == "Table":
        rs = team_rows()
        if not multi:
            rs = rs.sort_values("rank")
            v = sub_tabs(["Points", "Attack vs defence"], "tpts")
            a, b = st.columns([1.35, 1.6])
            with a:
                def lt():
                    df = rs[["rank", "team", "mp", "w", "d", "l", "gf", "ga", "gd", "pts", "zone"]].copy()
                    df.columns = ["Pos", "Team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts", "Zone"]
                    show_table(df, 740, badges="Team", fixed=430)
                panel("League table", scope_name, body=lt)
            with b:
                if v == "Points":
                    panel("Points", "colour = outcome", {"type": "hbar", "fmt": "d0", "legend": [{"name": ZN[z], "color": ZC[z]} for z in ZN],
                                                        "rows": [{"label": r.team, "v": r.pts, "color": ZC[r.zone], "tip": [["Position", r.rank], ["Outcome", re.sub(r"\s+\d$", "", r.notes) if r.notes else ZN[r.zone]]]} for r in rs.itertuples()]}, 440, foot="Qualification route is not always league position.")
                else:
                    pts = [{"x": r.gf_pm, "y": r.ga_pm, "label": r.team, "group": ZN[r.zone], "tip": [["Position", r.rank], ["Points", r.pts]]} for r in rs.itertuples()]
                    mx = sum(p["x"] for p in pts) / len(pts)
                    my = sum(p["y"] for p in pts) / len(pts)
                    panel("Attack vs defence", "upper right = best", {"type": "scatter", "points": pts, "labelAll": True, "yReverse": True, "refX": mx, "refY": my, "xTitle": "Goals scored per match", "yTitle": "Goals conceded per match",
                                                                    "groups": [{"name": ZN[z], "color": ZC[z]} for z in dict.fromkeys(rs.zone)]}, 440)
        else:
            nseas = rs.groupby("team").season.nunique()
            avg = rs.groupby("team")["rank"].mean()
            order = sorted(avg.index, key=lambda tm: (nseas[tm] < 3, avg[tm]))

            def rk(tm, s):
                x = rs[(rs.team == tm) & (rs.season == s)]
                return None if x.empty else int(x["rank"].iloc[0])

            def pt_(tm, s):
                x = rs[(rs.team == tm) & (rs.season == s)]
                return None if x.empty else int(x.pts.iloc[0])
            v = sub_tabs(["Points per season", "Five-season totals"], "ttot")
            a, b = st.columns([1, 1.25])
            with a:
                panel("League position by season", "(seasons played) · 3+ seasons first, then by average position", {"type": "heat", "rank": True, "min": 1, "max": 20, "fmt": "d0", "rows": [f"{tm} ({nseas[tm]})" for tm in order], "cols": SHORT, "vals": [[rk(tm, s) for s in SEASONS] for tm in order]}, 800)
            with b:
                top6 = A.sort_values("pts", ascending=False).head(6)
                if v == "Points per season":
                    panel("Points per season", "top 6 by total points", {"type": "line", "cats": SHORT, "fmt": "d0", "ymin": 0, "endLabels": True, "series": [{"name": r.team, "color": ["teal", "tealL", "sky", "grey", "green", "muted"][i], "vals": [pt_(r.team, s) for s in SEASONS]} for i, r in enumerate(top6.itertuples())]}, 330)
                else:
                    def tot():
                        df = A.assign(_few=A.n < 3).sort_values(["_few", "pts"], ascending=[True, False])[["team", "n", "pts", "gf", "ga", "gd", "best", "worst"]]
                        df.columns = ["Team", "Seasons", "Points", "GF", "GA", "GD", "Best", "Worst"]
                        show_table(df, 380, badges="Team")
                    panel("Five-season totals", "3+ seasons first (by total points), then clubs with fewer seasons", body=tot)
    elif t == "Attack":
        a, b = st.columns(2)
        with a:
            rank_bars("gf_pm", "Goals scored per match")
        with b:
            rank_bars("conv", "Goals per shot", "conversion", fmt="d3")
    elif t == "Attack scatter":
        a, b = st.columns(2)
        with a:
            team_scatter("poss", "pts", "Possession %", "Points", "poss_pts", "Possession vs points")
        with b:
            team_scatter("shots", "gf", "Shots in the season", "Goals scored", "shots_gf", "Shots vs goals")
    elif t == "Defense":
        a, b = st.columns(2)
        with a:
            rank_bars("ga_pm", "Goals conceded per match", "lower is better", asc=True)
        with b:
            rank_bars("cs_pct", "Clean sheets", "% of matches", fmt="pct0")
    elif t == "Defense scatter":
        a, b = st.columns(2)
        with a:
            team_scatter("opp_shots", "ga", "Shots faced in the season", "Goals conceded", "oppshots_ga", "Shots faced vs goals conceded")
        with b:
            team_scatter("ga", "pts", "Goals conceded", "Points", "ga_pts", "Defence vs points")
    else:
        tc1, tc2 = st.columns([8, 1], vertical_alignment="bottom")
        team = tc1.selectbox("Team", TEAMS, index=TEAMS.index("Liverpool"), key="sel_team")
        tt = rows("teams/rows")
        tt = tt[tt.team == team].sort_values("season_id")
        sc = tt if multi else tt[tt.season == SCOPE]
        note = ""
        if sc.empty:
            sc = tt
            note = f"{team} was not in the league in {SCOPE}. KPIs show all its seasons."
        bd = badge(team)
        if bd:
            tc2.markdown(f'<img src="{bd}" height="44" style="display:block;margin-left:auto">', unsafe_allow_html=True)
        kpis([("Seasons in league", f"{len(tt)} of {len(SEASONS)}"), ("Best finish", n0(sc["rank"].min())), ("Points", n0(sc.pts.sum())), ("Goals for", n0(sc.gf.sum())), ("Goals against", n0(sc.ga.sum())),
              ("Home / away pts", f"{n0(sc.home_pts.sum())} / {n0(sc.away_pts.sum())}")])

        def gv(s, k):
            x = tt[tt.season == s]
            return float(x[k].iloc[0]) if len(x) else None
        v = sub_tabs(["Charts", "Season table"], "tprof")
        if v == "Charts":
            a, b, c = st.columns(3)
            with a:
                panel(f"{team}: league position", "all seasons", {"type": "line", "cats": SHORT, "fmt": "d0", "yReverse": True, "ymin": .5, "ymax": 20.5, "yTicks": [1, 5, 10, 15, 20], "labels": True, "series": [{"name": "League position", "color": "teal", "vals": [gv(s, "rank") for s in SEASONS]}], "avgline": ({"v": sum([gv(s, "rank") for s in SEASONS if gv(s, "rank") is not None]) / len([1 for s in SEASONS if gv(s, "rank") is not None]), "label": "5-season average"} if multi and len([1 for s in SEASONS if gv(s, "rank") is not None]) > 1 else None)}, 245)
            with b:
                panel("Home vs away points", None, {"type": "vbar", "cats": a5(SHORT, [0]*5)[0], "fmt": "d0", "series": [{"name": "Home points", "color": "teal", "vals": a5(SHORT, [gv(s, "home_pts") for s in SEASONS])[1]}, {"name": "Away points", "color": "away", "vals": a5(SHORT, [gv(s, "away_pts") for s in SEASONS])[1]}]}, 245)
            with c:
                panel("Goals scored / conceded", None, {"type": "vbar", "cats": a5(SHORT, [0]*5)[0], "fmt": "d0", "series": [{"name": "Scored", "color": "teal", "vals": a5(SHORT, [gv(s, "gf") for s in SEASONS])[1]}, {"name": "Conceded", "color": "red", "vals": a5(SHORT, [gv(s, "ga") for s in SEASONS])[1]}]}, 245)
        else:
                def sbs():
                    df = tt[["season", "rank", "pts", "w", "d", "l", "gf", "ga", "scorer", "scorer_goals", "zone"]].copy()
                    df["season"] = df.season.map(sh)
                    df.columns = ["Season", "Pos", "Pts", "W", "D", "L", "GF", "GA", "Top scorer", "Goals", "Zone"]
                    show_table(df, 250)
                panel("Season by season", note or None, body=sbs)

# ================================================================== PLAYERS
elif page == "Players":
    t = sub_tabs(["Leaderboards", "Player profile", "Age & Minutes", "Consistency (5 seasons)"], "players")
    posleg = [{"name": "Forward", "color": POSC["FW"]}, {"name": "Midfielder", "color": POSC["MF"]}, {"name": "Defender", "color": POSC["DF"]}, {"name": "Goalkeeper", "color": POSC["GK"]}]
    if t == "Leaderboards":
        f1, f2, f3 = st.columns([2, 1.3, 1.6])
        pos = f1.multiselect("Position", ["FW", "MF", "DF"], default=["FW", "MF", "DF"], format_func=POSN.get, key="pf_pos") or ["FW", "MF", "DF"]
        N = f2.slider("Top N", 5, 20, 10, key="pf_n")
        mm = f3.slider("Min. minutes (per 90)", 0, 2500, 900 if multi else 450, 50, key="pf_mm_" + SCOPE)
        A = player_agg()
        A = A[(A.pos_group != "GK") & A.pos_group.isin(pos)]
        info = lambda r: [["Team", r.team], ["Position", POSN[r.pos_group]], ["Minutes", n0(r.minutes)], ["Matches", r.mp]]
        ga = A.sort_values(["ga", "minutes"], ascending=[False, True]).head(N)
        p90 = A[A.minutes >= mm].sort_values("ga_90", ascending=False).head(N)
        gl = A.sort_values("goals", ascending=False).head(N)
        P_ = A[A.minutes >= 450]
        pts = [{"x": r.minutes, "y": r.ga, "label": r.label, "group": POSN[r.pos_group], "tip": [["Goals", r.goals], ["Assists", r.assists]]} for r in P_.itertuples()]
        a, b, c = st.columns(3)
        with a:
            panel("Goals + assists", ("all seasons" if multi else scope_name) + " · player goals", {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Goals", "color": "teal"}, {"name": "Assists", "color": "sky"}],
                  "rows": [{"label": r.label, "vals": [r.goals, r.assists], "text": f"{r.ga} ({r.goals}+{r.assists})", "tip": info(r)} for r in ga.itertuples()]}, 620, foot=recon_note())
        with b:
            panel("Goals + assists per 90", f"min. {n0(mm)} minutes", {"type": "hbar", "fmt": "d2", "legend": posleg,
                  "rows": [{"label": r.label, "v": r.ga_90, "color": POSC[r.pos_group], "tip": info(r) + [["Goals + assists", r.ga]]} for r in p90.itertuples()]}, 620)
        with c:
            panel("Top scorers: penalties", "open-play goals vs penalties", {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Open-play goals (non-penalty)", "color": "teal"}, {"name": "Penalties", "color": "orange"}],
                  "rows": [{"label": r.label, "vals": [r.npg, r.pk], "text": str(r.goals), "tip": info(r)} for r in gl.itertuples()]}, 300)
    elif t == "Player profile":
        items = D["players"]["search"]
        names = {i[0]: i[1] for i in items}
        pid = st.selectbox("Player (type to search)", [i[0] for i in items], format_func=lambda i: names[i], key="sel_player")
        allr = rows("players/rows")
        allr = allr[allr.player_id == pid].copy()
        allr["o"] = allr.season.map(SEASONS.index)
        allr = allr.sort_values("o")
        sc = allr if multi else allr[allr.season == SCOPE]
        note = ""
        if sc.empty:
            sc = allr
            note = "Did not play in this season: KPIs show all seasons."
        mins = sc.minutes.sum()
        kpis([("Team(s)", ", ".join(dict.fromkeys(sc.team))), ("Position", sc.position.iloc[-1]), ("Matches", n0(sc.mp.sum())), ("Minutes", n0(mins)), ("Goals", n0(sc.goals.sum())), ("Assists", n0(sc.assists.sum())),
              ("G+A per 90", n2(sc.ga.sum() / mins * 90) if mins else "–")])
        val = lambda s, k: float(allr[allr.season == s][k].sum())
        v = sub_tabs(["Seasons", "Percentile & table"], "pprof")
        a, b = st.columns(2)
        if v == "Seasons":
            with a:
                panel("Goals and assists by season", names[pid], {"type": "vbar", "cats": SHORT, "fmt": "d0", "series": [{"name": "Goals", "color": "teal", "vals": [val(s, "goals") for s in SEASONS]}, {"name": "Assists", "color": "sky", "vals": [val(s, "assists") for s in SEASONS]}]}, 300)
            with b:
                _mc, _mv, _ = a5(SHORT, [val(s, "minutes") for s in SEASONS])
                panel("Minutes by season", None, {"type": "vbar", "cats": _mc, "fmt": "d0", "ymin": 0, "hl": None if multi else SEASONS.index(SCOPE), "colors": (["teal"] * 5 + ["tealL"]) if len(_mc) > 5 else None, "series": [{"name": "Minutes", "color": "teal", "vals": _mv}]}, 300)
        else:
            with a:
                pc = D["players"]["pct"].get(str(pid), {}).get(SCOPE)
                L5 = ["Goals / 90", "Assists / 90", "Shots / 90", "SoT / 90", "Minutes"]
                panel("Percentile vs same position", f"{pc[1]} {POSN[pc[0]]}s · {scope_name}" if pc else scope_name,
                      {"type": "hbar", "fmt": "d0", "xmax": 100, "xmin": 0, "rows": [{"label": l, "v": pc[2 + i], "color": "teal"} for i, l in enumerate(L5)]} if pc else None, 300)
            with b:
                def pt():
                    df = allr[["season", "team", "position", "age", "mp", "minutes", "goals", "assists", "ga", "pk", "shots", "sot", "yellow", "red"]].copy()
                    df["season"] = df.season.map(sh)
                    df.columns = ["Season", "Team", "Pos", "Age", "MP", "Min", "Goals", "Ast", "G+A", "Pens", "Shots", "SoT", "YC", "RC"]
                    show_table(df, 250, badges="Team")
                panel("Season by season", note or None, body=pt)
    elif t == "Age & Minutes":
        age = _labfix(D["lab"]["res"]["SQ9 / IQ7"][SCOPE]["spec"])
        part = D["players"]["part"][SCOPE]
        A = player_agg()
        A = A[(A.pos_group != "GK") & (A.minutes >= 450)]
        pts = [{"x": r.minutes, "y": r.ga, "label": r.label, "group": POSN[r.pos_group], "tip": [["Goals", r.goals], ["Assists", r.assists]]} for r in A.itertuples()]
        v = sub_tabs(["Age curve", "Minutes vs output"], "age")
        a, b = st.columns([1.3, 1])
        if v == "Age curve":
            with a:
                panel("Age curve", "outfield players, 900+ minutes", age, 330)
            with b:
                panel("Average minutes by age group", "per player-season", {"type": "vbar", "cats": [p["grp"] for p in part], "fmt": "d0", "ymin": 0, "series": [{"name": "Average minutes", "color": "teal", "vals": [p["minutes"] for p in part]}], "tips": [[["Player-seasons", p["n"]]] for p in part]}, 330)
        else:
            with a:
                panel("Minutes vs output", "450+ minutes", {"type": "scatter", "points": pts, "xTitle": "Minutes played", "yTitle": "Goals + assists", "trend": pearson([p["x"] for p in pts], [p["y"] for p in pts]), "groups": posleg, "annotate": farthest(pts, 5)}, 330)
            with b:
                def cr():
                    df = pd.DataFrame(D["players"]["corr"][SCOPE])
                    df["rho"] = df.rho.round(2)
                    df.columns = ["Pair", "n", "rho", "p"]
                    show_table(df, 120)
                panel("Minutes and output", "Spearman, player-seasons", body=cr, foot="More minutes means more chances, so the first row is expected to be strong. The second row asks whether regulars are also better per 90.")
    else:
        c = D["players"]["cons"]
        a, b = st.columns([1, 1.15])
        with a:
            panel("Goals + assists per 90, by season", "top 18 players with 3+ seasons", {"type": "heat", "rows": c["heat"]["rows"], "cols": [sh(x) for x in c["heat"]["cols"]], "vals": c["heat"]["vals"], "fmt": "d2", "min": 0}, 640)
        with b:
            panel("Most consistent attackers", "900+ min in 3+ seasons · avg 0.25+ G+A per 90 · lower cv = steadier", body=lambda: show_table(tbl(c["table"]), 580),
                  foot=None if multi else "This tab always uses all five seasons, because consistency needs several seasons.")

# ================================================================== COMPARE
elif page == "Compare":
    t = sub_tabs(["Teams", "Players"], "compare")
    CC = ["teal", "tealL", "sky", "grey", "green", "muted"]
    if t == "Teams":
        ag = rows("teams/agg/all").sort_values("pts", ascending=False)
        sel = st.multiselect("Teams (2 to 4)", TEAMS, default=ag.team.head(2).tolist(), max_selections=4, key="cmp_teams")
        if len(sel) < 2:
            st.info("Pick at least two teams.")
            st.stop()
        tr = rows("teams/rows")
        trs = tr if multi else tr[tr.season == SCOPE]

        def stats(tm):
            r = trs[trs.team == tm]
            if r.empty:
                return None
            return dict(mp=r.mp.sum(), w=r.w.sum(), d=r.d.sum(), l=r.l.sum(), gf=r.gf.sum(), ga=r.ga.sum(), gd=r.gd.sum(), pts=r.pts.sum(), best=r["rank"].min(), titles=int((r["rank"] == 1).sum()), n=len(r))
        S = {tm: stats(tm) for tm in sel}
        M = [("Matches played", "mp", None), ("Wins", "w", "hi"), ("Draws", "d", None), ("Losses", "l", "lo"), ("Goals scored", "gf", "hi"), ("Goals conceded", "ga", "lo"), ("Goal difference", "gd", "hi"),
             ("Points (official)", "pts", "hi"), ("Best league finish", "best", "lo"), ("League titles", "titles", "hi"), ("Seasons in league", "n", None)]
        df = pd.DataFrame({"Metric": [m[0] for m in M], **{tm: [(S[tm][m[1]] if S[tm] else None) for m in M] for tm in sel}})

        def sty(row):
            m = next(x for x in M if x[0] == row["Metric"])
            vals = [row[tm] for tm in sel if row[tm] is not None and not pd.isna(row[tm])]
            out = [""]
            for tm in sel:
                v = row[tm]
                best = m[2] and len(set(vals)) > 1 and v == (max(vals) if m[2] == "hi" else min(vals))
                out.append("background-color:#2E9E5B55;font-weight:700" if best else "")
            return out

        def ct():
            fmtv = lambda v: "–" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{int(v):,}"
            th = "".join(f'<th>{(f"<img src={chr(34)}{badge(tm)}{chr(34)} height={chr(34)}26{chr(34)} alt={chr(34)}{tm}{chr(34)}><br>") if badge(tm) else ""}{tm}</th>' for tm in sel)
            body = ""
            for m in M:
                vals = [df.loc[df.Metric == m[0], tm].iloc[0] for tm in sel]
                nums = [v for v in vals if v is not None and not pd.isna(v)]
                tds = ""
                for v in vals:
                    best = m[2] and len(set(nums)) > 1 and v is not None and not pd.isna(v) and v == (max(nums) if m[2] == "hi" else min(nums))
                    tds += f'<td class="{"best" if best else ""}">{fmtv(v)}</td>'
                body += f"<tr><td class='mt'>{m[0]}</td>{tds}</tr>"
            st.markdown(f'<div class="tscroll"><table class="cmp"><tr><th>Metric</th>{th}</tr>{body}</table></div>', unsafe_allow_html=True)
        v = sub_tabs(["Results", "Points per season", "Head-to-head"], "cmpt")
        a, b = st.columns([1.05, 1])
        with a:
            panel("Team comparison", scope_name, body=ct, foot="Points are the official table points (after deductions). Green = best value in the row.")
        with b:
            present = [tm for tm in sel if S[tm]]
            if v == "Results":
                panel("Results", "wins / draws / losses · " + scope_name, {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Wins", "color": "teal"}, {"name": "Draws", "color": "grey"}, {"name": "Losses", "color": "red"}],
                      "rows": [{"label": tm, "vals": [int(S[tm]["w"]), int(S[tm]["d"]), int(S[tm]["l"])], "text": f'{int(S[tm]["pts"])} pts'} for tm in present]} if present else None, 230)
            elif v == "Points per season":
                def pp(tm, s):
                    x = tr[(tr.team == tm) & (tr.season == s)]
                    return None if x.empty else int(x.pts.iloc[0])
                panel("Points per season", "all five seasons", {"type": "line", "cats": SHORT, "fmt": "d0", "ymin": 0, "series": [{"name": tm, "color": CC[i], "vals": [pp(tm, s) for s in SEASONS]} for i, tm in enumerate(sel)]}, 260)
            else:
                hh = []
                for i in range(len(sel)):
                    for j in range(i + 1, len(sel)):
                        a_, b_ = sel[i], sel[j]
                        sw = a_ > b_
                        e = D["extra"]["h2h"].get((b_ + "|" + a_) if sw else (a_ + "|" + b_))
                        v = e and e.get(SCOPE)
                        if v:
                            r = dict(meet=v[0], wa=v[3], d=v[2], wb=v[1], ga=v[5], gb=v[4]) if sw else dict(meet=v[0], wa=v[1], d=v[2], wb=v[3], ga=v[4], gb=v[5])
                            hh.append((a_, b_, r))
                panel("Head-to-head", f"{sum(x[2]['meet'] for x in hh)} meetings · {scope_name}" if hh else scope_name,
                      {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "First team wins", "color": "teal"}, {"name": "Draws", "color": "grey"}, {"name": "Second team wins", "color": "away"}],
                       "rows": [{"label": f"{a_} v {b_}", "vals": [r["wa"], r["d"], r["wb"]], "text": f"{r['ga']}–{r['gb']} goals"} for a_, b_, r in hh]} if hh else None, 240)

    else:
        items = D["players"]["search"]
        names = {i[0]: i[1] for i in items}
        A = player_agg()
        byid = A.set_index("player_id")
        alla = rows("players/agg/all")
        dflt = alla[alla.pos_group != "GK"].sort_values("ga", ascending=False).head(2).player_id.tolist()
        sel = st.multiselect("Players (2 to 4, type to search)", [i[0] for i in items], default=dflt, max_selections=4, format_func=lambda i: names[i], key="cmp_players")
        if len(sel) < 2:
            st.info("Pick at least two players.")
            st.stop()
        M = [("Position", "pos_group"), ("Team(s)", "team"), ("Seasons played", "seasons"), ("Matches", "mp"), ("Minutes", "minutes"), ("Goals", "goals"), ("Assists", "assists"), ("Goals + assists", "ga"), ("Non-penalty goals", "npg"),
             ("Penalties scored", "pk"), ("Shots", "shots"), ("Shots on target", "sot"), ("Goals per 90", "goals_90"), ("Assists per 90", "assists_90"), ("Goals + assists per 90", "ga_90")]

        def cell(p, k):
            if p not in byid.index:
                return "–"
            v = byid.loc[p, k]
            return f"{v:,.2f}" if isinstance(v, float) and k.endswith("_90") else (f"{int(v):,}" if isinstance(v, (int, float)) else str(v))
        df = pd.DataFrame({"Metric": [m[0] for m in M], **{names[p]: [cell(p, k) for _, k in M] for p in sel}})

        def ct():
            st.dataframe(df, hide_index=True, width="stretch", height=min(35 * (len(df) + 1) + 3, 330))
        v = sub_tabs(["Goals + assists", "Open play vs penalties", "Per 90"], "cmpp")
        a, b = st.columns([1.05, 1])
        with a:
            panel("Player comparison", scope_name, body=ct, foot="Player goals exclude own goals.")
        pres = [p for p in sel if p in byid.index]
        info = lambda p: [["Team(s)", byid.loc[p, "team"]], ["Minutes", n0(byid.loc[p, "minutes"])]]
        with b:
            if v == "Goals + assists":
                panel("Goals + assists", "goals and assists", {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Goals", "color": "teal"}, {"name": "Assists", "color": "sky"}],
                      "rows": [{"label": names[p], "vals": [int(byid.loc[p, "goals"]), int(byid.loc[p, "assists"])], "text": str(int(byid.loc[p, "ga"])), "tip": info(p)} for p in pres]} if pres else None, 200)
            elif v == "Open play vs penalties":
                panel("Goals: open play vs penalties", "player goals", {"type": "hbar", "stacked": True, "inside": True, "fmt": "d0", "series": [{"name": "Open-play goals (non-penalty)", "color": "teal"}, {"name": "Penalties", "color": "orange"}],
                      "rows": [{"label": names[p], "vals": [int(byid.loc[p, "npg"]), int(byid.loc[p, "pk"])], "text": str(int(byid.loc[p, "goals"])), "tip": info(p)} for p in pres]} if pres else None, 200)
            else:
                panel("Goals + assists per 90", "rate, not total", {"type": "hbar", "fmt": "d2", "rows": [{"label": names[p], "v": float(byid.loc[p, "ga_90"]), "color": CC[sel.index(p)], "tip": info(p)} for p in pres]} if pres else None, 200)

# ================================================================== GOALKEEPERS
elif page == "Goalkeepers":
    mm = st.slider("Minimum minutes", 0, 3000, 1800 if multi else 900, 100, key="gk_mm_" + SCOPE)
    st.caption("Save % = saves / shots on target faced (recalculated).")
    A = rows("gk/" + SCOPE)
    A = A[A.minutes >= mm]
    if A.empty:
        st.info("No goalkeeper reaches this many minutes. Lower the slider.")
        st.stop()
    info = lambda r: [["Team", r.team], ["Seasons", r.seasons], ["Minutes", n0(r.minutes)], ["Saves", r.saves], ["SoT faced", r.sota]]
    bys = A.sort_values("save_pct", ascending=False)
    top = bys.head(10)
    pts = [{"x": r.save_pct, "y": r.ga_90, "label": r.label, "tip": info(r)} for r in A.itertuples()]
    cs = A.sort_values("cs_90", ascending=False).head(10)
    v = sub_tabs(["Save % & clean sheets", "Shot stopping & top 10"], "gkv")
    a, b = st.columns([1, 1.15])
    if v == "Save % & clean sheets":
        with a:
            panel("Save %", f"saves / shots on target faced · {len(A)} goalkeepers", {"type": "hbar", "fmt": "pct1", "xmin": 0, "xmax": 108, "xTitle": "Save % (axis starts at 0)",
                  "rows": [{"label": r.label, "v": r.save_pct, "text": f"{r.save_pct:.1f}% ({int(r.sota)} SoT faced)", "color": "teal" if i == 0 else "tealL", "tip": info(r)} for i, r in enumerate(top.itertuples())]}, 420, foot="Save % does not account for shot quality.")
        with b:
            panel("Clean sheets per 90", None, {"type": "hbar", "fmt": "d2", "rows": [{"label": r.label, "v": r.cs_90, "color": "teal" if i == 0 else "tealL", "tip": info(r) + [["Clean sheets", r.clean_sheets]]} for i, r in enumerate(cs.itertuples())]}, 380)
    else:
        with a:
            panel("Shot stopping vs goals against", "each dot = one goalkeeper", {"type": "scatter", "points": pts, "xTitle": "Save %", "yTitle": "Goals against per 90", "trend": pearson([p["x"] for p in pts], [p["y"] for p in pts]), "annotate": farthest(pts, 6)}, 420)
        with b:
            def g10():
                df = bys.head(10)[["label", "team", "seasons", "minutes", "saves", "sota", "save_pct", "ga_90", "clean_sheets"]].copy()
                df.columns = ["Goalkeeper", "Team", "Seasons", "Min", "Saves", "SoT", "Save %", "GA/90", "CS"]
                show_table(df, 380, badges="Team")
            panel("Top 10 by save %", body=g10)

# ================================================================== MATCHES & REFEREES
elif page == "Matches & Referees":
    t = sub_tabs(["Match patterns", "Referees & discipline"], "matches")
    m = D["matches"][SCOPE]
    if t == "Match patterns":
        nm = ["Home", "Draw", "Away"]
        hf = m["htft"]
        po = m["poisson"]
        pt = tbl(po["table"])
        dm = tbl(m["dom"])
        v = sub_tabs(["Patterns", "Shots & big wins"], "mpat")
        a, b = st.columns(2)
        if v == "Patterns":
            with a:
                panel("Half-time → full-time", "row % · (matches)", {"type": "heat", "rows": nm, "cols": nm, "vals": hf["pct"], "min": 0, "max": 100, "fmt": "pct0", "text": [[f"{v:.0f}% ({hf['n'][i][j]})" for j, v in enumerate(r)] for i, r in enumerate(hf["pct"])], "xTitle": "Full-time result", "yTitle": "Half-time result"}, 340,
                      foot=f"χ² = {hf['chi2']:.1f}, {'p < 0.001' if hf['p'] < .001 else 'p = %.3f' % hf['p']}, Cramér's V = {hf['v']:.2f} · result changed after half-time in {hf['changed']:.1f}% of matches")
            with b:
                panel("Goals per team per match", f"mean {po['lam']:.2f}", {"type": "vbar", "cats": list(pt.goals), "fmt": "d0", "xTitle": "Goals scored by a team in a match", "yTitle": "Team-matches", "series": [{"name": "Observed", "color": "teal", "vals": list(pt.observed)}, {"name": "Poisson expected", "color": "grey", "vals": list(pt.expected)}]}, 340,
                      foot=f"Variance / mean = {po['disp']:.2f} · χ² goodness-of-fit = {po['chi2']:.2f}, df = {po['dof']}, {'p < 0.001' if po['p'] < .001 else 'p = %.3f' % po['p']}")
        else:
            with a:
                panel("More shots but no win", "% of matches with more shots (teams with 30+ such matches)", {"type": "hbar", "fmt": "pct0", "rows": [{"label": f"{r.team} ({r.m})", "v": r.pct, "color": "orange", "tip": [["Matches with more shots", r.m], ["Not won", r.nowin]]} for r in dm.itertuples()]} if len(dm) else None, 360)
            with b:
                def wins():
                    df = tbl(m["wins"])
                    df.columns = ["Date", "Home", "HG", "AG", "Away"]
                    show_table(df, 320)
                panel("Biggest wins", body=wins)
    else:
        names = {"yellow": "Yellow cards per match", "fouls": "Fouls per match", "red": "Red cards per match"}
        key = st.radio("Metric", list(names), format_func=lambda k: names[k].replace(" per match", ""), horizontal=True, key="sub_ref", label_visibility="collapsed")
        r = D["refs"][SCOPE][key]
        tr = tbl(r["table"]).sort_values("mean", ascending=False)
        rs = team_rows()
        pts = [{"x": x.fouls / x.mp, "y": x.yellow / x.mp, "label": f"{x.team} {sh(x.season)}" if multi else x.team} for x in rs.itertuples()]
        a, b = st.columns([1.15, 1])
        with a:
            panel(names[key], f"{r['k']} referees · min. {r['min']} matches · red = significant after Holm", {"type": "hbar", "fmt": "d2", "ref": {"v": r["mean"], "label": "league mean %.2f" % r["mean"]},
                  "rows": [{"label": f"{x.referee} ({x.matches})", "v": x.mean, "color": "red" if x.p_holm < .05 else "tealL", "tip": [["Matches", x.matches], ["Yellow / match", n2(x.yellow)], ["Fouls / match", n1(x.fouls)], ["Red / match", n2(x.red)], ["Holm-adjusted p", f"{x.p_holm:.3f}"]]} for x in tr.itertuples()]}, 620,
                  foot=f"Kruskal-Wallis: H = {r['H']:.1f}, {'p < 0.001' if r['p'] < .001 else 'p = %.3f' % r['p']}, ε² = {r['eps2']:.3f}. Referees are not assigned at random, so differences are not proof of bias.")
        with b:
            panel("Fouls vs yellow cards", "team-seasons", {"type": "scatter", "points": pts, "xTitle": "Fouls per match", "yTitle": "Yellow cards per match", "trend": D["teams"]["trend"][SCOPE]["disc"], "annotate": farthest(pts, 4)}, 620)

# ================================================================== ANALYTICS LAB
else:
    TYPES = ["Statistical test", "Advanced", "Descriptive"]
    TC = {"Statistical test": "#4CC3DA", "Advanced": "#C9A227", "Descriptive": "#2A8C9B"}
    items = D["lab"]["items"]
    typ = st.radio("Type", ["All"] + TYPES, horizontal=True, key="sub_labtype", label_visibility="collapsed")
    vis = [i for i in items if typ == "All" or i["type"] == typ]
    st.caption(f'{sum(i["type"] == TYPES[0] for i in items)} statistical tests · {sum(i["type"] == "Advanced" for i in items)} advanced · {sum(i["type"] == "Descriptive" for i in items)} descriptive')
    left, right = st.columns([1, 3.1])
    with left:
        with st.container(key="labq"):
            qid = st.radio("Questions", [i["id"] for i in vis], format_func=lambda x: next(i["en"] for i in vis if i["id"] == x).replace("(new)", "").strip(), key="lab_q", label_visibility="collapsed")
        if st.button("Question map", key="x_qmap"):
            qmap()
    item = next(i for i in items if i["id"] == qid)
    res = D["lab"]["res"].get(item["id"], {})
    rkey = "all" if (item.get("all_only") or not res.get(SCOPE)) else SCOPE
    with right:
        st.markdown(f'<div class="qhead"><div class="t"><span class="tag" style="background:{TC[item["type"]]}">{item["type"]}</span><span style="color:#8FB0B6">{item["id"]}</span> {item["en"]}</div><div class="ar">{item["ar"]}</div></div>', unsafe_allow_html=True)
        if item["id"] == "IQ1":
            iq = D["lab"]["iq1"]
            teams = [x for x in TEAMS if iq.get(x)]
            c1, c2 = st.columns(2)
            tm = c1.selectbox("Team", teams, index=teams.index("Liverpool"), key="iq1_team")
            ss = [s for s in SEASONS if iq[tm].get(s)]
            sdef = ss.index(SCOPE) if (not multi and SCOPE in ss) else len(ss) - 1
            se = c2.selectbox("Season", ss, index=sdef, format_func=sh, key="iq1_season_" + tm)
            q = iq[tm][se]
            R = {"headline": q["headline"], "lines": q["lines"], "table": None, "spec": {"type": "vbar", "cats": [str(i + 1) for i in range(len(q["pts"]))], "fmt": "d0", "ymax": 3.2, "ymin": 0, "colors": ["teal" if p == 3 else "grey" if p == 1 else "red" for p in q["pts"]],
                  "xTitle": "Match number", "series": [{"name": "Points (teal win · grey draw · no bar for a loss)", "color": "teal", "vals": q["pts"]}], "lines": [{"name": "5-match rolling average", "color": "grey", "vals": q["form"]}]}}
        elif item["id"].startswith("IQ6"):
            base = res["all"]
            kk = st.radio("Clusters (0 = best silhouette)", ["0", "2", "3", "4", "5", "6"], horizontal=True, key="sub_iq6")
            R = base["by_k"].get(kk) or base["by_k"]["0"]
            _pan = (R.get("spec") or {}).get("panels") or []
            if len(_pan) > 1 and _pan[1].get("type") == "vbar":
                _vs = [v for s in _pan[1].get("series", []) for v in s.get("vals", []) if v is not None]
                if _vs:  # a bar axis that starts at the smallest bar exaggerates the gaps: run it from zero
                    _pan[1] = dict(_pan[1], ymin=0, ymax=round(max(_vs) * 1.15, 3))
        else:
            R = res[rkey]
        if item.get("all_only") and not multi:
            st.caption("This question needs several seasons, so it always uses all five.")
        hl_txt = R["headline"]
        if item["id"] == "SQ1":
            hl_txt = hl_txt.replace("decisive matches", "decisive (non-draw) matches") + f' Home wins are {D["overview"]["kpis"][SCOPE if SCOPE in D["overview"]["kpis"] else "all"]["home"]:.0f}% of all matches.'
        st.markdown(f'<div class="headline">{hl_txt}</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1.5, 1] if R.get("table") else [2.2, 1])
        with c1:
            _sp = _labfix(R["spec"])
            # a "panels" chart (two sub-plots side by side) needs its own height; stretching it into the
            # fixed-height card cut off the x-axis ticks and title
            panel(item["id"], "chart", _sp, 320 if _sp.get("type") == "panels" else None)
        with c2:
            with st.container(border=True, key=nk("card_notes_")):
                st.markdown('<div class="nscroll">' + "".join(f"<p style='margin:.05rem 0;font-size:.78rem;line-height:1.25'>• {l}</p>" for l in R["lines"]) + "</div>", unsafe_allow_html=True)
            if R.get("table"):
                df = tbl(R["table"])
                df.columns = [c.replace("_", " ") for c in df.columns]
                with st.expander("Season table"):
                    with st.container(key=nk("fillx_")):
                        st.dataframe(df, hide_index=True, width="stretch", height=min(35 * (len(df) + 1) + 3, 160))

