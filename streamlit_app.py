# streamlit_app.py — SPA : même page, contenu qui change
import os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st
#from app.components.quiz_viewer import render as render_quiz

st.set_page_config(
    page_title="StudyAI",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Session state
st.session_state.setdefault("page",           "accueil")
st.session_state.setdefault("history",        [])
st.session_state.setdefault("current_result", None)

# Header SPA — retourne la page active depuis session_state
from app.components.header import render as render_header
page = render_header()

# ── Router : affiche le contenu selon session_state["page"] ──────────
if page == "accueil":
    from app.pages.home import render as render_accueil
    render_accueil()

elif page == "quiz":
    result = st.session_state.get("current_result")
    if result:
        st.write(f"### Quiz : {result.get('title', 'Titre inconnu')}")
        # render_quiz(result.get("quiz", []))
    else:
        st.markdown("""
<div style="text-align:center;padding:80px 0;font-family:Inter,sans-serif">
    <div style="font-size:48px;margin-bottom:16px">📝</div>
    <h2 style="color:#111827;font-size:22px;font-weight:700;margin-bottom:8px">Aucun quiz disponible</h2>
    <p style="color:#6b7280">Analysez d'abord une photo de cours.</p>
</div>""", unsafe_allow_html=True)

elif page == "stats":
    st.markdown("""
<div style="text-align:center;padding:80px 0;font-family:Inter,sans-serif">
    <div style="font-size:48px;margin-bottom:16px">📊</div>
    <h2 style="color:#111827;font-size:22px;font-weight:700;margin-bottom:8px">Stats</h2>
    <p style="color:#6b7280">Bientôt disponible.</p>
</div>""", unsafe_allow_html=True)