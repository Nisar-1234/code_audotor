import json
from typing import Any, Dict, List, Optional

from ..prompts.templates import QNA_AGENT_PROMPT
from .base_agent import BaseAgent


class QnAAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return QNA_AGENT_PROMPT

    def process_input(
        self,
        question: str,
        spec_context: Optional[Dict] = None,
        code_context: Optional[Dict] = None,
        test_context: Optional[Dict] = None,
        debug_context: Optional[Dict] = None,
        metrics_context: Optional[Dict] = None,
        report_context: Optional[Dict] = None,
        **kwargs,
    ) -> str:
        # Format contexts as strings
        contexts = {
            "spec_context": json.dumps(spec_context, indent=2)
            if spec_context
            else "No specification analysis available",
            "code_context": json.dumps(code_context, indent=2)
            if code_context
            else "No code analysis available",
            "test_context": json.dumps(test_context, indent=2)
            if test_context
            else "No test analysis available",
            "debug_context": json.dumps(debug_context, indent=2)
            if debug_context
            else "No debug analysis available",
            "metrics_context": json.dumps(metrics_context, indent=2)
            if metrics_context
            else "No metrics available",
            "report_context": json.dumps(report_context, indent=2)
            if report_context
            else "No report available",
        }

        return self.get_prompt_template().format(question=question, **contexts)

    def parse_output(self, response: str) -> Dict[str, Any]:
        result = self._safe_json_parse(response)

        # Ensure required fields exist with defaults
        if "answer" not in result:
            result[
                "answer"
            ] = "I'm unable to provide an answer based on the available information."

        if "supporting_evidence" not in result:
            result["supporting_evidence"] = []

        if "related_insights" not in result:
            result["related_insights"] = []

        if "recommended_actions" not in result:
            result["recommended_actions"] = []

        if "follow_up_questions" not in result:
            result["follow_up_questions"] = []

        if "confidence_level" not in result:
            result["confidence_level"] = "medium"

        if "summary" not in result:
            result["summary"] = (
                result["answer"][:100] + "..."
                if len(result["answer"]) > 100
                else result["answer"]
            )

        return result

    def answer_question_directly(
        self, question: str, analysis_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Answer questions directly using available analysis results without LLM"""

        question_lower = question.lower()
        answer = "I don't have enough information to answer this question."
        confidence = "low"
        supporting_evidence = []
        related_insights = []
        recommended_actions = []

        # Extract contexts from analysis results
        spec_results = analysis_results.get("spec_results")
        code_results = analysis_results.get("code_results")
        test_results = analysis_results.get("test_results")
        debug_results = analysis_results.get("debug_results")
        metrics_results = analysis_results.get("metrics_results")
        report_results = analysis_results.get("report_results")

        # Question pattern matching and response generation
        if any(
            keyword in question_lower for keyword in ["quality", "score", "overall"]
        ):
            answer, confidence, evidence = self._answer_quality_questions(
                question_lower, metrics_results
            )
            supporting_evidence.extend(evidence)

        elif any(
            keyword in question_lower
            for keyword in ["security", "vulnerability", "secure"]
        ):
            answer, confidence, evidence = self._answer_security_questions(
                question_lower, code_results, metrics_results
            )
            supporting_evidence.extend(evidence)

        elif any(
            keyword in question_lower for keyword in ["test", "coverage", "testing"]
        ):
            answer, confidence, evidence = self._answer_testing_questions(
                question_lower, test_results, metrics_results
            )
            supporting_evidence.extend(evidence)

        elif any(
            keyword in question_lower
            for keyword in ["error", "bug", "issue", "problem"]
        ):
            answer, confidence, evidence = self._answer_error_questions(
                question_lower, code_results, debug_results
            )
            supporting_evidence.extend(evidence)

        elif any(
            keyword in question_lower
            for keyword in ["specification", "requirements", "spec"]
        ):
            answer, confidence, evidence = self._answer_spec_questions(
                question_lower, spec_results
            )
            supporting_evidence.extend(evidence)

        elif any(
            keyword in question_lower
            for keyword in ["recommend", "suggestion", "improve", "fix"]
        ):
            answer, confidence, evidence = self._answer_recommendation_questions(
                question_lower, metrics_results, report_results
            )
            supporting_evidence.extend(evidence)

        # Generate related insights
        related_insights = self._generate_related_insights(
            question_lower, analysis_results
        )

        # Generate recommended actions
        recommended_actions = self._generate_recommended_actions(
            question_lower, analysis_results
        )

        # Generate follow-up questions
        follow_up_questions = self._generate_follow_up_questions(
            question_lower, analysis_results
        )

        return {
            "answer": answer,
            "supporting_evidence": supporting_evidence,
            "related_insights": related_insights,
            "recommended_actions": recommended_actions,
            "follow_up_questions": follow_up_questions,
            "confidence_level": confidence,
            "summary": answer[:100] + "..." if len(answer) > 100 else answer,
        }

    def _answer_quality_questions(
        self, question: str, metrics_results: Optional[Dict]
    ) -> tuple:
        if not metrics_results or "quality_metrics" not in metrics_results:
            return "Quality metrics are not available in the analysis.", "low", []

        metrics = metrics_results["quality_metrics"]
        overall_score = metrics.get("overall_quality_score", 0)

        answer = f"The overall quality score is {overall_score:.1f}/100. "

        if overall_score >= 80:
            answer += (
                "This indicates good code quality with minor areas for improvement."
            )
        elif overall_score >= 60:
            answer += (
                "This indicates fair code quality with several areas needing attention."
            )
        else:
            answer += (
                "This indicates poor code quality requiring significant improvements."
            )

        evidence = [
            {
                "source": "MetricsAgent",
                "finding": f"Overall quality score: {overall_score:.1f}/100",
                "location": "Quality metrics analysis",
            }
        ]

        return answer, "high", evidence

    def _answer_security_questions(
        self,
        question: str,
        code_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> tuple:
        security_info = []
        evidence = []

        if code_results and "issues" in code_results:
            security_issues = [
                issue
                for issue in code_results["issues"]
                if "security" in issue.get("category", "").lower()
                or "security" in issue.get("issue_type", "").lower()
            ]

            if security_issues:
                critical_security = [
                    i for i in security_issues if i.get("severity") == "critical"
                ]
                high_security = [
                    i for i in security_issues if i.get("severity") == "high"
                ]

                security_info.append(f"Found {len(security_issues)} security issues")
                if critical_security:
                    security_info.append(
                        f"{len(critical_security)} critical security issues"
                    )
                if high_security:
                    security_info.append(
                        f"{len(high_security)} high-severity security issues"
                    )

                evidence.append(
                    {
                        "source": "CodeAnalyzerAgent",
                        "finding": f"{len(security_issues)} security issues identified",
                        "location": "Code analysis",
                    }
                )

        if metrics_results and "quality_metrics" in metrics_results:
            security_score = metrics_results["quality_metrics"].get(
                "security_score", 100
            )
            security_info.append(f"Security score: {security_score:.1f}/100")

            evidence.append(
                {
                    "source": "MetricsAgent",
                    "finding": f"Security score: {security_score:.1f}/100",
                    "location": "Metrics analysis",
                }
            )

        if security_info:
            answer = "Security analysis reveals: " + "; ".join(security_info) + "."
            confidence = "high"
        else:
            answer = "No significant security issues were identified in the analysis."
            confidence = "medium"

        return answer, confidence, evidence

    def _answer_testing_questions(
        self,
        question: str,
        test_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> tuple:
        if not test_results and not metrics_results:
            return "Testing information is not available in the analysis.", "low", []

        test_info = []
        evidence = []

        if test_results and "coverage_analysis" in test_results:
            coverage = test_results["coverage_analysis"].get(
                "current_estimated_coverage", 0
            )
            target = test_results["coverage_analysis"].get("target_coverage", 85)
            gap = test_results["coverage_analysis"].get("coverage_gap", 0)

            test_info.append(f"Current test coverage: {coverage:.1f}%")
            test_info.append(f"Target coverage: {target:.1f}%")
            if gap > 0:
                test_info.append(f"Coverage gap: {gap:.1f}%")

            evidence.append(
                {
                    "source": "TestGeneratorAgent",
                    "finding": f"Test coverage: {coverage:.1f}%",
                    "location": "Test analysis",
                }
            )

        if test_results and "test_suites" in test_results:
            total_tests = sum(
                len(suite.get("test_cases", []))
                for suite in test_results["test_suites"]
            )
            if total_tests > 0:
                test_info.append(f"Generated {total_tests} test cases")

        if metrics_results and "quality_metrics" in metrics_results:
            test_score = metrics_results["quality_metrics"].get(
                "test_coverage_score", 0
            )
            test_info.append(f"Test coverage score: {test_score:.1f}/100")

        if test_info:
            answer = "Testing analysis shows: " + "; ".join(test_info) + "."
            confidence = "high"
        else:
            answer = "Limited testing information is available in the analysis."
            confidence = "low"

        return answer, confidence, evidence

    def _answer_error_questions(
        self, question: str, code_results: Optional[Dict], debug_results: Optional[Dict]
    ) -> tuple:
        error_info = []
        evidence = []

        if code_results and "issues" in code_results:
            critical_issues = [
                i for i in code_results["issues"] if i.get("severity") == "critical"
            ]
            high_issues = [
                i for i in code_results["issues"] if i.get("severity") == "high"
            ]

            if critical_issues:
                error_info.append(f"{len(critical_issues)} critical issues")
                evidence.append(
                    {
                        "source": "CodeAnalyzerAgent",
                        "finding": f"{len(critical_issues)} critical issues found",
                        "location": "Static code analysis",
                    }
                )

            if high_issues:
                error_info.append(f"{len(high_issues)} high-severity issues")

        if debug_results and "error_analysis" in debug_results:
            error_analysis = debug_results["error_analysis"]
            error_type = error_analysis.get("error_type", "Unknown")
            severity = error_analysis.get("severity", "unknown")

            error_info.append(
                f"Runtime error detected: {error_type} (severity: {severity})"
            )
            evidence.append(
                {
                    "source": "DebugAgent",
                    "finding": f"Runtime error: {error_type}",
                    "location": "Error log analysis",
                }
            )

        if error_info:
            answer = "Error analysis reveals: " + "; ".join(error_info) + "."
            confidence = "high"
        else:
            answer = "No significant errors or issues were identified in the analysis."
            confidence = "medium"

        return answer, confidence, evidence

    def _answer_spec_questions(
        self, question: str, spec_results: Optional[Dict]
    ) -> tuple:
        if not spec_results:
            return "Specification analysis is not available.", "low", []

        spec_info = []
        evidence = []

        if "coverage_metrics" in spec_results:
            coverage_metrics = spec_results["coverage_metrics"]
            total_req = coverage_metrics.get("total_requirements", 0)
            implemented = coverage_metrics.get("implemented", 0)
            coverage = coverage_metrics.get("overall_coverage", 0)

            spec_info.append(f"Total requirements: {total_req}")
            spec_info.append(f"Implemented: {implemented}")
            spec_info.append(f"Coverage: {coverage*100:.1f}%")

            evidence.append(
                {
                    "source": "SpecParserAgent",
                    "finding": f"Specification coverage: {coverage*100:.1f}%",
                    "location": "Specification analysis",
                }
            )

        if "gaps" in spec_results:
            gaps = spec_results["gaps"]
            missing = gaps.get("missing_requirements", [])
            extra = gaps.get("extra_implementations", [])

            if missing:
                spec_info.append(f"{len(missing)} missing requirements")
            if extra:
                spec_info.append(f"{len(extra)} extra implementations")

        if spec_info:
            answer = "Specification analysis shows: " + "; ".join(spec_info) + "."
            confidence = "high"
        else:
            answer = "Limited specification information is available."
            confidence = "low"

        return answer, confidence, evidence

    def _answer_recommendation_questions(
        self,
        question: str,
        metrics_results: Optional[Dict],
        report_results: Optional[Dict],
    ) -> tuple:
        recommendations = []
        evidence = []

        if metrics_results and "recommendations" in metrics_results:
            recommendations.extend(metrics_results["recommendations"])
            evidence.append(
                {
                    "source": "MetricsAgent",
                    "finding": f'{len(metrics_results["recommendations"])} recommendations generated',
                    "location": "Metrics analysis",
                }
            )

        if report_results and "executive_summary" in report_results:
            exec_summary = report_results["executive_summary"]
            if "recommended_actions" in exec_summary:
                recommendations.extend(exec_summary["recommended_actions"])

        if recommendations:
            answer = (
                "Key recommendations include: " + "; ".join(recommendations[:5]) + "."
            )
            confidence = "high"
        else:
            answer = (
                "No specific recommendations are available in the current analysis."
            )
            confidence = "low"

        return answer, confidence, evidence

    def _generate_related_insights(
        self, question: str, analysis_results: Dict[str, Any]
    ) -> List[str]:
        insights = []

        # Add insights based on available data
        if "metrics_results" in analysis_results:
            metrics = analysis_results["metrics_results"]
            if "quality_metrics" in metrics:
                overall_score = metrics["quality_metrics"].get(
                    "overall_quality_score", 0
                )
                if overall_score < 70:
                    insights.append(
                        "Overall quality score indicates need for improvement"
                    )

        if "code_results" in analysis_results:
            code_results = analysis_results["code_results"]
            if "issues" in code_results and len(code_results["issues"]) > 10:
                insights.append("High number of code issues detected")

        return insights[:3]  # Limit to 3 insights

    def _generate_recommended_actions(
        self, question: str, analysis_results: Dict[str, Any]
    ) -> List[str]:
        actions = []

        # Generate actions based on question context and available data
        if any(keyword in question for keyword in ["quality", "improve"]):
            if "metrics_results" in analysis_results:
                metrics = analysis_results["metrics_results"]
                if "recommendations" in metrics:
                    actions.extend(metrics["recommendations"][:3])

        return actions

    def _generate_follow_up_questions(
        self, question: str, analysis_results: Dict[str, Any]
    ) -> List[str]:
        questions = []

        # Generate contextual follow-up questions
        if "quality" in question:
            questions.extend(
                [
                    "What are the main factors affecting code quality?",
                    "How can we improve the overall quality score?",
                    "What is the timeline for quality improvements?",
                ]
            )
        elif "security" in question:
            questions.extend(
                [
                    "What are the most critical security vulnerabilities?",
                    "How can we improve the security score?",
                    "Are there any compliance requirements to consider?",
                ]
            )
        elif "test" in question:
            questions.extend(
                [
                    "What areas need more test coverage?",
                    "What types of tests should be prioritized?",
                    "How can we improve test quality?",
                ]
            )

        return questions[:3]  # Limit to 3 follow-up questions
