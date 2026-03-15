# src/ocr/ollama_ocr_tester.py

import requests
import base64
import time
import io
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL  = "http://localhost:11434"
DEFAULT_MODEL    = "qwen2.5vl:latest"        # exact name from `ollama list`
MAX_IMAGE_SIZE   = 512                   # px — resize before encoding
TIMEOUT_SECONDS  = 180                   # generation timeout (s)
WARMUP_TIMEOUT   = 180                   # model load can take 30-60s on first call
WARMUP_POLL_SECS = 3                     # polling interval while waiting for model

OCR_PROMPT = """You are an OCR assistant. Extract ALL text visible in this image exactly as it appears.

Rules:
- Preserve mathematical formulas and scientific notation (e.g. Q = FC × VES)
- Keep original line breaks and structure
- Preserve symbols: =, ×, /, +, −, ², ₂, etc.
- Do NOT add commentary, explanations, or formatting
- Output ONLY the raw extracted text, nothing else"""


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _load_available_models(base_url: str) -> List[str]:
    """Return list of model names available in Ollama."""
    try:
        r = requests.get(f"{base_url}/api/tags", timeout=10)
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]
    except requests.RequestException:
        return []


def _encode_image(image_path: str, max_size: int = MAX_IMAGE_SIZE) -> str:
    """
    Open an image, resize if necessary, convert to RGB, and return base64 string.
    Raises FileNotFoundError if the path does not exist.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path.resolve()}")

    with Image.open(path) as img:
        if max(img.size) > max_size:
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        if img.mode != "RGB":
            img = img.convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        return base64.b64encode(buf.getvalue()).decode("utf-8")


def _normalize_text(text: str) -> str:
    """Lowercase, collapse whitespace, and unify common math symbols."""
    text = text.lower().strip()
    text = text.replace("×", "x").replace("*", "x").replace("–", "-").replace("—", "-")
    return " ".join(text.split())


def _word_similarity(extracted: str, expected: str) -> Dict:
    """
    Compute simple word-overlap similarity between two strings.
    Returns similarity score + list of missing words.
    """
    extracted_words = set(_normalize_text(extracted).split())
    expected_words  = set(_normalize_text(expected).split())

    if not expected_words:
        return {"similarity": 0.0, "missing_words": []}

    common   = extracted_words & expected_words
    missing  = expected_words - extracted_words
    score    = len(common) / len(expected_words)

    return {"similarity": score, "missing_words": sorted(missing)}


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------

class OllamaOCRTester:
    """
    OCR tester using a multimodal model (Qwen2-VL or compatible) via Ollama.
    """

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str    = DEFAULT_MODEL,
    ):
        self.base_url     = base_url.rstrip("/")
        self.model        = model
        self.test_results: List[Dict] = []

        self._verify_connection()

    # ------------------------------------------------------------------
    # Connection check
    # ------------------------------------------------------------------

    def _verify_connection(self) -> None:
        """Check Ollama is running and the requested model is available."""
        available = _load_available_models(self.base_url)

        if not available:
            print(
                "❌ Cannot reach Ollama.\n"
                "   → Make sure it is running: ollama serve"
            )
            return

        if self.model not in available:
            print(
                f"⚠️  Model '{self.model}' not found in Ollama.\n"
                f"   → Pull it first:  ollama pull {self.model}\n"
                f"   → Available models: {', '.join(available)}"
            )
        else:
            print(f"✅ Model '{self.model}' is ready.")

    # ------------------------------------------------------------------
    # Core OCR call
    # ------------------------------------------------------------------

    def extract_text(
        self,
        image_path: str,
        prompt: Optional[str] = None,
    ) -> Dict:
        """
        Send an image to Ollama and return the extracted text.

        Returns a dict with keys:
            success (bool), text (str), time (float),
            model (str), error (str, only on failure)
        """
        prompt = prompt or OCR_PROMPT

        try:
            image_b64 = _encode_image(image_path)
        except FileNotFoundError as exc:
            return {"success": False, "error": str(exc), "time": 0.0, "model": self.model}

        # ✅ Fix: multimodal payload uses "images" (list), not "image" (string)
        payload = {
            "model":  self.model,
            "prompt": prompt,
            "images": [image_b64],   # <-- was: "image": image_b64
            "stream": False,
            "options": {
                "temperature": 0.1,  # low = more deterministic / precise
                "num_predict": 512,
            },
        }

        start = time.time()
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=TIMEOUT_SECONDS,
            )
            elapsed = time.time() - start

            if response.status_code == 200:
                text = response.json().get("response", "").strip()
                return {
                    "success": True,
                    "text":    text,
                    "time":    elapsed,
                    "model":   self.model,
                }

            return {
                "success": False,
                "error":   f"HTTP {response.status_code}: {response.text[:200]}",
                "time":    elapsed,
                "model":   self.model,
            }

        except requests.Timeout:
            return {
                "success": False,
                "error":   f"Request timed out after {TIMEOUT_SECONDS}s",
                "time":    time.time() - start,
                "model":   self.model,
            }
        except requests.RequestException as exc:
            return {
                "success": False,
                "error":   str(exc),
                "time":    time.time() - start,
                "model":   self.model,
            }

    # ------------------------------------------------------------------
    # Text quality analysis
    # ------------------------------------------------------------------

    def analyze_quality(
        self,
        extracted_text: str,
        expected_text:  Optional[str] = None,
    ) -> Dict:
        """Return basic quality metrics for the extracted text."""
        analysis = {
            "length":          len(extracted_text),
            "word_count":      len(extracted_text.split()),
            "line_count":      extracted_text.count("\n") + 1,
            "has_numbers":     any(c.isdigit() for c in extracted_text),
            "has_punctuation": any(c in ".,;:!?" for c in extracted_text),
        }

        if expected_text:
            analysis.update(_word_similarity(extracted_text, expected_text))

        return analysis

    # ------------------------------------------------------------------
    # Single image test
    # ------------------------------------------------------------------

    def test_image(
        self,
        image_path:    str,
        expected_text: Optional[str] = None,
        description:   str = "",
    ) -> Dict:
        """Run OCR on one image and print a readable report."""
        label = description or Path(image_path).name
        print(f"\n{'─'*55}")
        print(f"🔍 {label}")
        print(f"{'─'*55}")

        result = self.extract_text(image_path)

        if result["success"]:
            text_preview = result["text"][:120]
            if len(result["text"]) > 120:
                text_preview += "…"

            print(f"✅ Done in {result['time']:.2f}s")
            print(f"📝 {text_preview}")

            analysis = self.analyze_quality(result["text"], expected_text)
            result["analysis"] = analysis

            print(f"📊 words={analysis['word_count']}  chars={analysis['length']}  lines={analysis['line_count']}")

            if "similarity" in analysis:
                pct = analysis["similarity"]
                bar = "█" * int(pct * 20) + "░" * (20 - int(pct * 20))
                print(f"🎯 Similarity: [{bar}] {pct:.1%}")
                if analysis["missing_words"]:
                    print(f"   Missing words: {analysis['missing_words']}")
        else:
            print(f"❌ Error: {result.get('error', 'Unknown error')}")

        self.test_results.append(
            {"image": str(image_path), "description": label, "result": result}
        )
        return result

    # ------------------------------------------------------------------
    # Test suite (batch)
    # ------------------------------------------------------------------

    def run_suite(self, images_dir: str = "tests/test_images") -> None:
        """Run OCR on every .jpg / .png inside a directory."""
        import glob

        images = glob.glob(f"{images_dir}/*.jpg") + glob.glob(f"{images_dir}/*.png")

        if not images:
            print(f"❌ No images found in '{images_dir}'")
            return

        print(f"\n{'═'*55}")
        print(f"🧪 OCR TEST SUITE — {len(images)} image(s)")
        print(f"{'═'*55}")

        for path in sorted(images):
            self.test_image(path)

        self._print_summary()

    # ------------------------------------------------------------------
    # Warm-up  (replaces the old 30s-timeout ping)
    # ------------------------------------------------------------------

    def warmup(self) -> bool:
        """
        Load the model into memory and confirm it responds.

        Why this exists
        ---------------
        Ollama loads a model lazily — on the FIRST request, not at startup.
        That first load can take 30-60 s on CPU.  A short-timeout ping()
        disconnects mid-load, which causes the 499 / "context canceled" error
        you see in the Ollama logs.

        This method:
          1. Polls /api/ps every WARMUP_POLL_SECS seconds until the model
             appears as "running" — without sending a generate request.
          2. Then sends one minimal text request (with WARMUP_TIMEOUT) to
             confirm end-to-end generation works.
        """
        print(f"⏳ Warming up '{self.model}' (may take up to {WARMUP_TIMEOUT}s on first load)…")

        # ── Step 1: trigger the load via a streaming request with keep_alive ──
        # Using stream=True means we get the first token quickly and can
        # detect the model is alive without waiting for full generation.
        payload = {
            "model":      self.model,
            "prompt":     "Hi",
            "stream":     True,
            "keep_alive": "10m",          # keep model in RAM for subsequent calls
            "options":    {"num_predict": 1, "temperature": 0},
        }

        deadline = time.time() + WARMUP_TIMEOUT
        attempt  = 0

        while time.time() < deadline:
            attempt += 1
            try:
                with requests.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    stream=True,
                    timeout=WARMUP_TIMEOUT,
                ) as r:
                    if r.status_code == 200:
                        # Consume the first streamed chunk — proves the model responded
                        for chunk in r.iter_lines():
                            if chunk:
                                print(f"✅ Model loaded and responding (attempt {attempt})")
                                return True
                    else:
                        print(f"   attempt {attempt}: HTTP {r.status_code} — retrying in {WARMUP_POLL_SECS}s…")

            except requests.Timeout:
                print(f"   attempt {attempt}: still loading… ({WARMUP_POLL_SECS}s)")
            except requests.RequestException as exc:
                print(f"   attempt {attempt}: {exc}")

            time.sleep(WARMUP_POLL_SECS)

        print(f"❌ Model did not respond within {WARMUP_TIMEOUT}s")
        return False

    # kept for backward-compat — delegates to warmup
    def ping(self) -> bool:
        return self.warmup()

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def _print_summary(self) -> None:
        ok      = [r for r in self.test_results if r["result"]["success"]]
        total   = len(self.test_results)
        n_ok    = len(ok)

        print(f"\n{'═'*55}")
        print(f"📊 SUMMARY  {n_ok}/{total} succeeded")
        print(f"{'═'*55}")

        if ok:
            avg_t = sum(r["result"]["time"] for r in ok) / n_ok
            print(f"⏱  Average time : {avg_t:.2f}s")

            similarities = [
                r["result"]["analysis"]["similarity"]
                for r in ok
                if "analysis" in r["result"] and "similarity" in r["result"]["analysis"]
            ]
            if similarities:
                avg_sim = sum(similarities) / len(similarities)
                print(f"🎯 Average similarity: {avg_sim:.1%}")

        for r in self.test_results:
            status = "✅" if r["result"]["success"] else "❌"
            t      = r["result"].get("time", 0)
            sim    = ""
            if r["result"].get("analysis", {}).get("similarity") is not None:
                sim = f"  sim={r['result']['analysis']['similarity']:.0%}"
            print(f"  {status} {r['description']:<35} {t:.2f}s{sim}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    tester = OllamaOCRTester()

    # 1. Quick connectivity check first
    if not tester.ping():
        print("\n💡 Fix Ollama setup before running image tests.")
        sys.exit(1)

    if len(sys.argv) > 1:
        # python ollama_ocr_tester.py path/to/image.jpg ["expected text"]
        img      = sys.argv[1]
        expected = sys.argv[2] if len(sys.argv) > 2 else None
        tester.test_image(img, expected_text=expected)
    else:
        tester.run_suite()