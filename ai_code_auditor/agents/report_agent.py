import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..prompts.templates import REPORT_AGENT_PROMPT
from .base_agent import BaseAgent


class ReportAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return REPORT_AGENT_PROMPT

    def process_input(
        self,
        spec_results: Optional[Dict] = None,
        code_results: Optional[Dict] = None,
        test_results: Optional[Dict] = None,
        debug_results: Optional[Dict] = None,
        metrics_results: Optional[Dict] = None,
        **kwargs,
    ) -> str:
        # Format all results for the prompt
        spec_str = (
            json.dumps(spec_results, indent=2)
            if spec_results
            else "No specification analysis available"
        )
        code_str = (
            json.dumps(code_results, indent=2)
            if code_results
            else "No code analysis available"
        )
        test_str = (
            json.dumps(test_results, indent=2)
            if test_results
            else "No test analysis available"
        )
        debug_str = (
            json.dumps(debug_results, indent=2)
            if debug_results
            else "No debug analysis available"
        )
        metrics_str = (
            json.dumps(metrics_results, indent=2)
            if metrics_results
            else "No metrics available"
        )

        return self.get_prompt_template().format(
            spec_results=spec_str,
            code_results=code_str,
            test_results=test_str,
            debug_results=debug_str,
            metrics_results=metrics_str,
        )

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "executive_summary" not in result:
            result["executive_summary"] = {
                "overall_assessment": "Assessment could not be completed",
                "key_findings": [],
                "business_impact": "Unknown impact",
                "recommended_actions": [],
                "timeline_estimate": "Unknown timeline",
            }

        if "quality_dashboard" not in result:
            result["quality_dashboard"] = {
                "overall_score": 0.0,
                "status": "unknown",
                "key_metrics": {},
            }

        if "risk_assessment" not in result:
            result["risk_assessment"] = []

        if "action_plan" not in result:
            result["action_plan"] = {
                "immediate_actions": [],
                "short_term": "No short-term actions identified",
                "long_term": "No long-term actions identified",
            }

        if "detailed_findings" not in result:
            result["detailed_findings"] = {
                "by_category": {},
                "by_component": {},
                "technical_details": "No detailed findings available",
            }

        # Generate markdown report
        result["report_markdown"] = self._generate_markdown_report(result)

        if "summary" not in result:
            result["summary"] = "Audit report generated"

        return result

    def generate_direct_report(
        self,
        spec_results: Optional[Dict] = None,
        code_results: Optional[Dict] = None,
        test_results: Optional[Dict] = None,
        debug_results: Optional[Dict] = None,
        metrics_results: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Generate report directly from agent results without LLM"""

        # Extract key information from each agent
        overall_score = 0.0
        if metrics_results and "quality_metrics" in metrics_results:
            overall_score = metrics_results["quality_metrics"].get(
                "overall_quality_score", 0.0
            )

        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            overall_score,
            spec_results,
            code_results,
            test_results,
            debug_results,
            metrics_results,
        )

        # Generate quality dashboard
        quality_dashboard = self._generate_quality_dashboard(metrics_results)

        # Generate risk assessment
        risk_assessment = self._generate_risk_assessment(
            code_results, debug_results, metrics_results
        )

        # Generate action plan
        action_plan = self._generate_action_plan(
            code_results, test_results, metrics_results
        )

        # Generate detailed findings
        detailed_findings = self._generate_detailed_findings(
            spec_results, code_results, test_results, debug_results
        )

        report = {
            "executive_summary": executive_summary,
            "quality_dashboard": quality_dashboard,
            "risk_assessment": risk_assessment,
            "action_plan": action_plan,
            "detailed_findings": detailed_findings,
            "appendices": self._generate_appendices(),
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "agents_used": self._get_agents_used(
                    spec_results,
                    code_results,
                    test_results,
                    debug_results,
                    metrics_results,
                ),
            },
        }

        # Generate markdown report
        report["report_markdown"] = self._generate_markdown_report(report)
        report[
            "summary"
        ] = f"Audit completed with overall quality score: {overall_score:.1f}/100"

        return report

    def _get_overall_assessment(self, overall_score: float) -> str:
        """Determines the overall assessment string based on the score."""
        if overall_score >= 80:
            return "The codebase demonstrates good quality with minor areas needing attention"
        if overall_score >= 60:
            return "The codebase demonstrates fair quality with several areas needing improvement"
        return "The codebase demonstrates poor quality with significant areas requiring immediate attention"

    def _extract_key_findings(
        self,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
    ) -> List[str]:
        """Extracts key findings from all agent results."""
        key_findings = []
        if code_results and "issues" in code_results:
            critical_issues = [
                i for i in code_results["issues"] if i.get("severity") == "critical"
            ]
            if critical_issues:
                key_findings.append(
                    f"{len(critical_issues)} critical code issues require immediate attention"
                )
        if debug_results and debug_results.get("error_analysis", {}).get(
            "severity"
        ) in ["critical", "high"]:
            key_findings.append(
                "Active runtime errors detected that impact system stability"
            )
        if test_results and "coverage_analysis" in test_results:
            coverage = test_results["coverage_analysis"].get(
                "current_estimated_coverage", 0
            )
            if coverage < 70:
                key_findings.append(
                    f"Test coverage is below recommended threshold at {coverage:.1f}%"
                )
        if spec_results and "coverage_metrics" in spec_results:
            spec_coverage = spec_results["coverage_metrics"].get("overall_coverage", 0)
            if spec_coverage < 0.8:
                key_findings.append(
                    f"Specification compliance is low at {spec_coverage*100:.1f}%"
                )
        return key_findings

    def _estimate_timeline(self, metrics_results: Optional[Dict]) -> str:
        """Estimates the timeline for improvements based on technical debt."""
        if not metrics_results or "quality_metrics" not in metrics_results:
            return "Timeline assessment requires metrics analysis"

        debt_hours = metrics_results["quality_metrics"].get("technical_debt_hours", 0)
        if debt_hours > 40:
            return "6-8 weeks for comprehensive improvements"
        if debt_hours > 20:
            return (
                "3-4 weeks for critical fixes, 6-8 weeks for comprehensive improvements"
            )
        return "2-3 weeks for critical fixes, 4-6 weeks for comprehensive improvements"

    def _generate_executive_summary(
        self,
        overall_score: float,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> Dict[str, Any]:
        """Generate executive summary"""
        assessment = self._get_overall_assessment(overall_score)
        key_findings = self._extract_key_findings(
            spec_results, code_results, test_results, debug_results
        )
        timeline = self._estimate_timeline(metrics_results)

        recommended_actions = []
        if metrics_results and "recommendations" in metrics_results:
            recommended_actions.extend(
                metrics_results["recommendations"][:5]
            )  # Top 5 recommendations

        return {
            "overall_assessment": assessment,
            "key_findings": key_findings,
            "business_impact": self._assess_business_impact(
                overall_score, key_findings
            ),
            "recommended_actions": recommended_actions,
            "timeline_estimate": timeline,
        }

    def _assess_business_impact(
        self, overall_score: float, key_findings: List[str]
    ) -> str:
        """Assess business impact based on quality metrics"""
        if overall_score < 50:
            return "High risk of production issues, customer impact, and increased maintenance costs"
        elif overall_score < 70:
            return "Moderate risk of technical debt accumulation and decreased development velocity"
        else:
            return "Low risk with good maintainability and development efficiency"

    def _generate_quality_dashboard(
        self, metrics_results: Optional[Dict]
    ) -> Dict[str, Any]:
        """Generate quality dashboard summary"""
        if not metrics_results or "quality_metrics" not in metrics_results:
            return {"overall_score": 0.0, "status": "unknown", "key_metrics": {}}

        metrics = metrics_results["quality_metrics"]
        overall_score = metrics.get("overall_quality_score", 0.0)

        # Determine status
        if overall_score >= 80:
            status = "good"
        elif overall_score >= 60:
            status = "fair"
        else:
            status = "needs_improvement"

        # Key metrics with status
        key_metrics = {}
        for metric, value in metrics.items():
            if metric in [
                "security_score",
                "maintainability_index",
                "test_coverage_score",
            ]:
                if value >= 80:
                    metric_status = "good"
                elif value >= 60:
                    metric_status = "fair"
                else:
                    metric_status = "needs_improvement"

                key_metrics[metric] = {"score": value, "status": metric_status}

        return {
            "overall_score": overall_score,
            "status": status,
            "key_metrics": key_metrics,
        }

    def _generate_risk_assessment(
        self,
        code_results: Optional[Dict],
        debug_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> List[Dict[str, Any]]:
        """Generate risk assessment"""
        risks = []

        # Security risks
        if code_results and "issues" in code_results:
            security_issues = [
                i
                for i in code_results["issues"]
                if "security" in i.get("category", "").lower()
                or "security" in i.get("issue_type", "").lower()
            ]
            if security_issues:
                critical_security = [
                    i for i in security_issues if i.get("severity") == "critical"
                ]
                risk_level = "critical" if critical_security else "high"
                risks.append(
                    {
                        "risk_category": "security",
                        "risk_level": risk_level,
                        "description": f"{len(security_issues)} security issues identified",
                        "potential_impact": "Data breaches, unauthorized access, compliance violations",
                        "mitigation_strategy": "Immediate security audit and remediation of critical vulnerabilities",
                    }
                )

        # Performance risks
        if debug_results and debug_results.get("error_analysis", {}).get(
            "error_type"
        ) in ["PerformanceError", "TimeoutError"]:
            risks.append(
                {
                    "risk_category": "performance",
                    "risk_level": "high",
                    "description": "Performance issues detected in runtime analysis",
                    "potential_impact": "System slowdowns, user experience degradation, resource waste",
                    "mitigation_strategy": "Performance profiling and optimization of critical paths",
                }
            )

        # Maintainability risks
        if metrics_results and "quality_metrics" in metrics_results:
            maintainability = metrics_results["quality_metrics"].get(
                "maintainability_index", 100
            )
            if maintainability < 60:
                risks.append(
                    {
                        "risk_category": "maintainability",
                        "risk_level": "medium",
                        "description": f"Low maintainability index: {maintainability:.1f}",
                        "potential_impact": "Increased development time, higher bug rates, developer frustration",
                        "mitigation_strategy": "Code refactoring and architectural improvements",
                    }
                )

        return risks

    def _generate_action_plan(
        self,
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> Dict[str, Any]:
        """Generate prioritized action plan"""
        immediate_actions = []
        short_term_actions = []
        long_term_actions = []

        # Immediate actions (critical issues)
        if code_results and "issues" in code_results:
            critical_issues = [
                i for i in code_results["issues"] if i.get("severity") == "critical"
            ]
            for issue in critical_issues[:3]:  # Top 3 critical issues
                immediate_actions.append(
                    {
                        "action": f"Fix {issue.get('issue_type', 'issue')} in {issue.get('file', 'unknown file')}",
                        "priority": "critical",
                        "effort": "2-4 hours",
                        "owner": "development_team",
                        "deadline": "within 24 hours",
                    }
                )

        # Short-term actions (2-4 weeks)
        if test_results and "coverage_analysis" in test_results:
            coverage = test_results["coverage_analysis"].get(
                "current_estimated_coverage", 0
            )
            if coverage < 70:
                short_term_actions.append(
                    f"Increase test coverage from {coverage:.1f}% to 80%"
                )

        # Long-term actions (3-6 months)
        if metrics_results and "quality_metrics" in metrics_results:
            debt_hours = metrics_results["quality_metrics"].get(
                "technical_debt_hours", 0
            )
            if debt_hours > 20:
                long_term_actions.append("Systematic technical debt reduction program")

        return {
            "immediate_actions": immediate_actions,
            "short_term": "; ".join(short_term_actions)
            if short_term_actions
            else "No short-term actions required",
            "long_term": "; ".join(long_term_actions)
            if long_term_actions
            else "No long-term actions required",
        }

    def _generate_detailed_findings(
        self,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
    ) -> Dict[str, Any]:
        """Generate detailed findings organized by category and component"""
        by_category = {}
        by_component = {}

        # Organize code issues by category
        if code_results and "issues" in code_results:
            for issue in code_results["issues"]:
                category = issue.get("category", "general")
                if category not in by_category:
                    by_category[category] = []
                by_category[category].append(issue)

                # Organize by component (file)
                component = issue.get("file", "unknown")
                if component not in by_component:
                    by_component[component] = []
                by_component[component].append(issue)

        technical_details = []
        if spec_results:
            technical_details.append(
                f"Specification analysis: {spec_results.get('summary', 'No summary')}"
            )
        if code_results:
            technical_details.append(
                f"Code analysis: {code_results.get('summary', 'No summary')}"
            )
        if test_results:
            technical_details.append(
                f"Test analysis: {test_results.get('summary', 'No summary')}"
            )
        if debug_results:
            technical_details.append(
                f"Debug analysis: {debug_results.get('summary', 'No summary')}"
            )

        return {
            "by_category": by_category,
            "by_component": by_component,
            "technical_details": "; ".join(technical_details),
        }

    def _generate_appendices(self) -> Dict[str, Any]:
        """Generate appendices with methodology and references"""
        return {
            "methodology": "Multi-agent AI analysis using specialized agents for different aspects of code quality",
            "tools_used": [
                "Static code analysis",
                "LLM-based review",
                "Metrics computation",
                "Test analysis",
            ],
            "references": [
                "SOLID principles",
                "Clean Code practices",
                "IEEE software quality standards",
            ],
        }

    def _get_agents_used(
        self,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> List[str]:
        """Get list of agents that were used"""
        agents = []
        if spec_results:
            agents.append("SpecParserAgent")
        if code_results:
            agents.append("CodeAnalyzerAgent")
        if test_results:
            agents.append("TestGeneratorAgent")
        if debug_results:
            agents.append("DebugAgent")
        if metrics_results:
            agents.append("MetricsAgent")
        agents.append("ReportAgent")
        return agents

    def _generate_markdown_report(self, report_data: Dict[str, Any]) -> str:
        """Generate markdown formatted report"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        markdown = f"""# AI Code Quality Audit Report

**Generated:** {timestamp}

## Executive Summary

**Overall Assessment:** {report_data.get('executive_summary', {}).get('overall_assessment', 'Assessment unavailable')}

### Key Findings
"""

        key_findings = report_data.get("executive_summary", {}).get("key_findings", [])
        for finding in key_findings:
            markdown += f"- {finding}\n"

        markdown += f"""
**Business Impact:** {report_data.get('executive_summary', {}).get('business_impact', 'Impact assessment unavailable')}

**Timeline Estimate:** {report_data.get('executive_summary', {}).get('timeline_estimate', 'Timeline unavailable')}

## Quality Dashboard

**Overall Score:** {report_data.get('quality_dashboard', {}).get('overall_score', 'N/A')}/100

**Status:** {report_data.get('quality_dashboard', {}).get('status', 'Unknown').title()}

### Key Metrics
"""

        key_metrics = report_data.get("quality_dashboard", {}).get("key_metrics", {})
        for metric, data in key_metrics.items():
            metric_name = metric.replace("_", " ").title()
            score = data.get("score", "N/A")
            status = data.get("status", "unknown").title()
            markdown += f"- **{metric_name}:** {score} ({status})\n"

        markdown += "\n## Risk Assessment\n\n"

        risks = report_data.get("risk_assessment", [])
        for risk in risks:
            markdown += f"### {risk.get('risk_category', 'Unknown').title()} Risk - {risk.get('risk_level', 'Unknown').title()}\n\n"
            markdown += (
                f"**Description:** {risk.get('description', 'No description')}\n\n"
            )
            markdown += f"**Potential Impact:** {risk.get('potential_impact', 'Unknown impact')}\n\n"
            markdown += f"**Mitigation Strategy:** {risk.get('mitigation_strategy', 'No strategy defined')}\n\n"

        markdown += "## Action Plan\n\n"

        action_plan = report_data.get("action_plan", {})

        markdown += "### Immediate Actions (24-48 hours)\n\n"
        immediate_actions = action_plan.get("immediate_actions", [])
        if immediate_actions:
            for action in immediate_actions:
                if isinstance(action, dict):
                    markdown += f"- **{action.get('action', 'Unknown action')}** "
                    markdown += f"(Priority: {action.get('priority', 'unknown')}, "
                    markdown += f"Effort: {action.get('effort', 'unknown')}, "
                    markdown += f"Deadline: {action.get('deadline', 'unknown')})\n"
                else:
                    markdown += f"- {action}\n"
        else:
            markdown += "No immediate actions required.\n"

        markdown += f"\n### Short-term (2-4 weeks)\n\n{action_plan.get('short_term', 'No short-term actions defined')}\n\n"
        markdown += f"### Long-term (3-6 months)\n\n{action_plan.get('long_term', 'No long-term actions defined')}\n\n"

        markdown += "## Recommendations\n\n"
        recommendations = report_data.get("executive_summary", {}).get(
            "recommended_actions", []
        )
        for rec in recommendations:
            markdown += f"- {rec}\n"

        markdown += f"\n---\n\n*Report generated by AI Code Auditor at {timestamp}*"

        return markdown
