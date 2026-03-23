# tests/test_session.py
# Tests unitaires pour shared/session.py
# Aucune dépendance externe — tourne sans MongoDB ni FastAPI.

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from shared.session import generate, validate, _sign


class TestGenerate:

    def test_returns_string(self):
        sid = generate()
        assert isinstance(sid, str)

    def test_contains_dot_separator(self):
        sid = generate()
        assert "." in sid

    def test_format_uuid_dot_sig(self):
        sid = generate()
        parts = sid.rsplit(".", 1)
        assert len(parts) == 2
        raw, sig = parts
        # UUID v4 = 36 chars
        assert len(raw) == 36
        # Signature = 16 hex chars
        assert len(sig) == 16

    def test_two_ids_are_different(self):
        assert generate() != generate()

    def test_sig_is_hex(self):
        sid = generate()
        sig = sid.rsplit(".", 1)[1]
        assert all(c in "0123456789abcdef" for c in sig)


class TestValidate:

    def test_valid_session_passes(self):
        sid = generate()
        assert validate(sid) is True

    def test_empty_string_fails(self):
        assert validate("") is False

    def test_none_fails(self):
        assert validate(None) is False

    def test_random_string_fails(self):
        assert validate("not-a-valid-session") is False

    def test_forged_uuid_fails(self):
        # UUID valide mais signature forgée
        assert validate("12345678-1234-1234-1234-123456789012.fakesignature") is False

    def test_tampered_sig_fails(self):
        sid = generate()
        raw, sig = sid.rsplit(".", 1)
        tampered = raw + "." + "a" * 16   # signature modifiée
        assert validate(tampered) is False

    def test_tampered_raw_fails(self):
        sid = generate()
        raw, sig = sid.rsplit(".", 1)
        # Modifier un caractère du UUID
        tampered_raw = raw[:-1] + ("a" if raw[-1] != "a" else "b")
        assert validate(tampered_raw + "." + sig) is False

    def test_no_dot_fails(self):
        assert validate("nodothere123456") is False

    def test_multiple_dots_handled(self):
        # rsplit(".", 1) prend le dernier "." — le reste est le raw
        sid = generate()
        # Ajouter un point dans le raw ne devrait pas valider
        assert validate("extra.dot." + sid.rsplit(".", 1)[1]) is False

    def test_signature_case_sensitive(self):
        sid = generate()
        raw, sig = sid.rsplit(".", 1)
        assert validate(raw + "." + sig.upper()) is False


class TestRoundTrip:

    def test_generate_then_validate(self):
        for _ in range(20):   # 20 IDs différents
            sid = generate()
            assert validate(sid), f"ID généré invalide : {sid}"

    def test_sign_deterministic(self):
        # La même entrée doit toujours donner la même signature
        raw = "test-raw-value"
        assert _sign(raw) == _sign(raw)

    def test_sign_different_for_different_inputs(self):
        assert _sign("abc") != _sign("abd")