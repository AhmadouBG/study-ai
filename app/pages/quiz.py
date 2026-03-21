# app/pages/quiz.py

import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

* { font-family: 'Inter', sans-serif; }
[data-testid="stAppViewContainer"] { background: #f3f4f6 !important; }
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
    max-width: 720px !important;
    padding-left: 24px !important; padding-right: 24px !important;
    margin: 0 auto !important;
}

/* Hero */
.qz-hero { text-align:center; padding:36px 0 28px; }
.qz-hero h1 { font-size:30px; font-weight:800; color:#111827; margin:0 0 6px; letter-spacing:-.5px; }
.qz-hero p  { font-size:15px; color:#6b7280; margin:0; }

/* ── Bloc unique — tout dedans ── */
.qz-card {
    background: #fff;
    border-radius: 20px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,.06), 0 4px 16px rgba(0,0,0,.04);
    margin-bottom: 20px;
}

/* Header */
.qz-card-header {
    display:flex; align-items:center; justify-content:space-between;
    padding: 24px 28px 12px;
}
.qz-subject {
    font-size:12px; font-weight:700; letter-spacing:1.2px;
    color:#2563eb; text-transform:uppercase;
}
.qz-counter { font-size:14px; color:#9ca3af; font-weight:500; }

/* Progress */
.qz-progress-track {
    height:4px; background:#e5e7eb;
    margin: 0 28px 22px; border-radius:99px; overflow:hidden;
}
.qz-progress-fill { height:100%; background:#2563eb; border-radius:99px; transition:width .4s; }

/* Question */
.qz-question {
    font-size:17px; font-weight:600; color:#111827;
    line-height:1.55; padding: 0 28px 20px;
}

/* Options */
.qz-options { display:flex; flex-direction:column; gap:0; padding: 0 28px; }

.qz-opt {
    display:flex; align-items:center; justify-content:space-between;
    padding: 14px 16px;
    border-radius: 12px;
    border: 1.5px solid #e5e7eb;
    background: #fff;
    font-size: 15px; font-weight: 500; color: #374151;
    cursor: pointer;
    transition: border-color .15s, background .15s;
    margin-bottom: 10px;
    text-align: left; width: 100%;
    line-height: 1.4;
}
.qz-opt:hover { border-color:#2563eb; background:#f0f7ff; color:#1d4ed8; }
.qz-opt-correct {
    border-color: #4ade80 !important; background: #f0fdf4 !important; color: #16a34a !important;
}
.qz-opt-wrong {
    border-color: #f87171 !important; background: #fff5f5 !important; color: #dc2626 !important;
}
.qz-opt-disabled {
    color: #9ca3af !important; border-color: #f3f4f6 !important;
    background: #fff !important; cursor: default !important;
}
.qz-opt-icon { font-size:15px; flex-shrink:0; margin-left:8px; }

/* Explication */
.qz-explanation {
    margin: 6px 28px 20px;
    background: #f0f7ff;
    border-radius: 10px;
    padding: 14px 16px;
    font-size: 14px; color: #1e40af; line-height: 1.6;
}
.qz-explanation strong {
    display:block; font-size:11px; font-weight:700;
    letter-spacing:.8px; text-transform:uppercase;
    color:#2563eb; margin-bottom:5px;
}

/* ── Nav (Précédent / Suivant) à l'intérieur du bloc ── */
.qz-nav {
    display: flex; align-items:center; justify-content:space-between;
    padding: 16px 28px 24px;
    border-top: 1px solid #f3f4f6;
    margin-top: 4px;
    gap: 12px;
}
.qz-btn {
    flex: 1;
    padding: 13px 0;
    border-radius: 12px;
    font-size: 15px; font-weight: 600;
    cursor: pointer; border: none;
    transition: background .15s, opacity .15s;
    font-family: 'Inter', sans-serif;
}
.qz-btn-prev {
    background: #f3f4f6; color: #374151;
    border: 1.5px solid #e5e7eb !important;
}
.qz-btn-prev:hover:not(:disabled) { background:#e5e7eb; }
.qz-btn-next {
    background: #111827; color: #fff;
}
.qz-btn-next:hover:not(:disabled) { background:#1f2937; }
.qz-btn:disabled { opacity:.35; cursor:not-allowed; }

/* Score final */
.qz-score-card {
    background:#fff; border-radius:20px;
    padding:52px 32px; text-align:center;
    box-shadow:0 1px 4px rgba(0,0,0,.06), 0 4px 16px rgba(0,0,0,.04);
}
.qz-score-circle {
    width:96px; height:96px; border-radius:50%;
    background:#eff6ff; border:4px solid #2563eb;
    display:flex; align-items:center; justify-content:center;
    margin:0 auto 20px; font-size:26px; font-weight:800; color:#2563eb;
}
.qz-score-label { font-size:22px; font-weight:800; color:#111827; margin-bottom:8px; }
.qz-score-sub   { font-size:15px; color:#6b7280; }
div.qz-restart-btn [data-testid="stButton"] button {
    background:#111827 !important; color:#fff !important;
    border:none !important; border-radius:12px !important;
    font-size:15px !important; font-weight:700 !important;
    padding:14px 0 !important; width:100% !important;
    height:auto !important; box-shadow:none !important;
}

/* ── Cacher le radio Streamlit (utilisé uniquement pour capturer les clics) ── */
div[data-testid="stRadio"] {
    position:absolute !important; opacity:0 !important;
    pointer-events:none !important; height:0 !important; overflow:hidden !important;
}
/* ── Cacher les boutons Streamlit de navigation ── */
div.qz-hidden-nav { position:absolute !important; opacity:0 !important;
    pointer-events:none !important; height:0 !important; overflow:hidden !important; }
</style>
"""

DEMO_QUESTIONS = [
    {
        "question": "Quelle loi stipule que l'entropie d'un système isolé ne peut qu'augmenter ?",
        "choices": ["1er principe", "2e principe", "3e principe", "Loi de Boyle"],
        "correct_index": 1,
        "explanation": "Le 2e principe de la thermodynamique énonce que l'entropie d'un système isolé ne peut qu'augmenter ou rester constante.",
        "category": "Thermodynamique",
    },
    {
        "question": "Quelle est l'unité de la pression dans le système international ?",
        "choices": ["Joule", "Newton", "Pascal", "Bar"],
        "correct_index": 2,
        "explanation": "Le Pascal (Pa) est l'unité SI de pression, équivalant à 1 N/m².",
        "category": "Thermodynamique",
    },
    {
        "question": "Que représente le 1er principe de la thermodynamique ?",
        "choices": ["La conservation de l'énergie", "L'augmentation de l'entropie",
                    "L'équilibre thermique", "Le zéro absolu"],
        "correct_index": 0,
        "explanation": "Le 1er principe est la loi de conservation de l'énergie : l'énergie totale d'un système isolé est constante.",
        "category": "Thermodynamique",
    },
]


def _init():
    st.session_state.setdefault("qz_index",    0)
    st.session_state.setdefault("qz_answered", {})
    st.session_state.setdefault("qz_done",     False)

def _reset():
    st.session_state["qz_index"]    = 0
    st.session_state["qz_answered"] = {}
    st.session_state["qz_done"]     = False


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    _init()

    result    = st.session_state.get("current_result")
    questions = (result.get("quiz", DEMO_QUESTIONS) if result else DEMO_QUESTIONS) or DEMO_QUESTIONS
    subject   = (result.get("title") or "Thermodynamique").upper() if result else "THERMODYNAMIQUE"

    total   = len(questions)
    idx     = st.session_state["qz_index"]
    answers = st.session_state["qz_answered"]

    # ── Hero ──────────────────────────────────────────────────────────
    st.markdown("""
<div class="qz-hero">
    <h1>Quiz</h1>
    <p>Teste tes connaissances</p>
</div>
""", unsafe_allow_html=True)

    # ── Score final ───────────────────────────────────────────────────
    if st.session_state["qz_done"]:
        def _ci(q): return q["correct_index"] if isinstance(q, dict) else q.correct_index
        correct = sum(1 for i, q in enumerate(questions) if answers.get(i) == _ci(q))
        pct = round(correct / total * 100)
        emoji = "🎉" if pct >= 80 else "👍" if pct >= 50 else "📚"
        msg   = "Excellent !" if pct >= 80 else "Bien joué !" if pct >= 50 else "Continue à réviser !"

        st.markdown(f"""
<div class="qz-score-card">
    <div class="qz-score-circle">{pct}%</div>
    <div class="qz-score-label">{emoji} {msg}</div>
    <div class="qz-score-sub">{correct} bonne(s) réponse(s) sur {total}</div>
</div>
""", unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.markdown('<div class="qz-restart-btn">', unsafe_allow_html=True)
        if st.button("🔄 Recommencer", key="qz_restart", use_container_width=True):
            _reset(); st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # ── Données de la question ────────────────────────────────────────
    q           = questions[idx]
    q_text      = q["question"]      if isinstance(q, dict) else q.question
    choices     = q["choices"]       if isinstance(q, dict) else q.choices
    correct_idx = q["correct_index"] if isinstance(q, dict) else q.correct_index
    explanation = q.get("explanation","") if isinstance(q,dict) else getattr(q,"explanation","")
    category    = q.get("category", subject) if isinstance(q,dict) else subject

    answered    = idx in answers
    chosen      = answers.get(idx)
    pct_fill    = round((idx + (1 if answered else 0)) / total * 100)
    is_last     = idx == total - 1

    # ── Construire les options en HTML ────────────────────────────────
    opts_html = ""
    for i, choice in enumerate(choices):
        if answered:
            if i == correct_idx:
                cls  = "qz-opt qz-opt-correct"
                icon = '<span class="qz-opt-icon">✓</span>'
            elif i == chosen:
                cls  = "qz-opt qz-opt-wrong"
                icon = '<span class="qz-opt-icon">✕</span>'
            else:
                cls  = "qz-opt qz-opt-disabled"
                icon = ""
            opts_html += f"""
<button class="{cls}" disabled>
    <span>{choice}</span>{icon}
</button>"""
        else:
            # data-val permet au JS d'identifier le choix
            opts_html += f"""
<button class="qz-opt" data-val="{i}"
    onclick="document.getElementById('qz_opt_trigger_{idx}_{i}').click()">
    <span>{choice}</span>
</button>"""

    # Explication
    expl_html = ""
    if answered and explanation:
        expl_html = f"""
<div class="qz-explanation">
    <strong>Explication</strong>
    {explanation}
</div>"""

    # Boutons nav
    prev_disabled = "disabled" if idx == 0    else ""
    next_disabled = "disabled" if not answered else ""
    next_label    = "Voir les résultats" if is_last else "Suivant →"

    nav_html = f"""
<div class="qz-nav">
    <button class="qz-btn qz-btn-prev" {prev_disabled}
        onclick="document.getElementById('qz_prev_trigger').click()">
        ← Précédent
    </button>
    <button class="qz-btn qz-btn-next" {next_disabled}
        onclick="document.getElementById('qz_next_trigger').click()">
        {next_label}
    </button>
</div>"""

    # ── Rendu du bloc complet ─────────────────────────────────────────
    st.markdown(f"""
<div class="qz-card">
    <div class="qz-card-header">
        <span class="qz-subject">{category.upper()}</span>
        <span class="qz-counter">{idx + 1} / {total}</span>
    </div>
    <div class="qz-progress-track">
        <div class="qz-progress-fill" style="width:{pct_fill}%"></div>
    </div>
    <div class="qz-question">{q_text}</div>
    <div class="qz-options">
        {opts_html}
    </div>
    {expl_html}
    {nav_html}
</div>
""", unsafe_allow_html=True)

    # ── Boutons Streamlit invisibles (déclenchés par le HTML) ─────────
    # Options
    if not answered:
        st.markdown('<div class="qz-hidden-nav">', unsafe_allow_html=True)
        for i in range(len(choices)):
            if st.button(f"_opt_{i}", key=f"qz_opt_trigger_{idx}_{i}"):
                st.session_state["qz_answered"][idx] = i
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # Précédent
    st.markdown('<div class="qz-hidden-nav">', unsafe_allow_html=True)
    if st.button("_prev", key="qz_prev_trigger", disabled=(idx == 0)):
        st.session_state["qz_index"] -= 1
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    # Suivant / Terminer
    st.markdown('<div class="qz-hidden-nav">', unsafe_allow_html=True)
    if st.button("_next", key="qz_next_trigger", disabled=not answered):
        if is_last:
            st.session_state["qz_done"] = True
        else:
            st.session_state["qz_index"] += 1
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)