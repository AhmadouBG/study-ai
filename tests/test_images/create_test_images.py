# Vous pouvez créer des images de test simples avec ce script
# create_test_images.py

from PIL import Image, ImageDraw, ImageFont
import os

def create_test_image(text, filename, bg_color=(255,255,255), text_color=(0,0,0)):
    """Crée une image de test avec du texte"""
    img = Image.new('RGB', (800, 400), color=bg_color)
    d = ImageDraw.Draw(img)
    
    # Essayer d'utiliser une police, sinon utiliser la police par défaut
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
    except:
        font = ImageFont.load_default()
    
    d.text((100, 150), text, fill=text_color, font=font)
    img.save(f"tests/test_images/{filename}")
    print(f"✅ Image créée: tests/test_images/{filename}")

# Créer différentes images de test
create_test_image("Le débit cardiaque Q = FC x VES", "test1_printed.jpg")
create_test_image("La valve mitrale est entre OG et VG", "test2_printed.jpg")
create_test_image("FC normale: 60-100 bpm", "test3_printed.jpg")

print("\n📸 Images de test prêtes dans tests/test_images/")