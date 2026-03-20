# shared/models.py
# Modèles de données partagés entre core/ et api/
# Aucune dépendance vers core/ ou api/ — ce fichier est la base commune.

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


# ---------------------------------------------------------------------------
# Domaine ML
# ---------------------------------------------------------------------------

@dataclass
class Flashcard:
    front:    str
    back:     str
    category: str = "concept"   # concept | definition | formula | example
    hint:     str = ""


@dataclass
class QuizQuestion:
    question:      str
    choices:       list[str]    # toujours 4 choix
    correct_index: int          # 0-3
    explanation:   str
    difficulty:    str = "medium"   # easy | medium | hard
    category:      str = "concept"


@dataclass
class KnowledgeStructure:
    title:        str
    summary:      str
    note_type:    str                   # science | math | history | language | law | generic
    key_concepts: list[str]             = field(default_factory=list)
    definitions:  dict[str, str]        = field(default_factory=dict)
    formulas:     list[str]             = field(default_factory=list)
    examples:     list[str]             = field(default_factory=list)
    connections:  list[str]             = field(default_factory=list)


@dataclass
class StudyCard:
    """Résultat complet du pipeline — ce que l'API retourne au frontend."""
    knowledge:    KnowledgeStructure
    flashcards:   list[Flashcard]       = field(default_factory=list)
    quiz:         list[QuizQuestion]    = field(default_factory=list)
    source_image: str                   = ""
    elapsed_sec:  float                 = 0.0
    from_cache:   bool                  = False
    created_at:   str                   = field(default_factory=lambda: datetime.now().isoformat())

    # Accès rapides
    @property
    def title(self) -> str:
        return self.knowledge.title

    @property
    def note_type(self) -> str:
        return self.knowledge.note_type

    def to_dict(self) -> dict:
        """Sérialisation complète pour MongoDB ou réponse JSON, convert object to json"""
        return {
            "title":       self.title,
            "note_type":   self.note_type,
            "created_at":  self.created_at,
            "elapsed_sec": self.elapsed_sec,
            "from_cache":  self.from_cache,
            "knowledge": {
                "summary":      self.knowledge.summary,
                "key_concepts": self.knowledge.key_concepts,
                "definitions":  self.knowledge.definitions,
                "formulas":     self.knowledge.formulas,
                "examples":     self.knowledge.examples,
                "connections":  self.knowledge.connections,
            },
            "flashcards": [
                {"front": c.front, "back": c.back,
                 "category": c.category, "hint": c.hint}
                for c in self.flashcards
            ],
            "quiz": [
                {"question":      q.question,
                 "choices":       q.choices,
                 "correct_index": q.correct_index,
                 "explanation":   q.explanation,
                 "difficulty":    q.difficulty,
                 "category":      q.category}
                for q in self.quiz
            ],
        }


# ---------------------------------------------------------------------------
# Domaine API (jobs)
# ---------------------------------------------------------------------------

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE    = "done"
    ERROR   = "error"

# REDIS A AJOUTER PLUTARD POUR STOCKER LES JOBS EN COURS, AVEC LEUR ID, STATUS, RESULTAT, ETC.
@dataclass
class Job:
    id:         str
    status:     JobStatus           = JobStatus.PENDING
    step:       str                 = "queued"
    pct:        int                 = 0
    detail:     str                 = ""
    result:     dict | None         = None
    error:      str | None          = None
    from_cache: bool                = False
    elapsed:    float               = 0.0
    created_at: str                 = field(default_factory=lambda: datetime.now().isoformat())

    def to_progress_event(self) -> dict:
        """Format pour les SSE (Server-Sent Events)."""
        payload = {
            "job_id": self.id,
            "status": self.status,
            "step":   self.step,
            "pct":    self.pct,
            "detail": self.detail,
        }
        if self.status == JobStatus.DONE:
            payload["result"]     = self.result
            payload["elapsed"]    = self.elapsed
            payload["from_cache"] = self.from_cache
        if self.status == JobStatus.ERROR:
            payload["error"] = self.error
        return payload