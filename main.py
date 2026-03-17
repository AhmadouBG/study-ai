# main.py
# Point d'entrée unique du projet.
#
# Usages :
#   python main.py serve              → lance l'API FastAPI
#   python main.py run photo.jpg      → pipeline CLI direct
#   python main.py run photo.jpg 15 8 → avec n_cards=15, n_quiz=8

import sys


def serve():
    """Lance le serveur FastAPI avec uvicorn."""
    try:
        import uvicorn
    except ImportError:
        print("❌ uvicorn non installé. Lancez : pip install uvicorn")
        sys.exit(1)
    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, reload=True)


def run_cli():
    """Lance le pipeline directement sur une image (sans serveur)."""
    if len(sys.argv) < 3:
        print("Usage : python main.py run <image> [n_cards] [n_quiz] [note_type]")
        print("        python main.py run photo.jpg 10 5 science")
        sys.exit(1)

    from core.pipeline import run

    image     = sys.argv[2]
    n_cards   = int(sys.argv[3])  if len(sys.argv) > 3 else 10
    n_quiz    = int(sys.argv[4])  if len(sys.argv) > 4 else 5
    note_type = sys.argv[5]       if len(sys.argv) > 5 else None

    card = run(image, n_cards=n_cards, n_quiz=n_quiz, note_type=note_type)

    print(f"\n{'─'*50}")
    print(f"📋 {card.title}")
    print(f"{'─'*50}")
    print(f"Résumé : {card.knowledge.summary}\n")
    for p in card.knowledge.key_concepts:
        print(f"  • {p}")

    print(f"\n🃏 FLASHCARDS ({len(card.flashcards)})")
    for i, c in enumerate(card.flashcards, 1):
        print(f"\n  [{i}] {c.front}")
        print(f"       → {c.back}")

    print(f"\n📝 QUIZ ({len(card.quiz)})")
    icons = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
    for i, q in enumerate(card.quiz, 1):
        print(f"\n  {icons.get(q.difficulty, '⚪')} Q{i}. {q.question}")
        for j, choice in enumerate(q.choices):
            mark = "✅" if j == q.correct_index else "  "
            print(f"     {mark} {'ABCD'[j]}) {choice}")
        print(f"     💡 {q.explanation}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "serve"

    if command == "serve":
        serve()
    elif command == "run":
        run_cli()
    else:
        print(f"Commande inconnue : '{command}'")
        print("Commandes disponibles : serve | run")
        sys.exit(1)