# benchmark.py
# Automatisation de l'analyse de performance (aiperf)

import subprocess
import os
import sys

# On essaie d'importer le modèle depuis la config, sinon on utilise la valeur par défaut
try:
    if os.getcwd() not in sys.path:
        sys.path.append(os.getcwd())
    # Tentative d'import dynamique de la config locale
    try:
        from core.cleaning import OCR_MODEL
    except ImportError:
        try:
            from shared.config import OCR_MODEL
        except ImportError:
            OCR_MODEL = "LLaVA-Phi3:latest"
except Exception:
    OCR_MODEL = "LLaVA-Phi3:latest"

def run_performance_profile():
    """Exécute la commande de benchmark spécifiée."""
    
    # Détermination du chemin vers aiperf.exe dans le venv actuel
    if os.name == 'nt':  # Windows
        aiperf_path = os.path.join("venv-llm", "Scripts", "aiperf.exe")
    else:  # linux/mac
        aiperf_path = os.path.join("venv-llm", "bin", "aiperf")

    if not os.path.exists(aiperf_path):
        # On tente une recherche via shutil.which si non trouvé dans le chemin relatif attendu
        import shutil
        aiperf_path = shutil.which("aiperf") or aiperf_path

    if not os.path.exists(aiperf_path):
        print(f"❌ Erreur : 'aiperf' non trouvé.")
        print("Avez-vous bien installé 'aiperf' dans votre environnement actuel ?")
        return

    # Commande spécifiée par l'utilisateur
    command = [
        aiperf_path, "profile",
        "--model", OCR_MODEL,
        "--url", "http://localhost:11434",
        "--endpoint-type", "chat",
        "--input-file", "prompts/ocr_prompt.jsonl",
        "--custom-dataset-type", "single_turn",
        "--concurrency", "1",
        "--streaming",
        "--request-count", "10",
        "--use-server-token-count",
        "--ui", "simple"
    ]

    print("\n🚀 Lancement de l'analyse AIPerf...")
    print(f"📊 Modèle : {OCR_MODEL}")
    print(f"📈 Requêtes : 10\n")

    try:
        # Exécution de la commande
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Le benchmark s'est arrêté avec une erreur : {e}")
    except KeyboardInterrupt:
        print("\n🛑 Benchmark interrompu par l'utilisateur.")

if __name__ == "__main__":
    run_performance_profile()
