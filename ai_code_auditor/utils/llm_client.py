import json
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import openai
except ImportError:
    openai = None

logger = logging.getLogger(__name__)


class LLMClient(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        pass


class AnthropicClient(LLMClient):
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        if not anthropic:
            raise ImportError(
                "anthropic package is required. Install with: pip install anthropic"
            )

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate(
        self, prompt: str, max_tokens: int = 4000, temperature: float = 0.1
    ) -> str:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise


class OpenAIClient(LLMClient):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        if not openai:
            raise ImportError(
                "openai package is required. Install with: pip install openai"
            )

        self.client = openai.OpenAI(api_key=api_key)
        self.model = model

    def generate(
        self, prompt: str, max_tokens: int = 4000, temperature: float = 0.1
    ) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise


def create_llm_client(
    provider: str, model: str, api_key: Optional[str] = None
) -> LLMClient:
    if not api_key:
        if provider == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY")
        elif provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError(f"API key not found for provider {provider}")

    if provider == "anthropic":
        return AnthropicClient(api_key, model)
    elif provider == "openai":
        return OpenAIClient(api_key, model)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


class JSONExtractor:
    @staticmethod
    def extract_json(text: str) -> Dict[Any, Any]:
        text = text.strip()

        # Try to find JSON block using regex
        import re

        # Look for content between ```json and ```
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            json_str = match.group(1)
        else:
            # If no markdown block, find the first '{' and last '}'
            start_idx = text.find("{")
            end_idx = text.rfind("}")
            if start_idx != -1 and end_idx != -1:
                json_str = text[start_idx : end_idx + 1]
            else:
                json_str = text  # Assume the whole text is JSON

        try:
            return json.loads(json_str.strip())
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON: {e}")
            return {"error": "Failed to parse JSON response", "raw_text": text}
