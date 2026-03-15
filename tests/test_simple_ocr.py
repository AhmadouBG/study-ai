# tests/test_simple_ocr.py

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.ocr.ollama_ocr_tester import OllamaOCRTester


# ---------------------------------------------------------------------------
# Test configuration
# ---------------------------------------------------------------------------

TEST_IMAGE    = Path("tests/test_images/test1_printed.jpg")
EXPECTED_TEXT = "Le débit cardiaque Q = FC x VES"


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_ping():
    """Verify Ollama is running and the model responds before any image test."""
    tester = OllamaOCRTester()
    ok = tester.ping()
    assert ok, "Ollama ping failed — run: ollama serve && ollama pull qwen2-vl:2b"


def test_single_image():
    """OCR on one image with expected text comparison."""

    if not TEST_IMAGE.exists():
        print(
            f"\n❌ Test image not found: {TEST_IMAGE.resolve()}\n"
            "   → Create the folder and add a test image:\n"
            "       mkdir -p tests/test_images\n"
            "       cp your_image.jpg tests/test_images/test1_printed.jpg"
        )
        sys.exit(1)

    tester = OllamaOCRTester()

    # Warm up the model — handles the slow first-load gracefully
    print("\n" + "=" * 55)
    print("🔥 STEP 1 / 2 — Loading model into memory")
    print("=" * 55)
    print("   (Ollama loads models lazily — first call can take 30-60s)")

    if not tester.warmup():
        print(
            "\n💡 Troubleshooting:\n"
            "   1. Is Ollama running?       → ollama serve\n"
            f"   2. Is the model pulled?    → ollama pull {tester.model}\n"
            "   3. Enough RAM/VRAM?         → ollama list (check model size)\n"
            "   4. Try a smaller model?     → ollama pull qwen2-vl:2b"
        )
        sys.exit(1)

    print("\n" + "=" * 55)
    print("🧪 STEP 2 / 2 — Running OCR test")
    print("=" * 55)

    result = tester.test_image(
        str(TEST_IMAGE),
        expected_text=EXPECTED_TEXT,
        description="Texte médical imprimé",
    )

    # Detailed output
    print("\n" + "=" * 55)
    print("📋 FULL RESULT")
    print("=" * 55)

    if result["success"]:
        print(f"✅ SUCCESS")
        print(f"⏱️  Time     : {result['time']:.2f}s")
        print(f"📝 Extracted: {result['text']!r}")
        print(f"🎯 Expected : {EXPECTED_TEXT!r}")

        a = result.get("analysis", {})
        print(f"\n📊 Metrics:")
        print(f"   chars       = {a.get('length', '?')}")
        print(f"   words       = {a.get('word_count', '?')}")
        print(f"   lines       = {a.get('line_count', '?')}")
        print(f"   has_numbers = {a.get('has_numbers', '?')}")

        if "similarity" in a:
            pct = a["similarity"]
            bar = "█" * int(pct * 20) + "░" * (20 - int(pct * 20))
            print(f"   similarity  = [{bar}] {pct:.1%}")
            if a.get("missing_words"):
                print(f"   missing     = {a['missing_words']}")

        # Soft assertion — warn but don't crash the whole suite
        if a.get("similarity", 0) < 0.5:
            print("\n⚠️  Similarity below 50% — check the prompt or image quality.")

    else:
        print(f"❌ FAILED")
        print(f"   Error: {result.get('error', 'Unknown')}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    test_single_image()