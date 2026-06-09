"""Enterprise UI theme + glassy login gate.

Centralises the look-and-feel so every page stays consistent:
  inject_theme()  -> global enterprise glassmorphism CSS (call once per page)
  require_login() -> renders the animated glassy login and halts unauth pages
  top_header()    -> branded gradient header band
"""
from __future__ import annotations

import streamlit as st

# Demo credentials for the prototype gate (no real auth backend).
_DEMO_USERS = {"admin": "hana2026", "demo": "demo"}

BRAND = "AIOps for SAP HANA"


def inject_theme() -> None:
    """Global enterprise theme — fonts, glass cards, polished controls, chrome hiding."""
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@400;500;600&display=swap');

:root{
  --ink:#0b1f33; --muted:#5b6b7b; --brand:#0a6ed1; --brand2:#15c2c9;
  --glass:rgba(255,255,255,.72); --glass-brd:rgba(255,255,255,.55);
}

html, body, [class*="css"]{ font-family:'Inter',system-ui,sans-serif; }
h1,h2,h3,h4,.stMarkdown h1,.stMarkdown h2,.stMarkdown h3{
  font-family:'Plus Jakarta Sans',sans-serif !important; color:var(--ink); letter-spacing:-.02em;
}

/* App canvas — soft enterprise gradient wash */
[data-testid="stAppViewContainer"]{
  background:
    radial-gradient(1200px 600px at 100% -10%, rgba(21,194,201,.10), transparent 60%),
    radial-gradient(1000px 500px at -10% 0%, rgba(10,110,209,.10), transparent 55%),
    linear-gradient(180deg,#f6f9fc 0%, #eef3f9 100%);
}
[data-testid="stHeader"]{ background:transparent; }
#MainMenu, footer{ visibility:hidden; }

/* Main content width */
.block-container{ padding-top:1.4rem; max-width:1320px; }

/* Sidebar — deep brand gradient, light text */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#0b1f33 0%, #0a2c4d 60%, #093a63 100%);
  border-right:1px solid rgba(255,255,255,.06);
}
[data-testid="stSidebar"] *{ color:#e8f1fb !important; }
[data-testid="stSidebar"] .stCaption,[data-testid="stSidebar"] label{ color:#a9c2da !important; }
/* Sidebar form widgets render on white boxes -> force their text dark & readable */
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-baseweb="input"] *,
[data-testid="stSidebar"] [data-baseweb="popover"] *,
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-testid="stNumberInput"] input{
  color:#0b1f33 !important; -webkit-text-fill-color:#0b1f33 !important;
}

/* Metric cards -> frosted glass tiles */
[data-testid="stMetric"]{
  background:var(--glass); border:1px solid var(--glass-brd); border-radius:16px;
  padding:16px 18px; box-shadow:0 8px 28px rgba(11,31,51,.08);
  backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
}
[data-testid="stMetricValue"]{ font-family:'Plus Jakarta Sans'; font-weight:800; color:var(--ink); }
[data-testid="stMetricLabel"]{ color:var(--muted); font-weight:600; }

/* Buttons — gradient pill with hover lift */
.stButton>button, .stDownloadButton>button, .stFormSubmitButton>button{
  background:linear-gradient(135deg,var(--brand),var(--brand2)); color:#fff; border:0;
  border-radius:12px; padding:.5rem 1.05rem; font-weight:600;
  box-shadow:0 8px 20px rgba(10,110,209,.28); transition:transform .15s ease, box-shadow .15s ease;
}
.stButton>button:hover, .stDownloadButton>button:hover, .stFormSubmitButton>button:hover{
  transform:translateY(-2px); box-shadow:0 12px 26px rgba(10,110,209,.36); color:#fff;
}
[data-testid="stSidebar"] .stButton>button{ background:rgba(255,255,255,.12); box-shadow:none;
  border:1px solid rgba(255,255,255,.18); }

/* Tabs, expanders, tables -> glassy */
.stTabs [data-baseweb="tab-list"]{ gap:6px; }
.stTabs [data-baseweb="tab"]{ background:var(--glass); border:1px solid var(--glass-brd);
  border-radius:12px 12px 0 0; padding:8px 16px; }
[data-testid="stExpander"]{ background:var(--glass); border:1px solid var(--glass-brd);
  border-radius:14px; backdrop-filter:blur(8px); }
[data-testid="stDataFrame"]{ border-radius:14px; overflow:hidden;
  box-shadow:0 6px 22px rgba(11,31,51,.07); }

/* Chat bubbles */
[data-testid="stChatMessage"]{ background:var(--glass); border:1px solid var(--glass-brd);
  border-radius:16px; backdrop-filter:blur(8px); }

/* Branded header band */
.app-header{
  display:flex; align-items:center; gap:14px; padding:16px 22px; margin-bottom:14px;
  border-radius:18px; color:#fff;
  background:linear-gradient(120deg,#0b1f33 0%, #0a4a86 55%, #15c2c9 140%);
  box-shadow:0 14px 36px rgba(11,31,51,.22); position:relative; overflow:hidden;
}
.app-header::after{ content:""; position:absolute; inset:0;
  background:radial-gradient(600px 200px at 90% -40%, rgba(255,255,255,.18), transparent 60%); }
.app-header .logo{ width:42px;height:42px;border-radius:12px; display:grid;place-items:center;
  background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.3); font-size:22px; }
