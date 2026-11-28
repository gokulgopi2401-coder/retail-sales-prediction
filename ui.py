"""Enterprise light UI system shared by the Streamlit application."""
from html import escape
import streamlit as st

ACCENT = "#2563EB"
PALETTE = ["#2563EB", "#0F9D8A", "#7C3AED", "#E59A24", "#DB4D78", "#0891B2"]

CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--bg:#F4F7FB;--panel:#FFFFFF;--panel2:#F8FAFD;--line:#E3E9F2;--muted:#64748B;--text:#17243A;--accent:#2563EB;--navy:#101D35;}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--text)}
.stApp{background:linear-gradient(180deg,#F8FAFD 0%,#F2F5FA 100%)}
.block-container{max-width:1480px;padding:2.0rem 2.4rem 3rem}
[data-testid="stHeader"]{background:rgba(248,250,253,.94)}
[data-testid="stSidebar"]{background:var(--navy);border-right:1px solid #1D2D49}
[data-testid="stSidebar"]>div:first-child{padding-top:1.2rem}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#C3CEE0}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:.52rem .68rem;border-radius:9px;color:#D5DEEC!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#1D2D49}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-checked="true"]{background:#243B61;color:#FFFFFF!important}
.sidebar-brand{display:flex;align-items:center;gap:11px;padding:8px 5px 22px;border-bottom:1px solid #2B3B56;margin-bottom:20px}
.brand-mark{width:39px;height:39px;border-radius:12px;background:linear-gradient(135deg,#60A5FA,#2563EB);display:grid;place-items:center;color:#FFFFFF;font-weight:900;font-size:18px;box-shadow:0 5px 14px rgba(37,99,235,.25)}
.brand-name{font-family:Manrope,sans-serif;font-size:15px;font-weight:800;line-height:1.15;color:#FFFFFF}
.brand-caption{font-size:10px;letter-spacing:1.35px;text-transform:uppercase;color:#94A8C5;margin-top:4px}
.sidebar-user{background:#192A46;border:1px solid #304563;border-radius:12px;padding:12px;margin:12px 0 18px;font-size:12px;color:#C5D1E2}
.sidebar-user strong{display:block;color:#FFFFFF;font-size:13px;margin-bottom:3px}
.page-eyebrow{font-size:10px;letter-spacing:1.8px;text-transform:uppercase;color:#2563EB;font-weight:800;margin-bottom:8px}
.page-title{font-family:Manrope,sans-serif;font-size:30px;line-height:1.2;font-weight:800;color:#14233B;margin:0 0 7px}
.page-sub{font-size:13px;color:#64748B;margin-bottom:25px}
.section-title{font-family:Manrope,sans-serif;font-size:16px;font-weight:800;color:#1B2B45;margin:22px 0 12px}
.section-note{font-size:11px;color:#718096;margin-top:-8px;margin-bottom:13px}
.kpi-card{background:#FFFFFF;border:1px solid #E4EAF2;border-radius:15px;padding:17px 18px;min-height:116px;box-shadow:0 5px 18px rgba(24,45,78,.045);position:relative;overflow:hidden}
.kpi-card:after{content:'';position:absolute;width:86px;height:86px;border-radius:50%;right:-37px;top:-39px;background:rgba(37,99,235,.055)}
.kpi-label{font-size:10px;letter-spacing:1.1px;text-transform:uppercase;color:#718096;font-weight:800}
.kpi-value{font-family:Manrope,sans-serif;font-size:25px;font-weight:800;line-height:1.25;color:#172B4D;margin-top:12px;overflow-wrap:anywhere}
.kpi-note{font-size:11px;color:#2563EB;margin-top:5px;font-weight:600}
.panel{background:#FFFFFF;border:1px solid #E3E9F2;border-radius:15px;padding:17px 18px;box-shadow:0 5px 18px rgba(24,45,78,.035)}
div[data-testid="stVerticalBlockBorderWrapper"]{background:#FFFFFF;border:1px solid #E3E9F2;border-radius:15px;box-shadow:0 5px 18px rgba(24,45,78,.035)}
.stButton>button,.stDownloadButton>button{border-radius:9px;border:1px solid #D5DEEA;background:#FFFFFF;color:#263B5B;font-weight:700;min-height:42px;transition:all .18s ease}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#2563EB;color:#1D4ED8;background:#F5F8FF}
.stButton>button[kind="primary"],.stFormSubmitButton>button{background:#2563EB;border:1px solid #2563EB;color:#FFFFFF;font-weight:800;box-shadow:0 4px 10px rgba(37,99,235,.16)}
.stButton>button[kind="primary"]:hover,.stFormSubmitButton>button:hover{background:#1D4ED8;border-color:#1D4ED8;color:#FFFFFF}
input,textarea,[data-baseweb="select"]>div{background:#FFFFFF!important;border-color:#D7E0EC!important;border-radius:9px!important;color:#1F2F49!important}
label,[data-testid="stWidgetLabel"] p{color:#43536B!important;font-size:12px!important;font-weight:700!important}
[data-testid="stMetric"]{background:#FFFFFF;border:1px solid #E3E9F2;border-radius:12px;padding:13px;box-shadow:0 3px 12px rgba(24,45,78,.035)}
[data-testid="stMetricLabel"]{color:#64748B!important}
[data-testid="stMetricValue"]{color:#172B4D!important}
[data-testid="stExpander"]{border:1px solid #E1E8F1;border-radius:12px;background:#FFFFFF}
[data-testid="stDataFrame"]{border:1px solid #E3E9F2;border-radius:10px;overflow:hidden}
hr{border-color:#E3E9F2!important}
.stCaption,[data-testid="stCaptionContainer"]{color:#718096}
div[data-testid="stAlert"]{border-radius:11px}
.login-shell{max-width:540px;margin:5vh auto 0;padding:34px;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:20px;box-shadow:0 20px 55px rgba(22,42,73,.10)}
.login-logo{display:flex;justify-content:center;margin-bottom:18px}
.login-title{font-family:Manrope,sans-serif;font-size:25px;font-weight:800;text-align:center;color:#172B4D;margin-bottom:7px}
.login-subtitle{text-align:center;color:#64748B;font-size:13px;margin-bottom:25px}
.login-foot{text-align:center;color:#8190A5;font-size:11px;margin-top:18px}
.status-pill{display:inline-block;padding:5px 9px;border-radius:99px;background:#EFF6FF;border:1px solid #CFE0FF;color:#1D4ED8;font-size:10px;font-weight:800;letter-spacing:.7px;text-transform:uppercase}
@media(max-width:900px){.block-container{padding:1.3rem 1rem 2rem}.page-title{font-size:24px}.kpi-value{font-size:21px}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def brand() -> None:
    st.markdown("<div class='sidebar-brand'><div class='brand-mark'>R</div><div><div class='brand-name'>RETAIL<br>INTELLIGENCE</div><div class='brand-caption'>Sales analytics platform</div></div></div>", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "", eyebrow: str = "RETAIL INTELLIGENCE") -> None:
    st.markdown(f"<div class='page-eyebrow'>{escape(eyebrow)}</div><div class='page-title'>{escape(title)}</div>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<div class='page-sub'>{escape(subtitle)}</div>", unsafe_allow_html=True)


def section(title: str, note: str = "") -> None:
    st.markdown(f"<div class='section-title'>{escape(title)}</div>" + (f"<div class='section-note'>{escape(note)}</div>" if note else ""), unsafe_allow_html=True)


def kpi_row(items: list) -> None:
    cols = st.columns(len(items), gap="medium")
    for col, (label, value, note) in zip(cols, items):
        note_html = f"<div class='kpi-note'>{escape(str(note))}</div>" if note else ""
        col.markdown(f"<div class='kpi-card'><div class='kpi-label'>{escape(str(label))}</div><div class='kpi-value'>{escape(str(value))}</div>{note_html}</div>", unsafe_allow_html=True)


def style_fig(fig, height: int = 360):
    fig.update_layout(template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=height, margin=dict(l=12, r=12, t=35, b=12), colorway=PALETTE,
                      font=dict(family="DM Sans, sans-serif", color="#52627A", size=11),
                      title_font=dict(family="Manrope, sans-serif", color="#172B4D", size=14),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      xaxis=dict(showgrid=False, zeroline=False, color="#64748B", linecolor="#E5EAF1"),
                      yaxis=dict(gridcolor="#EDF1F6", zeroline=False, color="#64748B", linecolor="#E5EAF1"))
    return fig


def show_fig(fig, height: int = 360) -> None:
    st.plotly_chart(style_fig(fig, height), theme="streamlit", use_container_width=True,
                    config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})
