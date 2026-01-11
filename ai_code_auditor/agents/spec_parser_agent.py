import re
from typing import Any, Dict, Optional

from ..prompts.templates import SPEC_PARSER_PROMPT
from .base_agent import BaseAgent


class SpecParserAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return SPEC_PARSER_PROMPT

    def process_input(
        self, spec_text: str, code_summary: Optional[str] = None, **kwargs
    ) -> str:
        if code_summary is None:
            code_summary = "Code summary not provided"

        return self.get_prompt_template().format(
            spec_text=self._format_spec_text(spec_text), code_summary=code_summary
        )

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "requirements" not in result:
            result["requirements"] = []

        if "coverage_metrics" not in result:
            result["coverage_metrics"] = {
                "total_requirements": 0,
                "implemented": 0,
                "partial": 0,
                "missing": 0,
                "overall_coverage": 0.0,
            }

        if "gaps" not in result:
            result["gaps"] = {"missing_requirements": [], "extra_implementations": []}

        if "summary" not in result:
            result["summary"] = "Specification analysis completed"

        return result

    def _format_spec_text(self, spec_text: str) -> str:
        # Clean and format specification text
        lines = spec_text.split("\n")
        formatted_lines = []

        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)

        # Limit to reasonable length for prompt
        if len(formatted_lines) > 200:
            formatted_lines = formatted_lines[:200] + ["... (specification truncated)"]

        return "\n".join(formatted_lines)

    def _extract_requirements_from_text(self, spec_text: str) -> list:
        requirements = []

        # Common patterns for requirements
        patterns = [
            r"(?:shall|must|should|will|requirement)\s+(.+?)(?:\.|$)",
            r"REQ-\d+[:\s]+(.+?)(?:\.|$)",
            r"(?:The system|User|Application)\s+(?:shall|must|should|will)\s+(.+?)(?:\.|$)",
        ]

        req_id = 1
        for pattern in patterns:
            matches = re.finditer(pattern, spec_text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                requirement_text = match.group(1).strip()
                if len(requirement_text) > 10:  # Filter out very short matches
                    requirements.append(
                        {
                            "id": f"REQ-{req_id:03d}",
                            "text": requirement_text,
                            "category": "functional",  # Default category
                            "priority": "medium",  # Default priority
                            "source_line": match.start(),
                        }
                    )
                    req_id += 1

        return requirements[:50]  # Limit to 50 requirements
