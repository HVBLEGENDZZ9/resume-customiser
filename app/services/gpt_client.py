"""
GPT Client Service
Handles OpenAI API calls with retry logic and error handling.
"""
import json
import logging
import time
from typing import Any, Dict, Optional

from openai import OpenAI
from openai import APIError, RateLimitError, APIConnectionError

from ..config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_TEMPERATURE,
    MAX_RETRIES,
    RETRY_DELAY
)

logger = logging.getLogger(__name__)


class GPTClient:
    """Client for OpenAI GPT API calls."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the GPT client.
        
        Args:
            api_key: OpenAI API key (defaults to config value)
        """
        self.api_key = api_key or OPENAI_API_KEY
        if not self.api_key:
            raise ValueError("OpenAI API key is required")
        
        self.client = OpenAI(api_key=self.api_key)
        self.model = OPENAI_MODEL
        self.temperature = OPENAI_TEMPERATURE
    
    def chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        max_completion_tokens: int = 2000,
        response_format: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Make a chat completion request to OpenAI.
        
        Args:
            system_prompt: The system message
            user_prompt: The user message
            max_completion_tokens: Maximum tokens in response
            response_format: Optional response format specification
            
        Returns:
            The assistant's response content
            
        Raises:
            Exception: If all retries fail
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        last_error = None
        
        for attempt in range(MAX_RETRIES):
            try:
                logger.debug(f"GPT request attempt {attempt + 1}/{MAX_RETRIES}")
                
                kwargs = {
                    "model": self.model,
                    "messages": messages,
                    "max_completion_tokens": max_completion_tokens,
                    "temperature": self.temperature,
                }
                
                if response_format:
                    kwargs["response_format"] = response_format
                
                response = self.client.chat.completions.create(**kwargs)
                
                content = response.choices[0].message.content
                logger.info(f"GPT request successful, received {len(content)} chars")
                return content
                
            except RateLimitError as e:
                last_error = e
                wait_time = RETRY_DELAY * (2 ** attempt)
                logger.warning(f"Rate limited, waiting {wait_time}s before retry")
                time.sleep(wait_time)
                
            except APIConnectionError as e:
                last_error = e
                logger.warning(f"Connection error: {e}")
                time.sleep(RETRY_DELAY)
                
            except APIError as e:
                last_error = e
                logger.error(f"API error: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY)
                    
        logger.error(f"All {MAX_RETRIES} attempts failed")
        raise last_error or Exception("GPT request failed after all retries")
    
    def chat_completion_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_completion_tokens: int = 2000
    ) -> Dict[str, Any]:
        """
        Make a chat completion request expecting JSON response.
        
        Args:
            system_prompt: The system message
            user_prompt: The user message
            max_completion_tokens: Maximum tokens in response
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            json.JSONDecodeError: If response is not valid JSON
        """
        response = self.chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_completion_tokens=max_completion_tokens,
            response_format={"type": "json_object"}
        )
        
        # Clean response if wrapped in markdown
        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Raw response: {response}")
            raise


# Global client instance
_client: Optional[GPTClient] = None


def get_client(api_key: Optional[str] = None) -> GPTClient:
    """
    Get or create the global GPT client.
    
    Args:
        api_key: Optional API key override
        
    Returns:
        GPTClient instance
    """
    global _client
    if _client is None or api_key:
        _client = GPTClient(api_key)
    return _client
