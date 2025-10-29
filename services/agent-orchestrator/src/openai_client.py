"""
Azure OpenAI client for AI suggestion generation.
Implements GPT-4 integration with retry logic and error handling.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from typing import Optional, List, Dict, Any
from openai import AzureOpenAI
from openai import OpenAIError, RateLimitError, APIError
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from resilience import circuit_breaker, CircuitBreakerOpenError

logger = logging.getLogger(__name__)


class OpenAIClientError(Exception):
    """Base exception for OpenAI client errors."""
    pass


class AzureOpenAIClient:
    """
    Azure OpenAI client for generating AI suggestions.

    Features:
    - GPT-4 integration
    - Retry logic with exponential backoff
    - Circuit breaker for fault tolerance
    - Token usage tracking
    """

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        deployment: str = "gpt-4-1106-preview",
        api_version: str = "2024-02-15-preview",
        temperature: float = 0.3,
        max_tokens: int = 4000
    ):
        """
        Initialize Azure OpenAI client.

        Args:
            endpoint: Azure OpenAI endpoint URL
            api_key: API key
            deployment: Model deployment name
            api_version: API version
            temperature: Temperature for generation (0-1)
            max_tokens: Maximum tokens for response
        """
        self.endpoint = endpoint
        self.deployment = deployment
        self.api_version = api_version
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Initialize OpenAI client
        self.client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=api_version
        )

        logger.info(
            f"Azure OpenAI client initialized: deployment={deployment}, "
            f"temperature={temperature}"
        )

    @circuit_breaker(
        failure_threshold=5,
        recovery_timeout=60,
        expected_exception=OpenAIClientError,
        name="azure_openai"
    )
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=20),
        retry=retry_if_exception_type((RateLimitError, APIError))
    )
    async def generate_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[dict] = None
    ) -> Dict[str, Any]:
        """
        Generate completion using Azure OpenAI.

        Args:
            messages: List of message dicts with role and content
            temperature: Override default temperature
            max_tokens: Override default max tokens
            response_format: Optional response format (e.g., {"type": "json_object"})

        Returns:
            Dict with response content, usage, and metadata

        Raises:
            OpenAIClientError: If generation fails
        """
        try:
            # Use defaults if not overridden
            temp = temperature if temperature is not None else self.temperature
            tokens = max_tokens if max_tokens is not None else self.max_tokens

            logger.debug(
                f"Generating completion: temperature={temp}, max_tokens={tokens}"
            )

            # Create completion
            kwargs = {
                "model": self.deployment,
                "messages": messages,
                "temperature": temp,
                "max_tokens": tokens
            }

            if response_format:
                kwargs["response_format"] = response_format

            response = self.client.chat.completions.create(**kwargs)

            # Extract response data
            content = response.choices[0].message.content
            finish_reason = response.choices[0].finish_reason

            # Extract usage
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }

            logger.info(
                f"Completion generated successfully: "
                f"tokens={usage['total_tokens']}, finish_reason={finish_reason}"
            )

            return {
                "content": content,
                "finish_reason": finish_reason,
                "usage": usage,
                "model": self.deployment
            }

        except RateLimitError as e:
            logger.warning(f"Rate limit hit, retrying: {str(e)}")
            raise

        except APIError as e:
            logger.error(f"Azure OpenAI API error: {str(e)}")
            raise OpenAIClientError(f"API error: {str(e)}")

        except OpenAIError as e:
            logger.error(f"OpenAI error: {str(e)}")
            raise OpenAIClientError(f"OpenAI error: {str(e)}")

        except CircuitBreakerOpenError:
            logger.error("Circuit breaker open for Azure OpenAI")
            raise

        except Exception as e:
            logger.error(f"Unexpected error in OpenAI completion: {str(e)}")
            raise OpenAIClientError(f"Unexpected error: {str(e)}")

    async def generate_structured_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None
    ) -> str:
        """
        Generate structured completion with system and user prompts.

        Args:
            system_prompt: System message (instructions)
            user_prompt: User message (input)
            temperature: Override default temperature

        Returns:
            Generated response content

        Raises:
            OpenAIClientError: If generation fails
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = await self.generate_completion(
            messages=messages,
            temperature=temperature
        )

        return response["content"]

    async def generate_json_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None
    ) -> str:
        """
        Generate JSON-formatted completion.

        Args:
            system_prompt: System message (instructions)
            user_prompt: User message (input)
            temperature: Override default temperature

        Returns:
            Generated JSON response

        Raises:
            OpenAIClientError: If generation fails
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = await self.generate_completion(
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"}
        )

        return response["content"]

    async def health_check(self) -> bool:
        """
        Check if Azure OpenAI is accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            # Simple test completion
            messages = [{"role": "user", "content": "test"}]

            await self.generate_completion(
                messages=messages,
                max_tokens=5
            )

            return True

        except Exception as e:
            logger.warning(f"Azure OpenAI health check failed: {e}")
            return False
