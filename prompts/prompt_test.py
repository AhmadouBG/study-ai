import os
import json

# Chemins relatifs au script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(SCRIPT_DIR, "templates", "extract_text_from_image.j2")
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "ocr_prompt.jsonl")

# Charger le contenu de votre fichier
with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
    file_content = f.read()

# Créer la structure pour AIPerf
data = {
    "text_input": f"\n\n{file_content}\n\n",
    "image": "image/note_image.jpg"
}

# Sauvegarder en JSONL
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    f.write(json.dumps(data) + "\n")
