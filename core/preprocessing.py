import base64
import io
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance

from config.config import MAX_IMAGE_PX

SUPPORTED = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


@dataclass
class ProcessedImage:
    base64_data:   str
    original_path: str
    original_size: tuple[int, int]
    final_size:    tuple[int, int]
    was_resized:   bool


from typing import Union, List

def from_path(image_source: Union[str, List[str]], enhance: bool = True) -> Union[ProcessedImage, List[ProcessedImage]]:
    """Charge une ou plusieurs images depuis le disque, les prépare et retourne le(s) base64."""
    paths = [image_source] if isinstance(image_source, str) else image_source
    
    results = []
    for image_path in paths:
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image introuvable : {path.resolve()}")
        if path.suffix.lower() not in SUPPORTED:
            raise ValueError(f"Format non supporté : '{path.suffix}'")

        with Image.open(path) as img:
            original_size = img.size
            img = _prepare(img, enhance)
            b64 = _encode(img)
            
            results.append(ProcessedImage(
                base64_data   = b64,
                original_path = str(path.resolve()),
                original_size = original_size,
                final_size    = img.size,
                was_resized   = max(original_size) > MAX_IMAGE_PX,
            ))

    return results[0] if isinstance(image_source, str) else results


def from_bytes(image_data: Union[bytes, List[bytes]], enhance: bool = True) -> Union[ProcessedImage, List[ProcessedImage]]:
    """Charge une ou plusieurs images depuis des bytes (upload HTTP)."""
    data_list = [image_data] if isinstance(image_data, bytes) else image_data
    
    results = []
    for image_bytes in data_list:
        with Image.open(io.BytesIO(image_bytes)) as img:
            original_size = img.size
            img = _prepare(img, enhance)
            b64 = _encode(img)

            results.append(ProcessedImage(
                base64_data   = b64,
                original_path = "<upload>",
                original_size = original_size,
                final_size    = img.size,
                was_resized   = max(original_size) > MAX_IMAGE_PX,
            ))

    return results[0] if isinstance(image_data, bytes) else results


def _prepare(img: Image.Image, enhance: bool) -> Image.Image:
    """Prépare l'image avec des traitements avancés OpenCV."""
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Conversion PIL -> OpenCV
    cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

    if enhance:
        cv_img = _remove_shadows(cv_img)
        cv_img = _deskew(cv_img)
        cv_img = _crop_to_text(cv_img)
        
        # Reconversions OpenCV -> PIL pour l'enchaînement final
        img = Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))
        
        # Petites touches finales PIL
        img = ImageEnhance.Contrast(img).enhance(1.2)
        img = ImageEnhance.Sharpness(img).enhance(1.1)

    # Redimensionnement si nécessaire (garder la taille raisonnable pour le VLM)
    if max(img.size) > MAX_IMAGE_PX:
        img.thumbnail((MAX_IMAGE_PX, MAX_IMAGE_PX), Image.Resampling.LANCZOS)
    
    return img


def _remove_shadows(img: np.ndarray) -> np.ndarray:
    """Supprime les ombres et homogénéise l'arrière-plan."""
    rgb_planes = cv2.split(img)
    result_planes = []
    for plane in rgb_planes:
        dilated_img = cv2.dilate(plane, np.ones((7, 7), np.uint8))
        bg_img = cv2.medianBlur(dilated_img, 21)
        diff_img = 255 - cv2.absdiff(plane, bg_img)
        norm_img = cv2.normalize(diff_img, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8UC1)
        result_planes.append(norm_img)
    return cv2.merge(result_planes)


def _deskew(img: np.ndarray) -> np.ndarray:
    """Redresse l'image (correction d'inclinaison)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.bitwise_not(gray)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    
    coords = np.column_stack(np.where(thresh > 0))
    angle = cv2.minAreaRect(coords)[-1]
    
    # Gestion de l'angle pour OpenCV (différents comportements selon les versions)
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
        
    (h, w) = img.shape[:2]
    center = (w // 2, h // 2)
    m = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    
    return rotated


def _crop_to_text(img: np.ndarray) -> np.ndarray:
    """Recadre l'image sur la zone contenant du texte."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Flou pour regrouper les caractères par blocs
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    
    # Dilatation pour relier les mots/lignes
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (30, 10))
    dilate = cv2.dilate(thresh, kernel, iterations=1)
    
    cnts = cv2.findContours(dilate, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = cnts[0] if len(cnts) == 2 else cnts[1]
    
    if not cnts:
        return img

    x_min, y_min = float('inf'), float('inf')
    x_max, y_max = 0, 0
    
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if w > 50 and h > 20: # Ignorer les bruits minuscules
            x_min = min(x_min, x)
            y_min = min(y_min, y)
            x_max = max(x_max, x + w)
            y_max = max(y_max, y + h)
            
    if x_max > x_min and y_max > y_min:
        # Ajouter une petite marge (10px)
        h_orig, w_orig = img.shape[:2]
        x_min = max(0, x_min - 10)
        y_min = max(0, y_min - 10)
        x_max = min(w_orig, x_max + 10)
        y_max = min(h_orig, y_max + 10)
        return img[y_min:y_max, x_min:x_max]
    
    return img


def _encode(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode("utf-8")