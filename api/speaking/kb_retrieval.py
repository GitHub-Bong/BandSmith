"""
Knowledge Base retrieval helper for SQL-based article lookup.

This module provides SQL-only retrieval (no vector database, no embeddings) for
KBArticle objects based on part, criterion, band range, and issue tags.

The retrieval is designed to be used by the feedback generator: given evaluation
tags and bands, it fetches a small list of teaching snippets.
"""

from typing import Iterable
from django.db.models import Q, Case, When, IntegerField
from .models import KBArticle


def get_kb_articles_for_issues(
    part: str,
    criterion: str,
    band: float | None,
    issues: Iterable[str],
    limit: int = 2,
) -> list[KBArticle]:
    """
    Return up to `limit` KBArticle objects relevant to the given part, criterion,
    band, and issue tags, using ONLY SQL/ORM filters (no vectors).

    Rules:
    - criterion must match the given criterion OR 'general'.
    - part must match the given part OR 'general'.
    - If band is not None:
        - band_min <= band <= band_max when band_min/band_max are set.
        - If band_min/band_max are NULL, treat as no band constraint.
    - tags should overlap with the given `issues` list (ArrayField overlap).
      If `issues` is empty, we skip the tags__overlap filter and just use part/criterion/band.
    - Results are ordered by:
        - more specific entries first (non-general part/criterion),
        - then most recently updated.

    Args:
        part: Part number ("1", "2", "3") or "general"
        criterion: Criterion name ("fluency", "vocab", "grammar", "pronunciation") or "general"
        band: Band score (0.0-9.0) or None to ignore band filtering
        issues: List of issue tags to match (e.g. ["frequent_fillers", "tense_consistency"])
        limit: Maximum number of articles to return (default: 2)

    Returns:
        List of KBArticle objects, ordered by specificity and recency
    """
    # Build base queryset
    queryset = KBArticle.objects.all()
    
    # Filter by criterion: must match given criterion OR 'general'
    criterion_filter = Q(criterion=criterion) | Q(criterion='general')
    queryset = queryset.filter(criterion_filter)
    
    # Filter by part: must match given part OR 'general'
    part_filter = Q(part=part) | Q(part='general')
    queryset = queryset.filter(part_filter)
    
    # Filter by band range if band is provided
    if band is not None:
        # band_min IS NULL OR band_min <= band
        # band_max IS NULL OR band_max >= band
        band_filter = (
            (Q(band_min__isnull=True) | Q(band_min__lte=band)) &
            (Q(band_max__isnull=True) | Q(band_max__gte=band))
        )
        queryset = queryset.filter(band_filter)
    
    # Filter by tags overlap if issues list is not empty
    issues_list = list(issues)
    if issues_list:
        # Use ArrayField overlap operator to find articles with matching tags
        queryset = queryset.filter(tags__overlap=issues_list)
    # If issues is empty, we skip tag filtering and just use part/criterion/band
    
    # Order by specificity and recency
    # Priority: specific part/criterion before general, then most recently updated
    queryset = queryset.annotate(
        part_specificity=Case(
            When(part='general', then=1),
            default=0,
            output_field=IntegerField()
        ),
        criterion_specificity=Case(
            When(criterion='general', then=1),
            default=0,
            output_field=IntegerField()
        )
    ).order_by(
        'part_specificity',      # 0 (specific) before 1 (general)
        'criterion_specificity',  # 0 (specific) before 1 (general)
        '-updated_at'             # Most recent first
    )
    
    # Apply limit
    return list(queryset[:limit])

