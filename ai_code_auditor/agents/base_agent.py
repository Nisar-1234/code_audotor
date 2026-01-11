import logging
from abc import ABC, abstractmethod
from typing import Any, Dict

from ..utils.llm_client import JSONExtractor, LLMClient

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    def __init__(self, llm_client: LLMClient, config: Dict[str, Any]):
        self.llm_client = llm_client
        self.config = config
        self.timeout = config.get("timeout", 60)

    @abstractmethod
    def get_prompt_template(self) -> str:
        pass

    @abstractmethod
    def process_input(self, **kwargs) -> str:
        pass

    @abstractmethod
    def parse_output(self, response: str) -> Dict[str, Any]:
        pass

    def run(self, **kwargs) -> Dict[str, Any]:
        try:
            logger.info(f"Running {self.__class__.__name__}")

            # Process input and generate prompt
            prompt = self.process_input(**kwargs)

            # Call LLM
            response = self.llm_client.generate(
                prompt,
                max_tokens=self.config.get("max_tokens", 4000),
                temperature=self.config.get("temperature", 0.1),
            )

            # Parse output
            result = self.parse_output(response)
            result["agent"] = self.__class__.__name__
            result["success"] = True

            logger.info(f"{self.__class__.__name__} completed successfully")
            return result

        except Exception as e:
            logger.error(f"Error in {self.__class__.__name__}: {e}")
            return {
                "agent": self.__class__.__name__,
                "success": False,
                "error": str(e),
                "summary": f"Agent {self.__class__.__name__} failed: {e}",
            }

    def _format_code_for_prompt(self, code: str, max_lines: int = 100) -> str:
        lines = code.split("\n")
        if len(lines) > max_lines:
            return (
                "\n".join(lines[:max_lines])
                + f"\n... (truncated, {len(lines)} total lines)"
            )
        return code

    def _safe_json_parse(self, response: str) -> Dict[str, Any]:
        try:
            return JSONExtractor.extract_json(response)
        except Exception as e:
            logger.warning(f"JSON parsing failed in {self.__class__.__name__}: {e}")
            return {
                "summary": response[:500] + "..." if len(response) > 500 else response,
                "parse_error": str(e),
            }
