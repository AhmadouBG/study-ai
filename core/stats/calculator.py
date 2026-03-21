# core/stats/calculator.py
# Calcul des métriques via MongoDB Aggregation Pipeline.
# Appelé uniquement sur cache miss — résultat mis en cache 5min.

from datetime import datetime, timedelta
from shared.models_stats import StatsResult, WeakPoint


# Heuristique : 1 fiche créée manuellement = ~45 min de travail
MANUAL_MINUTES_PER_CARD = 45


async def compute_all(db, session_id: str) -> StatsResult:
    """
    Agrège tous les events du session_id en métriques complètes.
    Retourne un StatsResult prêt à sérialiser.
    """
    metrics    = await _compute_metrics(db, session_id)
    weaknesses = await _detect_weaknesses(db, session_id)

    return StatsResult(
        session_id        = session_id,
        weaknesses        = weaknesses,
        **metrics,
    )


# ---------------------------------------------------------------------------
# Métriques de base
# ---------------------------------------------------------------------------

async def _compute_metrics(db, session_id: str) -> dict:

    # ── 1. Fiches créées ─────────────────────────────────────────────
    n_cards = await db.events.count_documents({
        "session_id": session_id,
        "event_type": "card_created",
    })

    # ── 2. Concepts maîtrisés ────────────────────────────────────────
    # Définition : flashcard marquée "known" ≥ 2 fois dans les 7 derniers jours
    # (inspiré de la répétition espacée — 2 succès consécutifs = maîtrisé)
    pipeline_mastered = [
        {"$match": {
            "session_id":    session_id,
            "event_type":    "flashcard_reviewed",
            "payload.known": True,
            "timestamp":     {"$gte": datetime.utcnow() - timedelta(days=7)},
        }},
        {"$group": {
            "_id":   "$payload.card_id",
            "count": {"$sum": 1},
        }},
        {"$match": {"count": {"$gte": 2}}},
        {"$count": "mastered"},
    ]
    mastered_res = await db.events.aggregate(pipeline_mastered).to_list(1)
    n_mastered   = mastered_res[0]["mastered"] if mastered_res else 0

    # ── 3. Statistiques quiz ─────────────────────────────────────────
    pipeline_quiz = [
        {"$match": {
            "session_id": session_id,
            "event_type": "quiz_answered",
        }},
        {"$group": {
            "_id":         None,
            "total":       {"$sum": 1},
            "correct":     {"$sum": {"$cond": ["$payload.correct", 1, 0]}},
            "avg_time_ms": {"$avg": "$payload.time_spent_ms"},
        }},
    ]
    quiz_res = await db.events.aggregate(pipeline_quiz).to_list(1)

    if quiz_res:
        q = quiz_res[0]
        total_q   = q["total"]
        correct_q = q["correct"]
        avg_score = round(correct_q / total_q * 100, 1) if total_q else 0.0
        avg_ms    = int(q.get("avg_time_ms") or 0)
    else:
        total_q = correct_q = avg_ms = 0
        avg_score = 0.0

    # ── 4. Temps gagné ───────────────────────────────────────────────
    # Temps réel passé à générer les fiches
    elapsed_res = await db.events.aggregate([
        {"$match": {
            "session_id": session_id,
            "event_type": "card_created",
        }},
        {"$group": {
            "_id":   None,
            "total": {"$sum": "$payload.elapsed_sec"},
        }},
    ]).to_list(1)

    elapsed_sec   = elapsed_res[0]["total"] if elapsed_res else 0.0
    time_saved    = n_cards * MANUAL_MINUTES_PER_CARD - elapsed_sec / 60
    time_saved_min = round(max(0.0, time_saved), 1)

    return {
        "cards_created":     n_cards,
        "concepts_mastered": n_mastered,
        "quiz_avg_score":    avg_score,
        "avg_answer_ms":     avg_ms,
        "time_saved_min":    time_saved_min,
        "total_questions":   total_q,
        "correct_answers":   correct_q,
    }


# ---------------------------------------------------------------------------
# Détection des points faibles
# ---------------------------------------------------------------------------

_TIPS = {
    "definition": "Révisez les définitions avec les flashcards avant de refaire le quiz.",
    "formula":    "Entraînez-vous à écrire les formules de mémoire, sans aide.",
    "concept":    "Relisez le résumé de la fiche et les connexions entre concepts.",
    "application":"La théorie est comprise — faites des exercices d'application pratique.",
}

# Seuil : questions qui prennent >15s = hésitation significative
SLOW_THRESHOLD_MS = 15_000


async def _detect_weaknesses(db, session_id: str) -> list[WeakPoint]:
    """
    Analyse les 100 dernières réponses quiz pour détecter les patterns d'erreur.

    Logique :
      - Fenêtre glissante des 100 dernières réponses (récence)
      - Groupement par catégorie × note_type × difficulté
      - Point faible = taux d'erreur > 40% avec ≥ 3 questions vues
      - Sévérité : >70% critical, >55% high, reste moderate
      - Facteur temps : réponse >15s = hésitation (mauvaise maîtrise même si correct)
    """
    pipeline = [
        {"$match": {
            "session_id": session_id,
            "event_type": "quiz_answered",
        }},
        # Fenêtre glissante — les 100 plus récentes
        {"$sort":  {"timestamp": -1}},
        {"$limit": 100},
        # Grouper par catégorie × matière × difficulté
        {"$group": {
            "_id": {
                "category":  "$payload.category",
                "note_type": "$payload.note_type",
                "difficulty":"$payload.difficulty",
            },
            "total":       {"$sum": 1},
            "errors":      {"$sum": {"$cond": ["$payload.correct", 0, 1]}},
            "avg_time_ms": {"$avg": "$payload.time_spent_ms"},
        }},
        # Calculer le taux d'erreur
        {"$addFields": {
            "error_rate": {"$divide": ["$errors", "$total"]},
        }},
        # Garder seulement les points faibles réels
        {"$match": {
            "total":      {"$gte": 3},      # assez de données pour être fiable
            "error_rate": {"$gte": 0.40},   # >40% d'erreurs
        }},
        {"$sort":  {"error_rate": -1}},
        {"$limit": 5},                      # top 5 points faibles
    ]

    results    = await db.events.aggregate(pipeline).to_list(10)
    weaknesses = []

    for r in results:
        rate = r["error_rate"]
        avg_ms = int(r.get("avg_time_ms") or 0)

        if rate >= 0.70:   severity = "critical"
        elif rate >= 0.55: severity = "high"
        else:              severity = "moderate"

        category = r["_id"]["category"]
        slow     = avg_ms > SLOW_THRESHOLD_MS
        tip      = _TIPS.get(category, "Concentrez-vous sur cette section.")
        if slow:
            tip += " Vos temps de réponse longs suggèrent une hésitation — la répétition espacée aidera."

        weaknesses.append(WeakPoint(
            category   = category,
            note_type  = r["_id"]["note_type"],
            difficulty = r["_id"]["difficulty"],
            error_rate = round(rate * 100, 1),
            total_seen = r["total"],
            severity   = severity,
            slow       = slow,
            tip        = tip,
        ))

    return weaknesses