
import sys
import os

# Ajout du dossier racine au PATH pour permettre l'import de 'prompts'
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from prompts.prompt_manager import PromptManager

def get_ocr_prompt(images: list) -> str:
    return PromptManager.get_prompt("extract_text_from_image", images=images)

def get_structuring_prompt(text: str) -> str:
    return PromptManager.get_prompt("structuring_combined", text=text)

