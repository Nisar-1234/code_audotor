from typing import Any, Dict, List, Optional

from ..prompts.templates import METRICS_AGENT_PROMPT
from .base_agent import BaseAgent


class MetricsAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return METRICS_AGENT_PROMPT

    def process_input(
        self,
        spec_results: Optional[Dict] = None,
        code_results: Optional[Dict] = None,
        test_results: Optional[Dict] = None,
        debug_results: Optional[Dict] = None,
        **kwargs,
    ) -> str:
        # Format all results for the prompt
        spec_str = (
            str(spec_results) if spec_results else "No specification analysis available"
        )
        code_str = str(code_results) if code_results else "No code analysis available"
        test_str = str(test_results) if test_results else "No test analysis available"
        debug_str = (
            str(debug_results) if debug_results else "No debug analysis available"
        )

        return self.get_prompt_template().format(
            spec_results=spec_str,
            code_results=code_str,
            test_results=test_str,
            debug_results=debug_str,
        )

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "quality_metrics" not in result:
            result["quality_metrics"] = {
                "overall_quality_score": 0.0,
                "defect_density": 0.0,
                "maintainability_index": 100.0,
                "security_score": 100.0,
                "test_coverage_score": 0.0,
                "specification_compliance": 0.0,
                "technical_debt_hours": 0.0,
            }

        if "trend_indicators" not in result:
            result["trend_indicators"] = {
                "quality_direction": "stable",
                "risk_level": "low",
                "readiness_score": 0.0,
            }

        if "benchmarks" not in result:
            result["benchmarks"] = {
                "industry_average": {
                    "quality_score": 75.0,
                    "defect_density": 3.1,
                    "test_coverage": 70.0,
                },
                "performance_vs_benchmark": "average",
            }

        if "recommendations" not in result:
            result["recommendations"] = []

        if "summary" not in result:
            result["summary"] = "Metrics calculation completed"

        # Validate and compute metrics
        self._validate_and_compute_metrics(result)

        return result

    def _validate_and_compute_metrics(self, result: Dict[str, Any]):
        """Validate and compute metrics from agent results"""
        metrics = result["quality_metrics"]

        # Ensure all scores are within valid ranges (0-100)
        score_fields = [
            "overall_quality_score",
            "security_score",
            "test_coverage_score",
            "specification_compliance",
        ]
        for field in score_fields:
            if field in metrics:
                metrics[field] = max(0.0, min(100.0, float(metrics[field])))

        # Ensure maintainability index is within range (0-171 is typical, but we'll use 0-100)
        if "maintainability_index" in metrics:
            metrics["maintainability_index"] = max(
                0.0, min(100.0, float(metrics["maintainability_index"]))
            )

    def compute_metrics_from_agents(
        self,
        spec_results: Optional[Dict] = None,
        code_results: Optional[Dict] = None,
        test_results: Optional[Dict] = None,
        debug_results: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Compute metrics directly from agent results without LLM"""

        # Initialize metrics
        metrics = {
            "overall_quality_score": 0.0,
            "defect_density": 0.0,
            "maintainability_index": 100.0,
            "security_score": 100.0,
            "test_coverage_score": 0.0,
            "specification_compliance": 0.0,
            "technical_debt_hours": 0.0,
        }

        # Compute defect density from code analysis
        if code_results and "issues" in code_results:
            issues = code_results["issues"]
            metrics["defect_density"] = self._calculate_defect_density(issues)
            metrics["security_score"] = self._calculate_security_score(issues)
            metrics["maintainability_index"] = self._calculate_maintainability_index(
                issues
            )
            metrics["technical_debt_hours"] = self._calculate_technical_debt(issues)

        # Compute test coverage from test analysis
        if test_results and "coverage_analysis" in test_results:
            coverage = test_results["coverage_analysis"]
            metrics["test_coverage_score"] = coverage.get(
                "current_estimated_coverage", 0.0
            )

        # Compute specification compliance from spec analysis
        if spec_results and "coverage_metrics" in spec_results:
            spec_coverage = spec_results["coverage_metrics"]
            metrics["specification_compliance"] = (
                spec_coverage.get("overall_coverage", 0.0) * 100
            )

        # Compute overall quality score as weighted average
        metrics["overall_quality_score"] = self._calculate_overall_quality_score(
            metrics
        )

        # Compute trend indicators
        trend_indicators = {
            "quality_direction": "stable",
            "risk_level": self._assess_risk_level(metrics, code_results, debug_results),
            "readiness_score": metrics["overall_quality_score"],
        }

        # Benchmarks
        benchmarks = {
            "industry_average": {
                "quality_score": 75.0,
                "defect_density": 3.1,
                "test_coverage": 70.0,
            },
            "performance_vs_benchmark": self._compare_to_benchmark(metrics),
        }

        # Generate recommendations
        recommendations = self._generate_recommendations(
            metrics, code_results, test_results, spec_results
        )

        return {
            "quality_metrics": metrics,
            "trend_indicators": trend_indicators,
            "benchmarks": benchmarks,
            "recommendations": recommendations,
            "summary": f"Quality score: {metrics['overall_quality_score']:.1f}/100",
        }

    def _calculate_defect_density(self, issues: List[Dict]) -> float:
        """Calculate defect density (issues per 1000 lines of code)"""
        if not issues:
            return 0.0

        # Estimate lines of code (this is a rough estimate)
        estimated_loc = 1000  # Default assumption

        # Count critical and high severity issues more heavily
        weighted_issues = 0
        for issue in issues:
            severity = issue.get("severity", "medium").lower()
            if severity == "critical":
                weighted_issues += 3
            elif severity == "high":
                weighted_issues += 2
            elif severity == "medium":
                weighted_issues += 1
            else:  # low
                weighted_issues += 0.5

        return (weighted_issues / estimated_loc) * 1000

    def _calculate_security_score(self, issues: List[Dict]) -> float:
        """Calculate security score based on security-related issues"""
        if not issues:
            return 100.0

        security_issues = [
            issue
            for issue in issues
            if "security" in issue.get("category", "").lower()
            or "security" in issue.get("issue_type", "").lower()
        ]

        if not security_issues:
            return 100.0

        # Deduct points based on severity
        deductions = 0
        for issue in security_issues:
            severity = issue.get("severity", "medium").lower()
            if severity == "critical":
                deductions += 20
            elif severity == "high":
                deductions += 10
            elif severity == "medium":
                deductions += 5
            else:  # low
                deductions += 2

        return max(0.0, 100.0 - deductions)

    def _calculate_maintainability_index(self, issues: List[Dict]) -> float:
        """Calculate maintainability index"""
        if not issues:
            return 100.0

        # Count maintainability-related issues
        maintainability_issues = [
            issue
            for issue in issues
            if any(
                keyword in issue.get("issue_type", "").lower()
                for keyword in [
                    "long",
                    "complex",
                    "duplicate",
                    "large",
                    "maintainability",
                ]
            )
        ]

        if not maintainability_issues:
            return 100.0

        # Deduct points based on number and severity of issues
        deductions = 0
        for issue in maintainability_issues:
            severity = issue.get("severity", "medium").lower()
            if severity == "critical":
                deductions += 15
            elif severity == "high":
                deductions += 8
            elif severity == "medium":
                deductions += 4
            else:  # low
                deductions += 2

        return max(0.0, 100.0 - deductions)

    def _calculate_technical_debt(self, issues: List[Dict]) -> float:
        """Estimate technical debt in hours"""
        if not issues:
            return 0.0

        total_hours = 0.0
        for issue in issues:
            # Estimate effort based on severity and type
            severity = issue.get("severity", "medium").lower()
            issue_type = issue.get("issue_type", "").lower()

            if severity == "critical":
                base_hours = 4.0
            elif severity == "high":
                base_hours = 2.0
            elif severity == "medium":
                base_hours = 1.0
            else:  # low
                base_hours = 0.5

            # Adjust based on issue type
            if any(keyword in issue_type for keyword in ["security", "vulnerability"]):
                base_hours *= 1.5
            elif any(
                keyword in issue_type for keyword in ["refactor", "large", "complex"]
            ):
                base_hours *= 2.0

            total_hours += base_hours

        return total_hours

    def _calculate_overall_quality_score(self, metrics: Dict[str, float]) -> float:
        """Calculate weighted overall quality score"""
        weights = {
            "security_score": 0.25,
            "maintainability_index": 0.20,
            "test_coverage_score": 0.20,
            "specification_compliance": 0.15,
        }

        # Defect density contributes negatively
        defect_penalty = min(
            20.0, metrics["defect_density"] * 5
        )  # Cap penalty at 20 points

        weighted_score = 0.0
        total_weight = 0.0

        for metric, weight in weights.items():
            if metric in metrics:
                weighted_score += metrics[metric] * weight
                total_weight += weight

        if total_weight > 0:
            base_score = weighted_score / total_weight
        else:
            base_score = 50.0  # Default if no metrics available

        # Apply defect penalty
        final_score = max(0.0, base_score - defect_penalty)

        return round(final_score, 1)

    def _assess_risk_level(
        self,
        metrics: Dict[str, float],
        code_results: Optional[Dict],
        debug_results: Optional[Dict],
    ) -> str:
        """Assess overall risk level"""
        risk_factors = []

        # Security risk
        if metrics["security_score"] < 70:
            risk_factors.append("security")

        # Quality risk
        if metrics["overall_quality_score"] < 60:
            risk_factors.append("quality")

        # Test coverage risk
        if metrics["test_coverage_score"] < 50:
            risk_factors.append("testing")

        # Critical issues
        if code_results and "issues" in code_results:
            critical_issues = [
                i for i in code_results["issues"] if i.get("severity") == "critical"
            ]
            if critical_issues:
                risk_factors.append("critical_issues")

        # Active errors
        if debug_results and debug_results.get("error_analysis", {}).get(
            "severity"
        ) in ["critical", "high"]:
            risk_factors.append("active_errors")

        if len(risk_factors) >= 3:
            return "critical"
        elif len(risk_factors) >= 2:
            return "high"
        elif len(risk_factors) >= 1:
            return "medium"
        else:
            return "low"

    def _get_benchmark_score(self, value, benchmark, lower_is_better=False):
        """Compares a single metric value to its benchmark and returns a score."""
        if lower_is_better:
            if value < benchmark * 0.8:
                return 1
            if value > benchmark * 1.2:
                return -1
        else:
            if value > benchmark * 1.1:
                return 1
            if value < benchmark * 0.9:
                return -1
        return 0

    def _compare_to_benchmark(self, metrics: Dict[str, float]) -> str:
        """Compare metrics to industry benchmarks"""
        benchmarks = {
            "overall_quality_score": 75.0,
            "defect_density": 3.1,  # Lower is better
            "test_coverage_score": 70.0,
        }

        scores = []
        if "overall_quality_score" in metrics:
            scores.append(
                self._get_benchmark_score(
                    metrics["overall_quality_score"],
                    benchmarks["overall_quality_score"],
                )
            )
        if "defect_density" in metrics:
            scores.append(
                self._get_benchmark_score(
                    metrics["defect_density"],
                    benchmarks["defect_density"],
                    lower_is_better=True,
                )
            )
        if "test_coverage_score" in metrics:
            scores.append(
                self._get_benchmark_score(
                    metrics["test_coverage_score"], benchmarks["test_coverage_score"]
                )
            )

        if not scores:
            return "average"

        avg_score = sum(scores) / len(scores)
        if avg_score > 0.3:
            return "above_average"
        if avg_score < -0.3:
            return "below_average"
        return "average"

    def _generate_recommendations(
        self,
        metrics: Dict[str, float],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        spec_results: Optional[Dict],
    ) -> List[str]:
        """Generate recommendations based on metrics"""
        recommendations = []

        # Security recommendations
        if metrics["security_score"] < 80:
            recommendations.append(
                "Address security vulnerabilities to improve security score"
            )

        # Test coverage recommendations
        if metrics["test_coverage_score"] < 70:
            recommendations.append(
                f"Increase test coverage from {metrics['test_coverage_score']:.1f}% to at least 70%"
            )

        # Maintainability recommendations
        if metrics["maintainability_index"] < 70:
            recommendations.append("Refactor complex code to improve maintainability")

        # Specification compliance
        if metrics["specification_compliance"] < 80:
            recommendations.append(
                "Improve specification compliance by implementing missing requirements"
            )

        # Technical debt
        if metrics["technical_debt_hours"] > 20:
            recommendations.append(
                f"Address technical debt (estimated {metrics['technical_debt_hours']:.1f} hours)"
            )

        # Code issues
        if code_results and "issues" in code_results:
            critical_issues = [
                i for i in code_results["issues"] if i.get("severity") == "critical"
            ]
            if critical_issues:
                recommendations.append(
                    f"Fix {len(critical_issues)} critical code issues immediately"
                )

        return recommendations
