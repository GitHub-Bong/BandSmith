"""
Question generator service for AI-assisted BankItem creation.

This module provides the core logic for generating IELTS questions using LLMs
and mapping the AI responses into BankItem objects with status='DRAFT'.

See docs/GENERATION.md for the full specification.
"""

import logging
from typing import Protocol, Dict, Any, List, Tuple, Optional
from uuid import uuid4

from .models import BankItem, Topic

logger = logging.getLogger(__name__)


class QuestionGeneratorClient(Protocol):
    """
    Protocol/interface for LLM clients used in question generation.
    
    Implementations should provide a generate() method that takes generation
    parameters and returns a parsed JSON dict with an 'items' array.
    """
    
    def generate(self, *, part: str, topic: Optional[str], count: int, temperature: float) -> Dict[str, Any]:
        """
        Call the underlying LLM and return a parsed JSON dict with an 'items' array.
        
        Output must follow the JSON shapes defined in docs/GENERATION.md:
        - Part 1: {"items": [{"topic": "...", "question": "..."}]}
        - Part 2: {"items": [{"topic": "...", "question": "...", "bullet_points": [...]}]}
        - Part 3: {"items": [{"topic": "...", "question": "..."}]}
        
        Args:
            part: Part number as string ("1", "2", or "3")
            topic: Optional topic string (e.g., "travel", "education")
            count: Number of questions to generate
            temperature: Temperature setting for the LLM (0.0-1.0)
        
        Returns:
            Dictionary with 'items' key containing list of question objects
        """
        ...


def resolve_temperature(creativity: str) -> float:
    """
    Map 'safe'|'balanced'|'creative' to a float temperature, defaulting to 0.7.
    
    Args:
        creativity: One of 'safe', 'balanced', or 'creative'
    
    Returns:
        Temperature value: 'safe' -> 0.3, 'balanced' -> 0.7, 'creative' -> 0.9
    """
    mapping = {
        'safe': 0.3,
        'balanced': 0.7,
        'creative': 0.9,
    }
    return mapping.get(creativity.lower(), 0.7)


def create_bank_items_from_ai_json(
    *,
    part: str,
    json_data: Dict[str, Any],
    admin_provided_topic: Optional[str] = None,
    generated_by: str = "AI",
) -> Tuple[str, List[BankItem]]:
    """
    Given part ('1'|'2'|'3'), the JSON from the AI client, and an optional admin-provided topic,
    create BankItem rows with status='DRAFT' as described in docs/GENERATION.md.
    
    Args:
        part: Part number as string ("1", "2", or "3")
        json_data: Dictionary from AI client with 'items' list
        admin_provided_topic: Optional topic string provided by admin
        generated_by: Source identifier (default: "AI")
    
    Returns:
        Tuple of (generation_batch_id, list_of_created_items)
    
    Raises:
        ValueError: If json_data is invalid or missing required fields
    """
    # Validate input
    if not isinstance(json_data, dict):
        raise ValueError("json_data must be a dictionary")
    
    if "items" not in json_data:
        raise ValueError("json_data must contain an 'items' key")
    
    items = json_data["items"]
    if not isinstance(items, list):
        raise ValueError("json_data['items'] must be a list")
    
    # Generate batch ID
    generation_batch_id = str(uuid4())
    
    # Map part to BankItem type
    part_type_map = {
        "1": "PART1",
        "2": "PART2",
        "3": "PART3",
    }
    bank_item_type = part_type_map.get(part)
    if not bank_item_type:
        raise ValueError(f"Invalid part: {part}. Must be '1', '2', or '3'")
    
    created_items = []
    
    for item in items:
        if not isinstance(item, dict):
            logger.warning(f"Skipping invalid item (not a dict): {item}")
            continue
        
        # Extract question (required for all parts)
        question = item.get("question")
        if not question or not isinstance(question, str):
            logger.warning(f"Skipping item missing 'question': {item}")
            continue
        
        # Determine final topic - always use admin_provided_topic if given
        # If no topic provided, use "general" if it exists, otherwise use the first available topic
        # Never create new topics - only use existing ones
        if admin_provided_topic and admin_provided_topic.strip():
            final_topic_name = admin_provided_topic.strip()
        else:
            # Try to use "general" first, otherwise use the first available topic
            try:
                Topic.objects.get(name="general")
                final_topic_name = "general"
            except Topic.DoesNotExist:
                # Use the first available topic (alphabetically) as fallback
                first_topic = Topic.objects.order_by('name').first()
                if first_topic:
                    final_topic_name = first_topic.name
                    logger.info(f"No topic specified and 'general' doesn't exist, using '{final_topic_name}' as fallback")
                else:
                    raise ValueError(
                        "No topics exist in the database. Please create at least one topic first."
                    )
        
        # Get existing Topic (do NOT create new ones)
        try:
            topic_obj = Topic.objects.get(name=final_topic_name)
        except Topic.DoesNotExist:
            # If the specified topic doesn't exist, try to use the first available topic as fallback
            first_topic = Topic.objects.order_by('name').first()
            if first_topic:
                topic_obj = first_topic
                logger.warning(f"Topic '{final_topic_name}' not found, using '{first_topic.name}' instead")
            else:
                raise ValueError(
                    f"Topic '{final_topic_name}' does not exist and no topics are available. "
                    f"Please create at least one topic first."
                )
        
        # Build text based on part type
        if part == "2":
            # Part 2: Combine question + bullet points
            bullet_points = item.get("bullet_points", [])
            if not isinstance(bullet_points, list):
                logger.warning(f"Skipping Part 2 item with invalid bullet_points: {item}")
                continue
            
            # Part 2 requires at least one bullet point
            valid_bullets = [b for b in bullet_points if isinstance(b, str) and b.strip()]
            if not valid_bullets:
                logger.warning(f"Skipping Part 2 item with empty bullet_points: {item}")
                continue
            
            # Build markdown text: question, blank line, then bullet points
            text_parts = [question]
            text_parts.append("")  # Blank line
            for bullet in valid_bullets:
                text_parts.append(f"- {bullet.strip()}")
            
            text = "\n".join(text_parts)
        else:
            # Part 1 and Part 3: Just the question
            text = question
        
        # Create BankItem
        try:
            bank_item = BankItem.objects.create(
                type=bank_item_type,
                topic=topic_obj,
                text=text,
                status="DRAFT",
            )
            created_items.append(bank_item)
            logger.info(f"Created BankItem {bank_item.id} (type={bank_item_type}, topic={final_topic_name}, batch={generation_batch_id})")
        except Exception as e:
            # Handle duplicate text (unique constraint violation)
            from django.db import IntegrityError
            if isinstance(e, IntegrityError):
                # Check if it's a unique constraint on text
                if 'unique constraint' in str(e).lower() or 'duplicate key' in str(e).lower():
                    logger.warning(f"Skipping duplicate text for item {item}: {e}")
                else:
                    logger.error(f"IntegrityError creating BankItem for item {item}: {e}")
            else:
                logger.error(f"Failed to create BankItem for item {item}: {e}")
                import traceback
                logger.error(traceback.format_exc())
            # Continue with other items even if one fails
    
    if not created_items:
        raise ValueError("No valid items were created from the AI response")
    
    logger.info(f"Created {len(created_items)} BankItems in batch {generation_batch_id}")
    return generation_batch_id, created_items

