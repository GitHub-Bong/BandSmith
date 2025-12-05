"""
OpenAI-based LLM client for question generation.

This module provides a concrete implementation of QuestionGeneratorClient
that uses OpenAI's API to generate IELTS questions.
"""

import os
import json
import logging
from typing import Dict, Any, Optional

from .question_generator import QuestionGeneratorClient

logger = logging.getLogger(__name__)


class OpenAIQuestionGeneratorClient(QuestionGeneratorClient):
    """
    OpenAI-based LLM client for question generation.
    
    Uses OpenAI's API to generate IELTS questions according to docs/GENERATION.md.
    Configure via environment variables:
    - OPENAI_API_KEY: API key for OpenAI
    - QUESTION_GENERATOR_MODEL: Model to use (default: gpt-5.1)
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Model name (defaults to QUESTION_GENERATOR_MODEL env var or gpt-5.1)
        """
        api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai library is required for OpenAIQuestionGeneratorClient. "
                "Install with: pip install openai>=1.0.0"
            )
        
        self.client = OpenAI(api_key=api_key)
        self.model = model or os.getenv('QUESTION_GENERATOR_MODEL', 'gpt-5.1')
    
    def generate(self, *, part: str, topic: Optional[str], count: int, temperature: float) -> Dict[str, Any]:
        """
        Build a prompt according to docs/GENERATION.md and call the LLM.
        Return the parsed JSON with an 'items' array.
        
        Args:
            part: Part number as string ("1", "2", or "3")
            topic: Optional topic string (e.g., "travel", "education")
            count: Number of questions to generate
            temperature: Temperature setting for the LLM (0.0-1.0)
        
        Returns:
            Dictionary with 'items' key containing list of question objects
        
        Raises:
            Exception: If API call fails or response cannot be parsed
        """
        # Build prompt according to GENERATION.md
        prompt = self._build_prompt(part=part, topic=topic, count=count)
        
        logger.info(f"Calling OpenAI API for question generation (model: {self.model}, part={part}, count={count}, temperature={temperature})")
        
        try:
            create_params = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an IELTS question generator. Always respond with valid JSON only, no additional text or explanation."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": temperature,
                "response_format": {"type": "json_object"},  # Request JSON mode
            }
            
            response = self.client.chat.completions.create(**create_params)
            
            # Extract content from response
            if not response.choices or len(response.choices) == 0:
                raise ValueError("No choices in OpenAI response")
            
            content = response.choices[0].message.content
            
            if not content:
                raise ValueError("Empty content in OpenAI response")
            
            # Parse JSON
            try:
                # Try to extract JSON if wrapped in markdown code blocks
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                data = json.loads(content)
                
                # Validate structure
                if "items" not in data:
                    raise ValueError("Response missing 'items' key")
                if not isinstance(data["items"], list):
                    raise ValueError("Response 'items' must be a list")
                
                return data
            except json.JSONDecodeError as exc:
                logger.error(f"Failed to parse JSON from response: {exc}")
                logger.error(f"Response content: {content[:500]}")
                raise ValueError(f"Failed to parse JSON from OpenAI: {exc}") from exc
        
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise
    
    def _build_prompt(self, *, part: str, topic: Optional[str], count: int) -> str:
        """
        Build the generation prompt according to docs/GENERATION.md.
        
        Args:
            part: Part number as string ("1", "2", or "3")
            topic: Optional topic string
            count: Number of questions to generate
        
        Returns:
            Complete prompt string
        """
        prompt_parts = []
        
        # Part-specific instructions
        if part == "1":
            prompt_parts.append("""You are generating IELTS Speaking Part 1 questions.

Part 1 Style:
- Short, personal questions about everyday topics
- Questions should be conversational and easy to answer
- Each question should be 1-2 sentences maximum
- Topics are typically: work, study, hometown, hobbies, travel, food, etc.

Example questions:
- "Do you work or study?"
- "What do you like about your hometown?"
- "Do you prefer travelling alone or with others?"
""")
        elif part == "2":
            prompt_parts.append("""You are generating IELTS Speaking Part 2 cue cards.

Part 2 Style:
- One cue card per item with a main question and 3-5 bullet points
- The question should be a clear instruction (e.g., "Describe...", "Talk about...")
- Bullet points guide the candidate on what to cover
- Topics are typically: people, places, events, objects, experiences

Example cue card:
Question: "Describe a person you admire."
Bullet points:
- who this person is
- how you know them
- what they are like
- and explain why you admire this person.
""")
        else:  # part == "3"
            prompt_parts.append("""You are generating IELTS Speaking Part 3 questions.

Part 3 Style:
- More abstract and opinion-based questions
- Questions require deeper thinking and discussion
- Often follow-up questions related to Part 2 topics
- Questions should encourage extended answers

Example questions:
- "How important do you think it is for adults to continue learning new skills?"
- "Do you think technology has made communication easier or more difficult?"
- "What are the benefits of reading for children?"
""")
        
        # Topic constraint
        if topic:
            prompt_parts.append(f"\nTopic: Generate questions related to '{topic}'.")
            prompt_parts.append("Vary the subtopics and question structures to ensure diversity.")
        else:
            prompt_parts.append("\nTopic: Generate questions on a variety of common IELTS topics.")
        
        # Constraints
        prompt_parts.append("""
IMPORTANT CONSTRAINTS:
- Avoid explicit, inappropriate, or sensitive topics (e.g., self-harm, hate, explicit content, illegal activities)
- Ensure questions are appropriate for all ages and cultural backgrounds
- Vary question structures and subtopics within the batch
- Each question should be unique and not too similar to others in the batch
""")
        
        # JSON schema instructions
        if part == "2":
            prompt_parts.append(f"""
Generate exactly {count} cue cards. Return ONLY valid JSON in this exact format:

{{
  "items": [
    {{
      "topic": "a person you admire",
      "question": "Describe a person you admire.",
      "bullet_points": [
        "who this person is",
        "how you know them",
        "what they are like",
        "and explain why you admire this person."
      ]
    }}
  ]
}}

Each item must have:
- "topic": A brief topic label (string)
- "question": The main cue card question (string)
- "bullet_points": An array of 3-5 strings, each being a bullet point

Return ONLY the JSON object, no additional text, explanations, or markdown formatting.
""")
        else:  # Part 1 or Part 3
            prompt_parts.append(f"""
Generate exactly {count} questions. Return ONLY valid JSON in this exact format:

{{
  "items": [
    {{
      "topic": "travel",
      "question": "Do you prefer travelling alone or with others?"
    }}
  ]
}}

Each item must have:
- "topic": Optional topic label (string, can be omitted if not relevant)
- "question": The question text (string)

Return ONLY the JSON object, no additional text, explanations, or markdown formatting.
""")
        
        return "\n".join(prompt_parts)

