
import sys
import os

# Ajout du dossier racine au PATH pour permettre l'import de 'prompts'
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from prompts.prompt_manager import PromptManager

ocr_prompts = PromptManager.get_prompt("extract_text_from_image")

