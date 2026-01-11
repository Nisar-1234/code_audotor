import ast
import re
from typing import Any, Dict, List

from ..prompts.templates import CODE_ANALYZER_PROMPT
from .base_agent import BaseAgent


class CodeAnalyzerAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return CODE_ANALYZER_PROMPT

    def process_input(self, code_content: str, **kwargs) -> str:
        # Format code for analysis
        formatted_code = self._format_code_for_prompt(code_content, max_lines=150)

        return self.get_prompt_template().format(code_content=formatted_code)

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "issues" not in result:
            result["issues"] = []

        if "metrics" not in result:
            result["metrics"] = {
                "total_issues": 0,
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "complexity_score": 0.0,
                "maintainability_index": 100.0,
            }

        if "summary" not in result:
            result["summary"] = "Code analysis completed"

        # Validate and enrich issues
        for issue in result["issues"]:
            self._validate_issue(issue)

        return result

    def _validate_issue(self, issue: Dict[str, Any]):
        required_fields = ["file", "issue_type", "severity", "description"]
        for field in required_fields:
            if field not in issue:
                issue[field] = "Unknown"

        # Ensure severity is valid
        valid_severities = ["critical", "high", "medium", "low"]
        if issue["severity"].lower() not in valid_severities:
            issue["severity"] = "medium"

        # Add default fields if missing
        if "line_start" not in issue:
            issue["line_start"] = 1
        if "recommendation" not in issue:
            issue["recommendation"] = "Review and refactor as needed"

    def _analyze_python_code(self, code: str) -> List[Dict[str, Any]]:
        issues = []

        try:
            tree = ast.parse(code)
            analyzer = PythonCodeAnalyzer()
            analyzer.visit(tree)
            issues.extend(analyzer.issues)
        except SyntaxError as e:
            issues.append(
                {
                    "file": "current_file",
                    "line_start": e.lineno or 1,
                    "issue_type": "SyntaxError",
                    "severity": "critical",
                    "description": f"Syntax error: {e.msg}",
                    "recommendation": "Fix syntax error",
                }
            )

        return issues

    def _basic_static_analysis(self, code: str) -> List[Dict[str, Any]]:
        issues = []
        lines = code.split("\n")

        for i, line in enumerate(lines, 1):
            # Check for common issues
            if len(line) > 120:
                issues.append(
                    {
                        "file": "current_file",
                        "line_start": i,
                        "issue_type": "LongLine",
                        "severity": "low",
                        "description": f"Line exceeds 120 characters ({len(line)} chars)",
                        "recommendation": "Break line into multiple lines",
                    }
                )

            # Check for potential security issues
            if re.search(r"eval\s*\(", line):
                issues.append(
                    {
                        "file": "current_file",
                        "line_start": i,
                        "issue_type": "SecurityRisk",
                        "severity": "high",
                        "description": "Use of eval() function detected",
                        "recommendation": "Avoid eval() - use safer alternatives",
                    }
                )

            # Check for TODO/FIXME comments
            if re.search(r"#.*(?:TODO|FIXME|HACK)", line, re.IGNORECASE):
                issues.append(
                    {
                        "file": "current_file",
                        "line_start": i,
                        "issue_type": "TechnicalDebt",
                        "severity": "low",
                        "description": "TODO/FIXME comment found",
                        "recommendation": "Address technical debt item",
                    }
                )

        return issues


class PythonCodeAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.issues = []
        self.function_lengths = {}
        self.class_methods = {}

    def visit_FunctionDef(self, node):
        # Check function length
        if hasattr(node, "end_lineno") and node.end_lineno:
            length = node.end_lineno - node.lineno
            if length > 50:
                self.issues.append(
                    {
                        "file": "current_file",
                        "line_start": node.lineno,
                        "issue_type": "LongMethod",
                        "severity": "medium",
                        "description": f"Function {node.name} is {length} lines long",
                        "recommendation": "Consider breaking into smaller functions",
                    }
                )

        # Check for too many parameters
        if len(node.args.args) > 7:
            self.issues.append(
                {
                    "file": "current_file",
                    "line_start": node.lineno,
                    "issue_type": "TooManyParameters",
                    "severity": "medium",
                    "description": f"Function {node.name} has {len(node.args.args)} parameters",
                    "recommendation": "Consider using a parameter object or reducing parameters",
                }
            )

        self.generic_visit(node)

    def visit_ClassDef(self, node):
        # Count methods in class
        methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
        if len(methods) > 20:
            self.issues.append(
                {
                    "file": "current_file",
                    "line_start": node.lineno,
                    "issue_type": "LargeClass",
                    "severity": "medium",
                    "description": f"Class {node.name} has {len(methods)} methods",
                    "recommendation": "Consider splitting into smaller classes",
                }
            )

        self.generic_visit(node)
