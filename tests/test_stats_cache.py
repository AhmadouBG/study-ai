# tests/test_stats_cache.py
# Tests unitaires pour core/stats/cache.py

import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from core.stats import cache as stats_cache


@pytest.fixture(autouse=True)
def clear():
    """Vide le cache avant chaque test."""
    stats_cache.clear_all()
    yield
    stats_cache.clear_all()


class TestCache:

    def test_set_and_get(self):
        stats_cache.set("sid-1", {"score": 80})
        result = stats_cache.get("sid-1")
        assert result == {"score": 80}

    def test_get_missing_returns_none(self):
        assert stats_cache.get("nonexistent") is None

    def test_invalidate_removes_entry(self):
        stats_cache.set("sid-2", {"score": 50})
        stats_cache.invalidate("sid-2")
        assert stats_cache.get("sid-2") is None

    def test_invalidate_nonexistent_is_safe(self):
        stats_cache.invalidate("ghost-key")   # ne doit pas lever d'exception

    def test_clear_all_empties_store(self):
        stats_cache.set("a", {"x": 1})
        stats_cache.set("b", {"x": 2})
        stats_cache.clear_all()
        assert stats_cache.get("a") is None
        assert stats_cache.get("b") is None

    def test_overwrite_updates_value(self):
        stats_cache.set("sid-3", {"score": 10})
        stats_cache.set("sid-3", {"score": 99})
        assert stats_cache.get("sid-3") == {"score": 99}

    def test_ttl_expiry(self):
        """Vérifie que le cache expire après TTL."""
        original_ttl = stats_cache.TTL_SECONDS
        stats_cache.TTL_SECONDS = 0   # TTL = 0s → expire immédiatement
        try:
            stats_cache.set("sid-ttl", {"val": 42})
            time.sleep(0.01)           # laisser expirer
            assert stats_cache.get("sid-ttl") is None
        finally:
            stats_cache.TTL_SECONDS = original_ttl

    def test_multiple_sessions_independent(self):
        stats_cache.set("s1", {"x": 1})
        stats_cache.set("s2", {"x": 2})
        stats_cache.invalidate("s1")
        assert stats_cache.get("s1") is None
        assert stats_cache.get("s2") == {"x": 2}