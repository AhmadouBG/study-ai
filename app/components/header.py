# app/components/header.py
# Header global — logo + navigation
# Injecté via st.markdown() avec unsafe_allow_html=True.

import streamlit as st

# Pages disponibles : clé interne → label affiché
PAGES = {
    "accueil":    "Accueil",
    "quiz":       "Quiz",
    "flashcards": "Flashcards",
    "stats":      "Stats",
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@400;500&display=swap');

/* ── Reset Streamlit header ── */
#MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
[data-testid="stAppViewContainer"] { padding-top: 0 !important; }
[data-testid="block-container"] { padding-top: 80px !important; }

/* ── Header fixe ── */
.studyai-header {
    position: fixed;
    top: 0; left: 0; right: 0;
    height: 64px;
    background: #ffffff;
    border-bottom: 1px solid #e8e6df;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 40px;
    z-index: 9999;
    font-family: 'DM Sans', sans-serif;
}

/* ── Logo ── */
.studyai-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    text-decoration: none;
}

.studyai-logo-icon {
    width: 36px;
    height: 36px;
    background: #1a1a1a;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    line-height: 1;
}

.studyai-logo-text {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 20px;
    color: #1a1a1a;
    letter-spacing: -0.5px;
}

.studyai-logo-text span { color: #6c63ff; }

/* ── Nav ── */
.studyai-nav {
    display: flex;
    align-items: center;
    gap: 4px;
}

.studyai-nav a {
    position: relative;
    padding: 8px 18px;
    font-size: 14px;
    font-weight: 500;
    color: #5a5a5a;
    text-decoration: none;
    border-radius: 8px;
    transition: color 0.2s, background 0.2s;
    font-family: 'DM Sans', sans-serif;
}

.studyai-nav a:hover {
    color: #1a1a1a;
    background: #f0eeea;
}

.studyai-nav a.active {
    color: #1a1a1a;
    background: #f0eeea;
    font-weight: 600;
}

.studyai-nav a.active::after {
    content: '';
    position: absolute;
    bottom: -1px;
    left: 18px;
    right: 18px;
    height: 2px;
    background: #6c63ff;
    border-radius: 2px 2px 0 0;
}
</style>
"""


def _nav_link(page_key: str, label: str, current: str) -> str:
    active = 'class="active"' if page_key == current else ""
    # On utilise ?page= dans le href, intercepté par le JS ci-dessous
    return f'<a href="?page={page_key}" {active}>{label}</a>'


def render():
    """
    Affiche le header fixe.
    La navigation fonctionne via st.query_params — chaque lien
    change ?page=xxx dans l'URL, ce qui déclenche un rerun Streamlit.
    """
    # Lire la page courante depuis l'URL
    current = st.query_params.get("page", "accueil")
    if current not in PAGES:
        current = "accueil"

    # Synchroniser avec session_state pour que le reste de l'app puisse lire
    st.session_state["page"] = current

    nav_links = "".join(
        _nav_link(key, label, current)
        for key, label in PAGES.items()
    )

    html = f"""
{_CSS}
<div class="studyai-header">
    <div class="studyai-logo">
        <div class="studyai-logo-icon">🎓</div>
        <span class="studyai-logo-text">Study<span>AI</span></span>
    </div>
    <nav class="studyai-nav">
        {nav_links}
    </nav>
</div>
"""
    st.markdown(html, unsafe_allow_html=True)
    return current