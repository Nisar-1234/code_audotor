import ast
import re
from typing import Any, Dict, List, Optional

from ..prompts.templates import TEST_GENERATOR_PROMPT
from .base_agent import BaseAgent


class TestGeneratorAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return TEST_GENERATOR_PROMPT

    def process_input(
        self, code_content: str, spec_context: Optional[str] = None, **kwargs
    ) -> str:
        if spec_context is None:
            spec_context = "No specification context provided"

        formatted_code = self._format_code_for_prompt(code_content, max_lines=100)

        return self.get_prompt_template().format(
            code_content=formatted_code, spec_context=spec_context
        )

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "test_suites" not in result:
            result["test_suites"] = []

        if "coverage_analysis" not in result:
            result["coverage_analysis"] = {
                "current_estimated_coverage": 0.0,
                "target_coverage": 85.0,
                "coverage_gap": 85.0,
                "critical_untested_paths": [],
            }

        if "recommendations" not in result:
            result["recommendations"] = []

        if "summary" not in result:
            result["summary"] = "Test generation completed"

        # Validate test suites
        for suite in result["test_suites"]:
            self._validate_test_suite(suite)

        return result

    def _validate_test_suite(self, suite: Dict[str, Any]):
        required_fields = ["suite_name", "framework", "test_cases"]
        for field in required_fields:
            if field not in suite:
                suite[field] = "Unknown" if field != "test_cases" else []

        # Validate each test case
        for test_case in suite.get("test_cases", []):
            self._validate_test_case(test_case)

    def _validate_test_case(self, test_case: Dict[str, Any]):
        required_fields = [
            "test_name",
            "test_type",
            "priority",
            "description",
            "test_code",
        ]
        for field in required_fields:
            if field not in test_case:
                test_case[field] = "Unknown"

        # Ensure valid test type
        valid_types = ["unit", "integration", "edge_case", "security", "performance"]
        if test_case["test_type"] not in valid_types:
            test_case["test_type"] = "unit"

        # Ensure valid priority
        valid_priorities = ["high", "medium", "low"]
        if test_case["priority"] not in valid_priorities:
            test_case["priority"] = "medium"

    def _analyze_functions_for_testing(self, code: str) -> List[Dict[str, Any]]:
        functions = []

        try:
            tree = ast.parse(code)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_info = {
                        "name": node.name,
                        "line": node.lineno,
                        "args": [arg.arg for arg in node.args.args],
                        "returns": self._extract_return_type(node),
                        "complexity": self._estimate_complexity(node),
                    }
                    functions.append(func_info)

        except SyntaxError:
            # If parsing fails, try to extract functions with regex
            functions = self._extract_functions_regex(code)

        return functions

    def _extract_return_type(self, node: ast.FunctionDef) -> str:
        if node.returns:
            if isinstance(node.returns, ast.Name):
                return node.returns.id
            elif isinstance(node.returns, ast.Constant):
                return str(node.returns.value)
        return "Unknown"

    def _estimate_complexity(self, node: ast.FunctionDef) -> int:
        complexity = 1

        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1

        return complexity

    def _extract_functions_regex(self, code: str) -> List[Dict[str, Any]]:
        functions = []
        pattern = r"def\s+(\w+)\s*\(([^)]*)\):"

        for match in re.finditer(pattern, code):
            func_name = match.group(1)
            args_str = match.group(2)
            args = [
                arg.strip().split("=")[0].strip()
                for arg in args_str.split(",")
                if arg.strip()
            ]

            functions.append(
                {
                    "name": func_name,
                    "line": code[: match.start()].count("\n") + 1,
                    "args": args,
                    "returns": "Unknown",
                    "complexity": 1,
                }
            )

        return functions
