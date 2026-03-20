# app/pages/accueil.py
# Page Accueil — reproduit fidèlement le design fourni

import streamlit as st
#from app import api_client
#from app.components import progress as progress_comp, knowledge_card, flashcard_viewer, quiz_viewer
_PAGE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
 
[data-testid="stAppViewContainer"] { background: #f3f4f6 !important; }
[data-testid="stMainBlockContainer"],
[data-testid="block-container"] {
    background: transparent !important;
    max-width: 760px !important;
    padding-left: 24px !important;
    padding-right: 24px !important;
    max-height: 100vh !important;
}
 
.sa-hero {
    text-align: center;
    padding: 20px 0 10px;
    font-family: 'Inter', sans-serif;
}
.sa-hero h1 {
    font-size: 32px; font-weight: 800;
    color: #111827; letter-spacing: -0.8px; margin-bottom: 8px;
}
.sa-hero p { font-size: 15px; color: #6b7280; }
 
/* Selectbox labels */
[data-testid="stSelectbox"] label {
    font-size: 11px !important; font-weight: 600 !important;
    letter-spacing: 0.8px !important; color: #6b7280 !important;
    text-transform: uppercase !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stSelectbox"] > div > div {
    background: #ffffff !important;
    border: 1.5px solid #e5e7eb !important;
    border-radius: 10px !important;
    font-size: 14px !important;
    font-family: 'Inter', sans-serif !important;
}
 
/* Bouton Analyser */
div.sa-analyse-btn button[kind="primary"],
div.sa-analyse-btn button[kind="secondary"] {
    background: #2563eb !important;
    color: #fff !important;
    border: none !important;
    border-radius: 999px !important;
    font-size: 15px !important;
    font-weight: 600 !important;
    font-family: 'Inter', sans-serif !important;
    padding: 12px 48px !important;
    height: auto !important;
    box-shadow: 0 2px 8px rgba(37,99,235,0.28) !important;
    transition: background 0.15s !important;
}
div.sa-analyse-btn button:hover {
    background: #1d4ed8 !important;
}
div.sa-analyse-btn button:disabled {
    background: #93c5fd !important;
    box-shadow: none !important;
}
 
/* Bouton Supprimer */
div.sa-remove-btn button {
    background: #fee2e2 !important;
    color: #dc2626 !important;
    border: none !important;
    border-radius: 8px !important;
    font-size: 13px !important;
    font-weight: 600 !important;
    font-family: 'Inter', sans-serif !important;
    padding: 6px 14px !important;
    height: auto !important;
    box-shadow: none !important;
}
div.sa-remove-btn button:hover { background: #fecaca !important; }
 
/* Preview image */
.sa-preview-wrap {
    background: #fff;
    border: 1.5px solid #e5e7eb;
    border-radius: 14px;
    overflow: hidden;
    margin-bottom: 16px;
}
.sa-preview-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 16px;
    border-top: 1px solid #f3f4f6;
    font-family: 'Inter', sans-serif;
}
.sa-preview-name { font-size: 13px; font-weight: 500; color: #374151; }
.sa-preview-size { font-size: 12px; color: #9ca3af; }
 
.sa-footer {
    text-align: center; padding: 24px 0 0px;
    font-size: 12px; color: #9ca3af;
    font-family: 'Inter', sans-serif;
}
</style>
"""
 
_UPLOADER_CSS = """
<style>
/* ── Conteneur principal ── */
[data-testid="stFileUploader"] section {
    background: #ffffff !important;
    border: 2px dashed #d1d5db !important;
    border-radius: 16px !important;
    padding: 70px 60px !important;
    text-align: center !important;
    transition: border-color .2s, background .2s !important;
    cursor: pointer !important;
}
[data-testid="stFileUploader"] section:hover {
    border-color: #2563eb !important;
    background: #eff6ff !important;
}
 
/* ── Icône ── */
[data-testid="stFileUploaderDropzoneInstructions"] svg {
    width: 28px !important;
    height: 28px !important;
    color: #2563eb !important;
    padding: 14px !important;
    background: #eff6ff !important;
    border-radius: 50% !important;
    box-sizing: content-box !important;
    margin-bottom: 8px !important;
    center: true !important;
}
 
/* ── Texte principal ── */
[data-testid="stFileUploaderDropzoneInstructions"] span {
    font-family: 'Inter', sans-serif !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    color: #111827 !important;
    display: block !important;
    margin-bottom: 6px !important;
}
 
/* ── Sous-texte ── */
[data-testid="stFileUploaderDropzoneInstructions"] small {
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
    color: #9ca3af !important;
}
 
/* ── Bouton Parcourir ── */
[data-testid="stFileUploaderDropzone"] button {
    background: #2563eb !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 999px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    padding: 10px 28px !important;
    height: auto !important;
    margin-top: 16px !important;
    box-shadow: 0 2px 8px rgba(37,99,235,.28) !important;
    transition: background .15s !important;
}
[data-testid="stFileUploaderDropzone"] button:hover {
    background: #1d4ed8 !important;
}
 
/* ── Masquer le label du file_uploader ── */
[data-testid="stFileUploader"] label { display: none !important; }
</style>
"""

MATIERES = [
    "Détection auto", "Physique", "Chimie", "Biologie",
    "Mathématiques", "Histoire", "Géographie", "Philosophie",
    "Informatique", "Langues", "Droit", "Économie",
]
NOTE_TYPE_MAP = {
    "Physique": "science", "Chimie": "science", "Biologie": "science",
    "Mathématiques": "math", "Histoire": "history", "Géographie": "history",
    "Informatique": "science", "Langues": "language",
    "Droit": "law", "Économie": "law",
}
DIFFICULTES = ["Débutant", "Intermédiaire", "Avancé"]


def render():
    st.markdown(_PAGE_CSS, unsafe_allow_html=True)

    # ── Hero ──────────────────────────────────────────────────────────
    st.markdown("""
    <div class="sa-hero">
        <h1>Analyse Intelligente</h1>
        <p>Transformez vos photos de cours en fiches de révision.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Upload card ───────────────────────────────────────────────────
    st.markdown(_UPLOADER_CSS, unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "Parcourir",
        type=["jpg", "jpeg", "png", "webp"],
        label_visibility="collapsed",
    )

    # Aperçu si fichier uploadé
    if uploaded:
        st.markdown('<div class="sa-preview">', unsafe_allow_html=True)
        st.image(uploaded, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Dropdowns ─────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        matiere = st.selectbox("MATIÈRE", MATIERES)
    with col2:
        difficulte = st.selectbox("DIFFICULTÉ", DIFFICULTES, index=1)

    note_type = NOTE_TYPE_MAP.get(matiere) if matiere != "Détection auto" else None
    n_cards   = {"Débutant": 5, "Intermédiaire": 10, "Avancé": 15}[difficulte]
    n_quiz    = {"Débutant": 3, "Intermédiaire": 5,  "Avancé": 10}[difficulte]

    # ── Bouton Analyser ───────────────────────────────────────────────
    st.markdown('<div class="sa-btn-wrap">', unsafe_allow_html=True)
    go = st.button("Analyser", disabled=uploaded is None, use_container_width=False)
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Pipeline ──────────────────────────────────────────────────────
    # if go and uploaded:
    #     img_bytes = uploaded.read()
    #     prog_slot = st.empty()
    #     try:
    #         job_id = api_client.start_generation(
    #             img_bytes, uploaded.name, n_cards, n_quiz, note_type
    #         )
    #         result = None
    #         for event in api_client.stream_progress(job_id):
    #             if event.get("status") == "done":
    #                 result = event.get("result")
    #                 with prog_slot.container():
    #                     progress_comp.render("done", 100, elapsed=event.get("elapsed"))
    #                 break
    #             with prog_slot.container():
    #                 progress_comp.render(
    #                     event.get("step", ""),
    #                     event.get("pct", 0),
    #                     event.get("detail", ""),
    #                 )
    #         if result:
    #             prog_slot.empty()
    #             st.session_state["current_result"] = result
    #             if result not in st.session_state.get("history", []):
    #                 st.session_state.setdefault("history", []).append(result)

    #     except api_client.APIError as e:
    #         prog_slot.empty()
    #         st.error(f"❌ {e}")
    #         st.info("Vérifiez que le serveur est lancé : `python run.py`")

    # ── Résultat ──────────────────────────────────────────────────────
    result = st.session_state.get("current_result")
    if result:
        st.divider()
        tab1, tab2, tab3 = st.tabs([
            "📋 Fiche",
            f"🃏 Flashcards ({len(result.get('flashcards', []))})",
            f"📝 Quiz ({len(result.get('quiz', []))} questions)",
        ])
        with tab1:
            st.write(f"### {result.get('title', 'Titre inconnu')}")
            #knowledge_card.render(result)
        with tab2:
            st.write(f"Résumé : {result.get('summary', 'Aucun résumé disponible.')}")
            #flashcard_viewer.render(result.get("flashcards", []))
        with tab3:
            st.write("Test") #TODO: afficher les questions de quiz
            #quiz_viewer.render(result.get("quiz", []))

    # ── Footer ────────────────────────────────────────────────────────
    st.markdown("""
    <div class="sa-footer">
        © 2024 StudyAI — Propulsé par LLM Local &amp; EasyOCR
    </div>
    """, unsafe_allow_html=True)