.app-header .t{ font-family:'Plus Jakarta Sans'; font-weight:800; font-size:1.25rem; line-height:1.1; }
.app-header .s{ color:#cfe6f7; font-size:.84rem; }
.app-header .pill{ margin-left:auto; background:rgba(255,255,255,.14);
  border:1px solid rgba(255,255,255,.28); padding:6px 12px; border-radius:999px; font-size:.78rem; }
</style>
        """,
        unsafe_allow_html=True,
    )


def top_header(title: str, subtitle: str, pill: str = "") -> None:
    pill_html = f'<div class="pill">{pill}</div>' if pill else ""
    st.markdown(
        f"""
<div class="app-header">
  <div class="logo">🩺</div>
  <div>
    <div class="t">{title}</div>
    <div class="s">{subtitle}</div>
  </div>
  {pill_html}
</div>
        """,
        unsafe_allow_html=True,
    )


# ── Glassy animated login gate ───────────────────────────────────────
def _login_css() -> None:
    st.markdown(
        """
<style>
[data-testid="stSidebar"]{ display:none; }
.block-container{ padding-top:4.5rem; max-width:560px; }

/* Animated aurora background */
[data-testid="stAppViewContainer"]{
  background:linear-gradient(125deg,#06101d,#0a2c4d,#093a63,#0b1f33);
  background-size:300% 300%; animation:aurora 16s ease infinite; position:relative; overflow:hidden;
}
@keyframes aurora{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
[data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after{
  content:""; position:fixed; border-radius:50%; filter:blur(70px); opacity:.55; z-index:0;
}
[data-testid="stAppViewContainer"]::before{ width:460px;height:460px; top:-120px; left:-80px;
  background:radial-gradient(circle,#15c2c9,transparent 60%); animation:float1 14s ease-in-out infinite; }
[data-testid="stAppViewContainer"]::after{ width:520px;height:520px; bottom:-160px; right:-120px;
  background:radial-gradient(circle,#0a6ed1,transparent 60%); animation:float2 18s ease-in-out infinite; }
@keyframes float1{0%,100%{transform:translate(0,0)}50%{transform:translate(60px,40px)}}
@keyframes float2{0%,100%{transform:translate(0,0)}50%{transform:translate(-50px,-40px)}}

/* Frosted glass login card = the form container */
[data-testid="stForm"]{
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.22);
  border-radius:22px; padding:30px 30px 22px; backdrop-filter:blur(22px) saturate(140%);
  -webkit-backdrop-filter:blur(22px) saturate(140%);
  box-shadow:0 30px 80px rgba(0,0,0,.45); position:relative; z-index:2;
}
[data-testid="stForm"] label, [data-testid="stForm"] p, .login-head *{ color:#eaf4ff !important; }
[data-testid="stForm"] input{
  background:rgba(255,255,255,.10) !important; color:#fff !important;
  border:1px solid rgba(255,255,255,.28) !important; border-radius:12px !important;
}
.login-wrap{ position:relative; z-index:2; }
.login-head{ text-align:center; margin-bottom:18px; }
.login-head .mark{ width:64px;height:64px;margin:0 auto 12px; border-radius:18px; display:grid;
  place-items:center; font-size:30px; color:#fff;
  background:linear-gradient(135deg,#0a6ed1,#15c2c9); box-shadow:0 14px 36px rgba(21,194,201,.5);
  animation:pulse 3s ease-in-out infinite; }
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
.login-head h1{ color:#fff !important; font-size:1.7rem; margin:0; }
.login-head p{ color:#bcd6ec !important; margin:.25rem 0 0; font-size:.92rem; }
.login-foot{ text-align:center; color:#9fc0db; font-size:.8rem; margin-top:14px; position:relative; z-index:2; }
</style>
        """,
        unsafe_allow_html=True,
    )


def require_login() -> None:
    """Halt the page with a glassy login unless authenticated."""
    if st.session_state.get("authenticated"):
        return

    _login_css()
    st.markdown(
        """
<div class="login-wrap"><div class="login-head">
  <div class="mark">🩺</div>
  <h1>AIOps for SAP HANA</h1>
  <p>AI-infused proactive monitoring · Copilot & ROI workbench</p>
</div></div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("login_form"):
        st.markdown("**Sign in**")
        user = st.text_input("Username", placeholder="admin")
        pwd = st.text_input("Password", type="password", placeholder="••••••••")
        ok = st.form_submit_button("Enter workbench →", use_container_width=True)
        if ok:
            if _DEMO_USERS.get(user.strip()) == pwd:
                st.session_state.authenticated = True
                st.session_state.user = user.strip()
                st.rerun()
            else:
                st.error("Invalid credentials.")

    st.markdown(
        '<div class="login-foot">Prototype access — try <b>admin / hana2026</b> '
        'or <b>demo / demo</b></div>',
        unsafe_allow_html=True,
    )
    st.stop()


def logout_button() -> None:
    if st.session_state.get("authenticated"):
        st.sidebar.divider()
        st.sidebar.caption(f"Signed in as **{st.session_state.get('user','user')}**")
        if st.sidebar.button("Sign out"):
            for k in ("authenticated", "user"):
                st.session_state.pop(k, None)
            st.rerun()
