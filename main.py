# main.py
# Point d'entrée unique du projet.
#
# Usages :
#   python main.py serve              → lance l'API FastAPI
#   python main.py run photo.jpg      → pipeline CLI direct
#   python main.py run photo.jpg 15 8 → avec n_cards=15, n_quiz=8

import sys
from core.pipeline import run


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
    # On récupère tous les arguments après 'run'
    args = sys.argv[2:]
    
    # On identifie les images (chemins de fichiers)
    images = [a for a in args if "." in a or "/" in a or "\\" in a]
    # On récupère le reste des arguments
    others = [a for a in args if a not in images]

    if not images or not others:
        print("❌ Erreur : Vous devez spécifier au moins une image ET le nombre de questions.")
        print("\nUsage : python main.py run <image1> [image2] <n_quiz> [note_type]")
        print("Exemple : python main.py run notes.jpg 10")
        print("          python main.py run p1.jpg p2.jpg 5 math")
        sys.exit(1)

    # Le premier argument non-image est obligatoirement n_quiz
    try:
        n_quiz = int(others[0])
    except ValueError:
        print(f"❌ Erreur : '{others[0]}' n'est pas un nombre valide pour le quiz.")
        sys.exit(1)

    # Le second argument non-image est optionnel (le domaine)
    note_type = others[1] if len(others) > 1 else None

    # Si 2 images, on les passe en liste, sinon juste le string
    image_input = images[0] if len(images) == 1 else images[:2]
    
    card = run(image_input, n_quiz=n_quiz, note_type=note_type)

    print(f"\n{'─'*50}")
    print(f"📋 {card.title}")
    print(f"{'─'*50}")
    print(f"Résumé : {card.knowledge.summary}\n")
    for p in card.knowledge.key_concepts:
        print(f"  • {p}")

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