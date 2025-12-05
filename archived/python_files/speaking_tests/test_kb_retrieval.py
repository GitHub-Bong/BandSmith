"""
Tests for Knowledge Base retrieval functionality.

Run tests with:
    python manage.py test speaking.tests.test_kb_retrieval
    or
    pytest speaking/tests/test_kb_retrieval.py
"""

from django.test import TestCase
from decimal import Decimal
from speaking.models import KBArticle
from speaking.kb_retrieval import get_kb_articles_for_issues


class KBRetrievalTests(TestCase):
    """Tests for KB article retrieval."""
    
    def setUp(self):
        """Set up test data."""
        # Create test articles
        self.article_part1_fluency = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=Decimal('4.0'),
            band_max=Decimal('6.0'),
            tags=['frequent_fillers'],
            title='Reducing Filler Words in Part 1',
            body_markdown='Practice pausing instead of using filler words like "um" and "uh".'
        )
        
        self.article_general_fluency = KBArticle.objects.create(
            part='general',
            criterion='fluency',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers'],
            title='General Tips for Fluency',
            body_markdown='Work on reducing filler words across all parts.'
        )
        
        self.article_part1_grammar = KBArticle.objects.create(
            part='1',
            criterion='grammar',
            band_min=Decimal('5.0'),
            band_max=Decimal('7.0'),
            tags=['tense_consistency'],
            title='Tense Consistency in Part 1',
            body_markdown='Maintain consistent verb tenses when answering questions.'
        )
    
    def test_kb_retrieval_matches_part_criterion_and_tags(self):
        """Test that retrieval matches part, criterion, and tags correctly."""
        # Call retrieval function
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=Decimal('5.0'),
            issues=['frequent_fillers'],
            limit=5,
        )
        
        # Should return exactly the two fluency articles (part 1 + general)
        # Not the grammar one
        self.assertEqual(len(results), 2)
        
        # Check that both are fluency articles
        self.assertEqual(results[0].criterion, 'fluency')
        self.assertEqual(results[1].criterion, 'fluency')
        
        # Check that part="1" article appears before general
        # (more specific should come first)
        self.assertEqual(results[0].part, '1')
        self.assertEqual(results[1].part, 'general')
        
        # Verify the grammar article is not included
        article_ids = [a.id for a in results]
        self.assertNotIn(self.article_part1_grammar.id, article_ids)
    
    def test_kb_retrieval_respects_band_range(self):
        """Test that retrieval respects band range constraints."""
        # Clear existing articles from setUp to avoid interference
        KBArticle.objects.all().delete()
        
        # Create two articles with different band ranges
        article_low = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=Decimal('4.0'),
            band_max=Decimal('6.0'),
            tags=['frequent_fillers'],
            title='Low Band Fluency Tips',
            body_markdown='Tips for bands 4-6.'
        )
        
        article_high = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=Decimal('7.0'),
            band_max=Decimal('9.0'),
            tags=['frequent_fillers'],
            title='High Band Fluency Tips',
            body_markdown='Tips for bands 7-9.'
        )
        
        # Query with band=5.0
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=Decimal('5.0'),
            issues=['frequent_fillers'],
            limit=5,
        )
        
        # Should only return the low band article
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, article_low.id)
        self.assertNotIn(article_high.id, [a.id for a in results])
    
    def test_kb_retrieval_when_no_issues(self):
        """Test retrieval behavior when issues list is empty."""
        # Create an article with matching part/criterion but different tags
        article = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=Decimal('5.0'),
            band_max=Decimal('6.0'),
            tags=['short_answers'],  # Different tag
            title='Short Answers Tip',
            body_markdown='Work on providing longer, more detailed answers.'
        )
        
        # Call with empty issues list
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=Decimal('5.5'),
            issues=[],  # Empty issues list
            limit=5,
        )
        
        # According to our implementation, when issues is empty, we skip tag filtering
        # and return articles based on part/criterion/band only
        # So this article should be returned
        self.assertGreater(len(results), 0)
        self.assertIn(article.id, [a.id for a in results])
    
    def test_kb_retrieval_with_null_band_range(self):
        """Test that articles with NULL band_min/band_max are included when appropriate."""
        # Create article with NULL band range (applies to all bands)
        article_no_band = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers'],
            title='General Fluency Tip',
            body_markdown='This applies to all band levels.'
        )
        
        # Query with any band score
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=Decimal('7.5'),  # High band
            issues=['frequent_fillers'],
            limit=5,
        )
        
        # Should include the article with NULL band range
        self.assertIn(article_no_band.id, [a.id for a in results])
    
    def test_kb_retrieval_ordering_specificity(self):
        """Test that more specific articles come before general ones."""
        # Create articles with different specificity levels
        article_specific = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers'],
            title='Specific Part 1 Fluency',
            body_markdown='Specific tip.'
        )
        
        article_general_part = KBArticle.objects.create(
            part='general',
            criterion='fluency',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers'],
            title='General Part, Specific Criterion',
            body_markdown='General part tip.'
        )
        
        article_general_both = KBArticle.objects.create(
            part='general',
            criterion='general',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers'],
            title='General Everything',
            body_markdown='General tip.'
        )
        
        # Query and check ordering
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=None,
            issues=['frequent_fillers'],
            limit=5,
        )
        
        # Should order: specific > general part > general both
        article_ids = [a.id for a in results]
        
        # Find positions
        specific_pos = article_ids.index(article_specific.id) if article_specific.id in article_ids else -1
        general_part_pos = article_ids.index(article_general_part.id) if article_general_part.id in article_ids else -1
        general_both_pos = article_ids.index(article_general_both.id) if article_general_both.id in article_ids else -1
        
        # Specific should come before general part
        if specific_pos >= 0 and general_part_pos >= 0:
            self.assertLess(specific_pos, general_part_pos)
        
        # General part should come before general both
        if general_part_pos >= 0 and general_both_pos >= 0:
            self.assertLess(general_part_pos, general_both_pos)
    
    def test_kb_retrieval_respects_limit(self):
        """Test that the limit parameter is respected."""
        # Create multiple matching articles
        for i in range(5):
            KBArticle.objects.create(
                part='1',
                criterion='fluency',
                band_min=None,
                band_max=None,
                tags=['frequent_fillers'],
                title=f'Tip {i}',
                body_markdown=f'Content {i}'
            )
        
        # Query with limit=2
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=None,
            issues=['frequent_fillers'],
            limit=2,
        )
        
        # Should return exactly 2 articles
        self.assertEqual(len(results), 2)
    
    def test_kb_retrieval_with_partial_tag_match(self):
        """Test that articles with overlapping tags are returned."""
        # Create article with multiple tags
        article = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=None,
            band_max=None,
            tags=['frequent_fillers', 'long_pauses', 'repetition'],
            title='Multiple Issues Tip',
            body_markdown='Addresses multiple fluency issues.'
        )
        
        # Query with one matching tag
        results = get_kb_articles_for_issues(
            part='1',
            criterion='fluency',
            band=None,
            issues=['frequent_fillers'],  # Only one tag matches
            limit=5,
        )
        
        # Should still return the article (overlap match)
        self.assertIn(article.id, [a.id for a in results])
    
    def test_kb_retrieval_no_matches(self):
        """Test that empty list is returned when no articles match."""
        # Query with criteria that don't match any articles
        results = get_kb_articles_for_issues(
            part='3',  # Different part
            criterion='pronunciation',  # Different criterion
            band=Decimal('8.0'),
            issues=['word_stress'],  # Different tag
            limit=5,
        )
        
        # Should return empty list
        self.assertEqual(len(results), 0)

