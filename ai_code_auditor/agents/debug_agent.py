import re
from typing import Any, Dict, List, Optional

from ..prompts.templates import DEBUG_AGENT_PROMPT
from .base_agent import BaseAgent


class DebugAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return DEBUG_AGENT_PROMPT

    def process_input(
        self, logs_content: str, code_context: Optional[str] = None, **kwargs
    ) -> str:
        if code_context is None:
            code_context = "No code context provided"

        formatted_logs = self._format_logs_for_prompt(logs_content)
        formatted_code = self._format_code_for_prompt(code_context, max_lines=50)

        return self.get_prompt_template().format(
            logs_content=formatted_logs, code_context=formatted_code
        )

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "error_analysis" not in result:
            result["error_analysis"] = {
                "error_type": "Unknown",
                "severity": "medium",
                "affected_components": [],
                "user_impact": "Unknown impact",
                "frequency": "unknown",
            }

        if "root_cause" not in result:
            result["root_cause"] = {
                "primary_cause": "Unable to determine root cause",
                "contributing_factors": [],
                "file_location": "Unknown",
                "line_numbers": [],
                "code_snippet": "",
            }

        if "solutions" not in result:
            result["solutions"] = []

        if "prevention_strategies" not in result:
            result["prevention_strategies"] = []

        if "monitoring_recommendations" not in result:
            result["monitoring_recommendations"] = []

        if "summary" not in result:
            result["summary"] = "Debug analysis completed"

        return result

    def _format_logs_for_prompt(self, logs: str) -> str:
        lines = logs.split("\n")

        # Filter and prioritize important log lines
        important_lines = []
        error_patterns = [
            r"error",
            r"exception",
            r"fail",
            r"traceback",
            r"warning",
            r"critical",
            r"fatal",
        ]

        for line in lines:
            line = line.strip()
            if line:
                # Check if line contains error information
                if any(
                    re.search(pattern, line, re.IGNORECASE)
                    for pattern in error_patterns
                ):
                    important_lines.append(line)
                elif len(important_lines) < 100:  # Include some context
                    important_lines.append(line)

        # Limit to reasonable size
        if len(important_lines) > 150:
            important_lines = important_lines[:150] + ["... (logs truncated)"]

        return "\n".join(important_lines)

    def _extract_stack_trace(self, logs: str) -> List[Dict[str, Any]]:
        stack_frames = []

        # Pattern to match Python stack traces
        trace_pattern = r'File "([^"]+)", line (\d+), in (.+)'

        for match in re.finditer(trace_pattern, logs):
            file_path = match.group(1)
            line_number = int(match.group(2))
            function_name = match.group(3)

            stack_frames.append(
                {"file": file_path, "line": line_number, "function": function_name}
            )

        return stack_frames

    def _extract_error_types(self, logs: str) -> List[str]:
        error_types = []

        # Common error patterns
        error_patterns = [
            r"(\w*Error): (.+)",
            r"(\w*Exception): (.+)",
            r"(\w*Warning): (.+)",
        ]

        for pattern in error_patterns:
            matches = re.finditer(pattern, logs)
            for match in matches:
                error_type = match.group(1)
                if error_type not in error_types:
                    error_types.append(error_type)

        return error_types

    def _analyze_log_patterns(self, logs: str) -> Dict[str, Any]:
        analysis = {
            "error_count": 0,
            "warning_count": 0,
            "stack_traces": [],
            "error_types": [],
            "repeated_errors": [],
        }

        lines = logs.split("\n")
        error_line_counts = {}

        for line in lines:
            line_lower = line.lower()

            if "error" in line_lower:
                analysis["error_count"] += 1
                # Track repeated errors
                if line in error_line_counts:
                    error_line_counts[line] += 1
                else:
                    error_line_counts[line] = 1

            if "warning" in line_lower:
                analysis["warning_count"] += 1

        # Extract stack traces
        analysis["stack_traces"] = self._extract_stack_trace(logs)

        # Extract error types
        analysis["error_types"] = self._extract_error_types(logs)

        # Find repeated errors (occurring more than once)
        analysis["repeated_errors"] = [
            {"error": error, "count": count}
            for error, count in error_line_counts.items()
            if count > 1
        ]

        return analysis

    def _suggest_fixes(self, error_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        suggestions = []

        # Common error type suggestions
        error_fixes = {
            "AttributeError": {
                "description": "Check if object has the attribute before accessing",
                "implementation": 'if hasattr(obj, "attribute"):\n    obj.attribute',
                "priority": "high",
            },
            "TypeError": {
                "description": "Verify argument types and function signatures",
                "implementation": "isinstance(value, expected_type)",
                "priority": "high",
            },
            "ValueError": {
                "description": "Add input validation and error handling",
                "implementation": "if value in valid_values:\n    process(value)",
                "priority": "medium",
            },
            "KeyError": {
                "description": "Use .get() method or check key existence",
                "implementation": "dict.get(key, default_value)",
                "priority": "medium",
            },
            "IndexError": {
                "description": "Check list bounds before accessing",
                "implementation": "if 0 <= index < len(list):\n    value = list[index]",
                "priority": "medium",
            },
        }

        for error_type in error_analysis.get("error_types", []):
            if error_type in error_fixes:
                fix_info = error_fixes[error_type]
                suggestions.append(
                    {
                        "solution_type": "immediate_fix",
                        "priority": fix_info["priority"],
                        "description": fix_info["description"],
                        "implementation": fix_info["implementation"],
                        "effort_estimate": "15-30 minutes",
                        "risk_level": "low",
                    }
                )

        return suggestions
