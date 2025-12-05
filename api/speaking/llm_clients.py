"""
LLM client implementations for evaluation scoring.

This module provides concrete implementations of EvaluationLLMClient
for different LLM providers (OpenAI, etc.).
"""

import os
import json
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)


class OpenAIEvaluationClient:
    """
    OpenAI-based LLM client for evaluation scoring.
    
    Uses OpenAI's API (or compatible endpoints) to score IELTS responses.
    Configure via environment variables:
    - OPENAI_API_KEY: API key for OpenAI
    - LLM_MODEL_NAME: Model to use (default: gpt-5.1)
    - OPENAI_API_BASE_URL: Base URL (default: https://api.openai.com/v1)
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, base_url: Optional[str] = None):
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Model name (defaults to LLM_MODEL_NAME env var or gpt-5.1)
            base_url: API base URL (defaults to OPENAI_API_BASE_URL env var or OpenAI default)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model = model or os.getenv('LLM_MODEL_NAME', 'gpt-5.1')
        self.base_url = base_url or os.getenv('OPENAI_API_BASE_URL', 'https://api.openai.com/v1')
        
        if not self.api_key:
            logger.warning(
                "OPENAI_API_KEY not set. LLM calls will fail. "
                "Set OPENAI_API_KEY environment variable or pass api_key parameter."
            )
    
    def score(self, prompt: str) -> Dict:
        """
        Call the OpenAI API and return parsed JSON from the model's output.
        
        Args:
            prompt: The evaluation prompt string
        
        Returns:
            Dictionary matching the eval_json schema
        
        Raises:
            Exception: If API call fails or response cannot be parsed
        """
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set. Cannot make LLM calls.")
        
        try:
            import requests
        except ImportError:
            raise ImportError(
                "requests library is required for OpenAIEvaluationClient. "
                "Install with: pip install requests"
            )
        
        # Build request
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an IELTS Speaking examiner. Always respond with valid JSON only, no additional text."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,  # Lower temperature for more consistent scoring
            "response_format": {"type": "json_object"},  # Request JSON mode if supported
        }
        
        logger.info(f"Calling OpenAI API (model: {self.model})")
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            
            # Extract content from response
            if "choices" not in result or len(result["choices"]) == 0:
                raise ValueError("No choices in OpenAI response")
            
            content = result["choices"][0]["message"]["content"]
            
            # Parse JSON
            try:
                # Try to extract JSON if wrapped in markdown code blocks
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                parsed = json.loads(content)
                return parsed
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON from response: {e}")
                logger.error(f"Response content: {content[:500]}")
                raise ValueError(f"Invalid JSON in LLM response: {e}")
        
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI API request failed: {e}")
            raise Exception(f"LLM API call failed: {e}")


class OpenAIFeedbackClient:
    """
    Real GPT client for final feedback generation.
    
    Reads:
    - OPENAI_API_KEY
    - OPENAI_MODEL (optional, default "gpt-5.1")
    
    Uses the official OpenAI Python library.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: Model name (defaults to OPENAI_MODEL env var or gpt-5.1)
        """
        api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai library is required for OpenAIFeedbackClient. "
                "Install with: pip install openai>=1.0.0"
            )
        
        # New OpenAI client style
        self.client = OpenAI(api_key=api_key)
        self.model = model or os.getenv('OPENAI_MODEL', 'gpt-5-mini')
    
    def generate(self, prompt: str) -> Dict[str, Any]:
        """
        Send a prompt to OpenAI and parse strict JSON output.
        The prompt must tell the model to output ONLY JSON that matches
        the feedback schema; no extra text.
        
        Args:
            prompt: The feedback generation prompt string
        
        Returns:
            Dictionary matching the final_feedback_json schema
        
        Raises:
            Exception: If API call fails or response cannot be parsed
        """
        logger.info(f"Calling OpenAI API for feedback (model: {self.model})")
        
        try:
            # Use chat.completions.create (standard OpenAI API)
            # gpt-5-mini only supports default temperature (1), so we don't set it
            # For other models, we could use temperature=0.7
            create_params = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an IELTS Speaking tutor/examiner. Always respond with valid JSON only, no additional text."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "response_format": {"type": "json_object"},  # Request JSON mode
            }
            
            # Only set temperature for models that support it (not gpt-5-mini)
            if not self.model.startswith("gpt-5"):
                create_params["temperature"] = 0.7
            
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
                return data
            except json.JSONDecodeError as exc:
                logger.error(f"Failed to parse JSON from response: {exc}")
                logger.error(f"Response content: {content[:500]}")
                raise ValueError(f"Failed to parse JSON from OpenAI: {exc}") from exc
        
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise Exception(f"LLM API call failed: {e}")


class MockEvaluationClient:
    """
    Mock LLM client for testing.
    
    Returns a predefined response without making actual API calls.
    """
    
    def __init__(self, response: Dict):
        """
        Initialize with a mock response.
        
        Args:
            response: Dictionary to return when score() is called
        """
        self.response = response
        self.last_prompt = None
    
    def score(self, prompt: str) -> Dict:
        """
        Return the mock response and store the prompt.
        
        Args:
            prompt: The evaluation prompt (stored but not used)
        
        Returns:
            The predefined response dict
        """
        self.last_prompt = prompt
        return self.response


class MockFeedbackClient:
    """
    Mock LLM client for feedback generation testing.
    
    Returns a predefined response without making actual API calls.
    """
    
    def __init__(self, response: Dict):
        """
        Initialize with a mock response.
        
        Args:
            response: Dictionary to return when generate() is called
        """
        self.response = response
        self.last_prompt = None
    
    def generate(self, prompt: str) -> Dict:
        """
        Return the mock response and store the prompt.
        
        Args:
            prompt: The feedback prompt (stored but not used)
        
        Returns:
            The predefined response dict
        """
        self.last_prompt = prompt
        return self.response

