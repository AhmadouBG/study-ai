# shared/models_stats.py
# Modèles de données pour le module stats.
# Deux collections MongoDB :
#   events          — append-only, TTL 30 jours, source de vérité
#   stats_snapshots — pré-calculé, invalidé à chaque nouvel event

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


# ---------------------------------------------------------------------------
# Types d'événements
# ---------------------------------------------------------------------------

class EventType(str, Enum):
    CARD_CREATED       = "card_created"
    QUIZ_ANSWERED      = "quiz_answered"
    #FLASHCARD_REVIEWED = "flashcard_reviewed"


# ---------------------------------------------------------------------------
# Payloads
# ---------------------------------------------------------------------------

@dataclass
class CardCreatedPayload:
    card_id:     str
    note_type:   str        # science | math | history | language | law | generic
    n_concepts:  int
    n_formulas:  int
    elapsed_sec: float      # temps réel de génération


@dataclass
class QuizAnsweredPayload:
    question_idx:  int
    question_text: str
    category:      str      # concept | definition | formula | application
    note_type:     str
    difficulty:    str      # easy | medium | hard
    correct:       bool
    time_spent_ms: int      # mesuré côté frontend (du rendu de la question au clic)


@dataclass
class FlashcardReviewedPayload:
    card_id:   str
    note_type: str
    known:     bool         # True = maîtrisé, False = à revoir


# ---------------------------------------------------------------------------
# Document Event (stocké dans MongoDB)
# ---------------------------------------------------------------------------

@dataclass
class Event:
    session_id: str
    event_type: EventType
    payload:    dict
    timestamp:  datetime = field(default_factory=datetime.utcnow)

    def to_doc(self) -> dict:
        return {
            "session_id": self.session_id,
            "event_type": self.event_type,
            "payload":    self.payload,
            "timestamp":  self.timestamp,
        }


# ---------------------------------------------------------------------------
# Métriques calculées (retournées par GET /stats)
# ---------------------------------------------------------------------------

@dataclass
class WeakPoint:
    category:   str
    note_type:  str
    difficulty: str
    error_rate: float       # 0.0 → 1.0
    total_seen: int
    severity:   str         # critical | high | moderate
    slow:       bool        # temps de réponse anormalement long
    tip:        str         # conseil personnalisé


@dataclass
class StatsResult:
    session_id:       str
    cards_created:    int
    concepts_mastered: int
    quiz_avg_score:   float     # pourcentage 0-100
    avg_answer_ms:    int       # temps moyen de réponse en ms
    time_saved_min:   float     # estimation du temps gagné
    total_questions:  int
    correct_answers:  int
    weaknesses:       list[WeakPoint] = field(default_factory=list)
    computed_at:      str = field(default_factory=lambda: datetime.utcnow().isoformat())
    from_cache:       bool = False

    def to_dict(self) -> dict:
        return {
            "session_id":        self.session_id,
            "cards_created":     self.cards_created,
            "concepts_mastered": self.concepts_mastered,
            "quiz_avg_score":    self.quiz_avg_score,
            "avg_answer_ms":     self.avg_answer_ms,
            "time_saved_min":    self.time_saved_min,
            "total_questions":   self.total_questions,
            "correct_answers":   self.correct_answers,
            "weaknesses": [
                {
                    "category":   w.category,
                    "note_type":  w.note_type,
                    "difficulty": w.difficulty,
                    "error_rate": w.error_rate,
                    "total_seen": w.total_seen,
                    "severity":   w.severity,
                    "slow":       w.slow,
                    "tip":        w.tip,
                }
                for w in self.weaknesses
            ],
            "computed_at": self.computed_at,
            "from_cache":  self.from_cache,
        }