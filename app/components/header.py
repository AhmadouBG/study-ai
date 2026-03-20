# app/components/header.py
# SPA pur — zéro <a href>, zéro navigation URL.
# Uniquement st.button + st.session_state + st.rerun().

import streamlit as st

PAGES = [
    ("accueil",  "Accueil"),
    ("quiz",     "Quiz"),
    ("analyser", "Analyser"),
    ("stats",    "Stats"),
]

def _css(current: str) -> str:
    """Génère le CSS avec l'onglet actif mis en évidence."""

    # Index de la page active (pour cibler le bon bouton en CSS)
    active_idx = next((i for i, (k, _) in enumerate(PAGES) if k == current), 0)

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* ── Reset Streamlit ── */
#MainMenu, footer {{ display: none !important; }}
header[data-testid="stHeader"] {{ display: none !important; }}
section[data-testid="stSidebar"] {{ display: none !important; }}
[data-testid="stDecoration"] {{ display: none !important; }}

/* ── Fond de page ── */
[data-testid="stAppViewContainer"] {{ background: #f3f4f6 !important; }}

/* ── Pousse le contenu sous le header ── */
[data-testid="stMainBlockContainer"] {{
    padding-top: 5px !important;
    max-width: 100% !important;
    padding-left: 24px !important;
    padding-right: 24px !important;
    margin: 0 auto !important;
}}

/* ── Barre fixe (HTML pur, logo + avatar) ── */
.sa-bar {{
    position: fixed;
    top: 0; left: 0; right: 0;
    height: 64px;
    background: #fff;
    border-bottom: 1px solid #e5e7eb;
    z-index: 9999;
    display: flex;
    align-items: center;
    padding: 0 32px;
    font-family: 'Inter', sans-serif;
    pointer-events: none;   /* laisse passer les clics aux boutons Streamlit */
}}
.sa-logo {{
    display: flex; align-items: center; gap: 10px;
    pointer-events: none;
}}
.sa-logo-icon {{
    width: 36px; height: 36px; background: #2563eb;
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 17px;
}}
.sa-logo-text {{
    font-weight: 700; font-size: 18px;
    color: #111827; letter-spacing: -0.3px;
}}
.sa-avatar {{
    margin-left: auto;
    width: 36px; height: 36px; border-radius: 50%;
    background: #fde68a;
    display: flex; align-items: center; justify-content: center;
    font-size: 20px;
    pointer-events: none;
}}

/* ── Container des boutons nav (positionné en fixed au centre) ── */
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"]) {{
    position: fixed !important;
    top: 12px !important;
    left: 50% !important;
    transform: translateX(-50%) !important;
    z-index: 10000 !important;
    background: #f3f4f6 !important;
    border-radius: 12px !important;
    padding: 4px !important;
    gap: 2px !important;
    width: auto !important;
}}

/* Supprime le padding Streamlit autour des colonnes nav */
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"])
    [data-testid="stColumn"] {{
    padding: 0 !important;
    min-width: 0 !important;
    flex: 0 0 auto !important;
    width: auto !important;
}}

/* ── Style de base des boutons nav ── */
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"])
    button[kind="secondary"] {{
    background: transparent !important;
    border: none !important;
    border-radius: 8px !important;
    color: #6b7280 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    padding: 7px 20px !important;
    height: auto !important;
    line-height: 1.4 !important;
    box-shadow: none !important;
    min-width: 80px !important;
    cursor: pointer !important;
    transition: background .15s, color .15s !important;
}}

div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"])
    button[kind="secondary"]:hover {{
    background: #e5e7eb !important;
    color: #111827 !important;
    box-shadow: none !important;
}}

/* ── Bouton actif (nth-child ciblé dynamiquement) ── */
div[data-testid="stHorizontalBlock"]:has(button[kind="secondary"])
    [data-testid="stColumn"]:nth-child({active_idx + 1})
    button[kind="secondary"] {{
    background: #ffffff !important;
    color: #111827 !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.12) !important;
}}
</style>
"""


def render() -> str:
    """
    Header SPA.
    - Logo + avatar : HTML fixe (pointer-events:none pour ne pas bloquer)
    - Nav : st.columns de st.button, positionnés en fixed via CSS
    - Clic → session_state["page"] = key → st.rerun()
    - Aucune balise <a>, aucune navigation URL, aucun nouvel onglet.
    """
    if "page" not in st.session_state:
        st.session_state["page"] = "accueil"
    current = st.session_state["page"]

    # CSS dynamique (onglet actif calculé côté serveur)
    st.markdown(_css(current), unsafe_allow_html=True)

    # Logo + avatar (HTML pur, au-dessus visuellement, non-interactif)
    st.markdown("""
<div class="sa-bar">
    <div class="sa-logo">
        <div class="sa-logo-icon">📖</div>
        <span class="sa-logo-text">StudyAI</span>
    </div>
    <div class="sa-avatar">🧑</div>
</div>
""", unsafe_allow_html=True)

    # Boutons nav — ce sont de vrais st.button Streamlit
    # Le CSS les repositionne en fixed au centre du header
    cols = st.columns(len(PAGES), gap="small")
    for col, (key, label) in zip(cols, PAGES):
        with col:
            if st.button(label, key=f"_nav_{key}", type="secondary"):
                st.session_state["page"] = key
                st.rerun()

    return current