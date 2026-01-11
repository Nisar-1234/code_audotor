import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)


@dataclass
class SonarIssue:
    """SonarQube issue information"""

    key: str
    rule: str
    severity: str
    component: str
    line: Optional[int]
    message: str
    type: str  # BUG, VULNERABILITY, CODE_SMELL
    debt: Optional[str]  # Technical debt


@dataclass
class SonarMetrics:
    """SonarQube metrics"""

    bugs: int
    vulnerabilities: int
    code_smells: int
    coverage: float
    duplicated_lines_density: float
    maintainability_rating: str
    reliability_rating: str
    security_rating: str
    lines_of_code: int


class SonarQubeIntegration:
    """SonarQube API integration for code quality metrics"""

    def __init__(self, url: Optional[str] = None, token: Optional[str] = None):
        self.url = (url or os.getenv("SONAR_URL", "")).rstrip("/")
        self.token = token or os.getenv("SONAR_TOKEN")

        if not self.url:
            logger.warning("SonarQube URL not provided. Integration disabled.")
        if not self.token:
            logger.warning("SonarQube token not provided. Integration disabled.")

        self.enabled = bool(self.url and self.token)

    def is_enabled(self) -> bool:
        """Check if SonarQube integration is enabled"""
        return self.enabled

    def get_project_issues(
        self,
        project_key: str,
        severity: Optional[str] = None,
        types: Optional[List[str]] = None,
    ) -> List[SonarIssue]:
        """Get issues for a project"""
        if not self.enabled:
            logger.warning("SonarQube integration not enabled")
            return []

        try:
            url = f"{self.url}/api/issues/search"
            params = {"componentKeys": project_key, "ps": 500}  # Page size

            if severity:
                params["severities"] = severity

            if types:
                params["types"] = ",".join(types)

            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            data = response.json()
            issues = []

            for issue_data in data.get("issues", []):
                issue = SonarIssue(
                    key=issue_data.get("key", ""),
                    rule=issue_data.get("rule", ""),
                    severity=issue_data.get("severity", "INFO"),
                    component=issue_data.get("component", ""),
                    line=issue_data.get("line"),
                    message=issue_data.get("message", ""),
                    type=issue_data.get("type", "CODE_SMELL"),
                    debt=issue_data.get("debt"),
                )
                issues.append(issue)

            logger.info(f"Retrieved {len(issues)} issues from SonarQube")
            return issues

        except Exception as e:
            logger.error(f"Failed to get SonarQube issues: {e}")
            return []

    def get_project_metrics(self, project_key: str) -> Optional[SonarMetrics]:
        """Get project metrics from SonarQube"""
        if not self.enabled:
            logger.warning("SonarQube integration not enabled")
            return None

        try:
            url = f"{self.url}/api/measures/component"
            metrics = [
                "bugs",
                "vulnerabilities",
                "code_smells",
                "coverage",
                "duplicated_lines_density",
                "maintainability_rating",
                "reliability_rating",
                "security_rating",
                "ncloc",
            ]

            params = {"component": project_key, "metricKeys": ",".join(metrics)}

            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            data = response.json()
            measures = data.get("component", {}).get("measures", [])

            # Parse metrics
            metric_values = {}
            for measure in measures:
                metric_key = measure.get("metric")
                value = measure.get("value", "0")
                metric_values[metric_key] = value

            sonar_metrics = SonarMetrics(
                bugs=int(metric_values.get("bugs", 0)),
                vulnerabilities=int(metric_values.get("vulnerabilities", 0)),
                code_smells=int(metric_values.get("code_smells", 0)),
                coverage=float(metric_values.get("coverage", 0.0)),
                duplicated_lines_density=float(
                    metric_values.get("duplicated_lines_density", 0.0)
                ),
                maintainability_rating=metric_values.get("maintainability_rating", "A"),
                reliability_rating=metric_values.get("reliability_rating", "A"),
                security_rating=metric_values.get("security_rating", "A"),
                lines_of_code=int(metric_values.get("ncloc", 0)),
            )

            logger.info(f"Retrieved metrics for project {project_key}")
            return sonar_metrics

        except Exception as e:
            logger.error(f"Failed to get SonarQube metrics: {e}")
            return None

    def get_project_analysis_status(self, project_key: str) -> Dict[str, Any]:
        """Get the latest analysis status for a project"""
        if not self.enabled:
            return {
                "status": "disabled",
                "message": "SonarQube integration not enabled",
            }

        try:
            url = f"{self.url}/api/ce/component"
            params = {"component": project_key}
            headers = {"Authorization": f"Bearer {self.token}"}

            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            data = response.json()
            tasks = data.get("queue", []) + data.get("current", [])

            if tasks:
                latest_task = tasks[0]
                return {
                    "status": latest_task.get("status", "UNKNOWN"),
                    "type": latest_task.get("type", "UNKNOWN"),
                    "submitted_at": latest_task.get("submittedAt"),
                    "started_at": latest_task.get("startedAt"),
                    "execution_time": latest_task.get("executionTimeMs"),
                }
            else:
                return {
                    "status": "no_tasks",
                    "message": "No recent analysis tasks found",
                }

        except Exception as e:
            logger.error(f"Failed to get analysis status: {e}")
            return {"status": "error", "message": str(e)}

    def get_quality_gate_status(self, project_key: str) -> Dict[str, Any]:
        """Get quality gate status for a project"""
        if not self.enabled:
            return {
                "status": "disabled",
                "message": "SonarQube integration not enabled",
            }

        try:
            url = f"{self.url}/api/qualitygates/project_status"
            params = {"projectKey": project_key}
            headers = {"Authorization": f"Bearer {self.token}"}

            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            data = response.json()
            project_status = data.get("projectStatus", {})

            return {
                "status": project_status.get("status", "UNKNOWN"),
                "conditions": project_status.get("conditions", []),
                "ignore_warnings": project_status.get("ignoredConditions", False),
            }

        except Exception as e:
            logger.error(f"Failed to get quality gate status: {e}")
            return {"status": "error", "message": str(e)}

    def convert_to_code_analysis_format(
        self, issues: List[SonarIssue]
    ) -> List[Dict[str, Any]]:
        """Convert SonarQube issues to our code analysis format"""
        converted_issues = []

        for issue in issues:
            # Map SonarQube severity to our severity levels
            severity_mapping = {
                "BLOCKER": "critical",
                "CRITICAL": "critical",
                "MAJOR": "high",
                "MINOR": "medium",
                "INFO": "low",
            }

            # Map SonarQube types to our categories
            category_mapping = {
                "BUG": "reliability",
                "VULNERABILITY": "security",
                "CODE_SMELL": "maintainability",
                "SECURITY_HOTSPOT": "security",
            }

            converted_issue = {
                "file": self._extract_file_from_component(issue.component),
                "line_start": issue.line or 1,
                "issue_type": issue.rule.split(":")[-1]
                if ":" in issue.rule
                else issue.rule,
                "category": category_mapping.get(issue.type, "general"),
                "severity": severity_mapping.get(issue.severity, "medium"),
                "description": issue.message,
                "recommendation": f"Fix {issue.type.lower()}: {issue.message}",
                "source": "SonarQube",
                "rule": issue.rule,
                "debt": issue.debt,
            }

            converted_issues.append(converted_issue)

        return converted_issues

    def _extract_file_from_component(self, component: str) -> str:
        """Extract file path from SonarQube component key"""
        # Component format is usually: project_key:file_path
        if ":" in component:
            return component.split(":", 1)[1]
        return component

    def get_project_summary(self, project_key: str) -> Dict[str, Any]:
        """Get a comprehensive summary of project quality"""
        if not self.enabled:
            return {"enabled": False, "message": "SonarQube integration not enabled"}

        summary = {"enabled": True, "project_key": project_key}

        # Get metrics
        metrics = self.get_project_metrics(project_key)
        if metrics:
            summary["metrics"] = {
                "bugs": metrics.bugs,
                "vulnerabilities": metrics.vulnerabilities,
                "code_smells": metrics.code_smells,
                "coverage": metrics.coverage,
                "duplicated_lines_density": metrics.duplicated_lines_density,
                "lines_of_code": metrics.lines_of_code,
                "ratings": {
                    "maintainability": metrics.maintainability_rating,
                    "reliability": metrics.reliability_rating,
                    "security": metrics.security_rating,
                },
            }

        # Get quality gate status
        quality_gate = self.get_quality_gate_status(project_key)
        summary["quality_gate"] = quality_gate

        # Get critical issues
        critical_issues = self.get_project_issues(
            project_key, severity="BLOCKER,CRITICAL"
        )
        summary["critical_issues_count"] = len(critical_issues)

        # Get security issues
        security_issues = self.get_project_issues(
            project_key, types=["VULNERABILITY", "SECURITY_HOTSPOT"]
        )
        summary["security_issues_count"] = len(security_issues)

        return summary

    def test_connection(self) -> Dict[str, Any]:
        """Test connection to SonarQube"""
        if not self.enabled:
            return {
                "success": False,
                "message": "SonarQube URL or token not configured",
            }

        try:
            url = f"{self.url}/api/system/status"
            headers = {"Authorization": f"Bearer {self.token}"}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()
            return {
                "success": True,
                "status": data.get("status", "UNKNOWN"),
                "version": data.get("version", "Unknown"),
            }

        except Exception as e:
            return {"success": False, "message": f"Connection failed: {e}"}
