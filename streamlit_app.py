# streamlit_app.py
import os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st

st.set_page_config(
    page_title = "StudyAI",
    page_icon  = "🎓",
    layout     = "wide",
    initial_sidebar_state = "collapsed",
)

from app.components.header import render as render_header


# ── Session state ────────────────────────────────────────────────────
st.session_state.setdefault("history",         [])
st.session_state.setdefault("current_result",  None)
st.session_state.setdefault("default_n_cards", 10)
st.session_state.setdefault("default_n_quiz",  5)

# ── Header + routing ─────────────────────────────────────────────────
page = render_header()   # retourne la page courante ("accueil", "quiz", etc.)

# ── Pages ─────────────────────────────────────────────────────────────
if page == "stats":
    st.header("📊 Stats")
    st.info("Bientôt disponible.")

elif page == "flashcards":
    result = st.session_state.get("current_result")
    if result:
        st.write("### 🃏 Flashcards générées")
        #flashcard_viewer.render(result.get("flashcards", []))
    else:
        st.info("Générez d'abord une fiche depuis l'accueil.")

elif page == "quiz":
    result = st.session_state.get("current_result")
    if result:
        st.write("### 📝 Quiz généré")
        #quiz_viewer.render(result.get("quiz", []))
    else:
        st.info("Générez d'abord une fiche depuis l'accueil.")

else:  # accueil
    st.header("📸 Générer une fiche")

    col_upload, col_params = st.columns([2, 1])

    with col_upload:
        uploaded = st.file_uploader(
            "Photo des notes",
            type = ["jpg", "jpeg", "png", "webp"],
        )
        if uploaded:
            st.image(uploaded, use_container_width=True)

    with col_params:
        st.markdown("#### Paramètres")
        note_type = st.selectbox(
            "Type de notes",
            ["Détection auto", "science", "math", "history", "language", "law"],
        )
        note_type_val = None if note_type == "Détection auto" else note_type
        n_cards = st.slider("Flashcards", 3, 30, st.session_state["default_n_cards"])
        n_quiz  = st.slider("Questions quiz", 3, 20, st.session_state["default_n_quiz"])
        go      = st.button("🚀 Générer", type="primary",
                             disabled=uploaded is None, use_container_width=True)

    # if go and uploaded:
    #     img_bytes = uploaded.read()
    #     prog_box  = st.empty()
    #     try:
    #         job_id = api_client.start_generation(
    #             img_bytes, uploaded.name, n_cards, n_quiz, note_type_val
    #         )
    #         result = None
    #         for event in api_client.stream_progress(job_id):
    #             if event.get("status") == "done":
    #                 result = event.get("result")
    #                 with prog_box.container():
    #                     progress.render("done", 100, elapsed=event.get("elapsed"))
    #                 break
    #             with prog_box.container():
    #                 progress.render(event.get("step",""), event.get("pct",0),
    #                                 event.get("detail",""))
    #         if result:
    #             prog_box.empty()
    #             st.session_state["current_result"] = result
    #             if result not in st.session_state["history"]:
    #                 st.session_state["history"].append(result)
    #     except api_client.APIError as e:
    #         prog_box.empty()
    #         st.error(f"Erreur : {e}")

    # result = st.session_state.get("current_result")
    # if result:
    #     st.divider()
    #     tab1, tab2, tab3 = st.tabs([
    #         "📋 Fiche",
    #         f"🃏 Flashcards ({len(result.get('flashcards',[]))})",
    #         f"📝 Quiz ({len(result.get('quiz',[]))} questions)",
    #     ])
    #     with tab1:
    #         knowledge_card.render(result)
    #     with tab2:
    #         flashcard_viewer.render(result.get("flashcards", []))
    #     with tab3:
    #         quiz_viewer.render(result.get("quiz", []))