"""
Phase 8 — Configurable, isolated machine-category grouping.

Categories are NOT a column in EtexLive (see PHASE1_ERP_MAPPING.md). The default
strategy derives a category from `mmachine.MName` (the machine type). The logic is
isolated behind the `Categorizer` interface so it can later be swapped for a proper
category-mapping table WITHOUT changing the orchestrator or matching engine.
"""
from __future__ import annotations
from typing import Callable, Optional


class Categorizer:
    """Base strategy. Override `category_of` to change grouping behaviour."""

    def category_of(self, candidate: dict) -> str:
        raise NotImplementedError

    def group(self, candidates: list[dict]) -> list[dict]:
        """Return [{'category', 'count'}] ordered by count desc then name."""
        counts: dict[str, int] = {}
        for c in candidates:
            cat = self.category_of(c) or "Other"
            counts[cat] = counts.get(cat, 0) + 1
        items = [{"category": k, "count": v} for k, v in counts.items()]
        items.sort(key=lambda x: (x["count"], x["category"]), reverse=True)
        return items

    def filter_by_category(self, candidates: list[dict], category: str) -> list[dict]:
        target = (category or "").strip().lower()
        return [c for c in candidates if self.category_of(c).strip().lower() == target]


class MNameCategorizer(Categorizer):
    """Default: category == machine type (mmachine.MName), optionally normalised."""

    def __init__(self, normalizer: Optional[Callable[[str], str]] = None):
        self._normalize = normalizer

    def category_of(self, candidate: dict) -> str:
        raw = (candidate.get("machine_type") or "").strip() or "Other"
        return self._normalize(raw) if self._normalize else raw


class MappingCategorizer(Categorizer):
    """Future-ready: map a source field to a category via an explicit dict.

    Example: MappingCategorizer(source_key='model', mapping={'dobby': 'Dobby Looms'}).
    Falls back to the source value (title-cased) when unmapped. This exists so the
    grouping can be replaced with a real mapping table with zero orchestrator changes.
    """

    def __init__(self, source_key: str, mapping: dict[str, str], default: str = "Other"):
        self.source_key = source_key
        self.mapping = {k.lower(): v for k, v in mapping.items()}
        self.default = default

    def category_of(self, candidate: dict) -> str:
        raw = (candidate.get(self.source_key) or "").strip()
        if not raw:
            return self.default
        return self.mapping.get(raw.lower(), raw)


# Default instance used by the orchestrator unless another is injected.
default_categorizer: Categorizer = MNameCategorizer()
