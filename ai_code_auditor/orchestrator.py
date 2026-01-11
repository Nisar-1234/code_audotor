import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import yaml

from .agents.code_analyzer_agent import CodeAnalyzerAgent
from .agents.debug_agent import DebugAgent
from .agents.metrics_agent import MetricsAgent
from .agents.qna_agent import QnAAgent
from .agents.report_agent import ReportAgent
from .agents.spec_parser_agent import SpecParserAgent
from .agents.test_generator_agent import TestGeneratorAgent
from .utils.llm_client import LLMClient, create_llm_client

logger = logging.getLogger(__name__)


@dataclass
class AuditInput:
    """Input data for code audit"""

    code_content: str
    spec_document: Optional[str] = None
    error_logs: Optional[str] = None
    config_overrides: Optional[Dict[str, Any]] = None


@dataclass
class AuditResult:
    """Complete audit result"""

    spec_analysis: Optional[Dict[str, Any]] = None
    code_analysis: Optional[Dict[str, Any]] = None
    test_analysis: Optional[Dict[str, Any]] = None
    debug_analysis: Optional[Dict[str, Any]] = None
    metrics_analysis: Optional[Dict[str, Any]] = None
    final_report: Optional[Dict[str, Any]] = None
    success: bool = True
    errors: List[str] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class Orchestrator:
    """Main orchestrator for AI Code Quality Auditor"""

    def __init__(
        self, config_path: Optional[str] = None, llm_client: Optional[LLMClient] = None
    ):
        self.config = self._load_config(config_path)
        self.llm_client = llm_client or self._create_llm_client()
        self.agents = self._initialize_agents()

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """Load configuration from file"""
        if config_path is None:
            # Look for config.yaml in the same directory as this file
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(current_dir, "config.yaml")

        try:
            with open(config_path, "r") as file:
                config = yaml.safe_load(file)
                logger.info(f"Loaded configuration from {config_path}")
                return config
        except FileNotFoundError:
            logger.warning(
                f"Configuration file not found: {config_path}. Using defaults."
            )
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading configuration: {e}. Using defaults.")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            "llm": {
                "provider": "anthropic",
                "model": "claude-3-sonnet-20240229",
                "api_key_env": "ANTHROPIC_API_KEY",
                "max_tokens": 4000,
                "temperature": 0.1,
            },
            "orchestrator": {
                "enabled_agents": [
                    "spec_parser",
                    "code_analyzer",
                    "test_generator",
                    "debug_agent",
                    "metrics_agent",
                    "report_agent",
                    "qna_agent",
                ],
                "timeouts": {
                    "spec_parser": 30,
                    "code_analyzer": 60,
                    "test_generator": 45,
                    "debug_agent": 30,
                    "metrics_agent": 15,
                    "report_agent": 30,
                    "qna_agent": 20,
                },
            },
            "quality_thresholds": {
                "min_quality_score": 70,
                "max_defect_density": 1.0,
                "min_test_coverage": 80,
                "max_complexity": 10,
            },
        }

    def _create_llm_client(self) -> LLMClient:
        """Create LLM client from configuration"""
        llm_config = self.config.get("llm", {})
        provider = llm_config.get("provider", "anthropic")
        model = llm_config.get("model", "claude-3-sonnet-20240229")
        api_key_env = llm_config.get("api_key_env", "ANTHROPIC_API_KEY")

        api_key = os.getenv(api_key_env)
        if not api_key:
            raise ValueError(
                f"API key not found in environment variable: {api_key_env}"
            )

        return create_llm_client(provider, model, api_key)

    def _initialize_agents(self) -> Dict[str, Any]:
        """Initialize all agents"""
        agent_config = {
            "max_tokens": self.config.get("llm", {}).get("max_tokens", 4000),
            "temperature": self.config.get("llm", {}).get("temperature", 0.1),
        }

        agents = {}
        enabled_agents = self.config.get("orchestrator", {}).get("enabled_agents", [])
        timeouts = self.config.get("orchestrator", {}).get("timeouts", {})

        if "spec_parser" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("spec_parser", 30)
            agents["spec_parser"] = SpecParserAgent(self.llm_client, config)

        if "code_analyzer" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("code_analyzer", 60)
            agents["code_analyzer"] = CodeAnalyzerAgent(self.llm_client, config)

        if "test_generator" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("test_generator", 45)
            agents["test_generator"] = TestGeneratorAgent(self.llm_client, config)

        if "debug_agent" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("debug_agent", 30)
            agents["debug_agent"] = DebugAgent(self.llm_client, config)

        if "metrics_agent" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("metrics_agent", 15)
            agents["metrics_agent"] = MetricsAgent(self.llm_client, config)

        if "report_agent" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("report_agent", 30)
            agents["report_agent"] = ReportAgent(self.llm_client, config)

        if "qna_agent" in enabled_agents:
            config = agent_config.copy()
            config["timeout"] = timeouts.get("qna_agent", 20)
            agents["qna_agent"] = QnAAgent(self.llm_client, config)

        logger.info(f"Initialized {len(agents)} agents: {list(agents.keys())}")
        return agents

    def audit(self, audit_input: AuditInput) -> AuditResult:
        """Perform complete code audit"""
        logger.info("Starting comprehensive code audit")

        result = AuditResult()

        try:
            # Step 1: Specification Analysis (if spec provided)
            if audit_input.spec_document and "spec_parser" in self.agents:
                logger.info("Running specification analysis")
                result.spec_analysis = self._run_spec_analysis(
                    audit_input.spec_document, audit_input.code_content
                )

            # Step 2: Code Analysis
            if "code_analyzer" in self.agents:
                logger.info("Running code analysis")
                result.code_analysis = self._run_code_analysis(audit_input.code_content)

            # Step 3: Test Generation
            if "test_generator" in self.agents:
                logger.info("Running test generation")
                result.test_analysis = self._run_test_generation(
                    audit_input.code_content, result.spec_analysis
                )

            # Step 4: Debug Analysis (if logs provided)
            if audit_input.error_logs and "debug_agent" in self.agents:
                logger.info("Running debug analysis")
                result.debug_analysis = self._run_debug_analysis(
                    audit_input.error_logs, audit_input.code_content
                )

            # Step 5: Metrics Computation
            if "metrics_agent" in self.agents:
                logger.info("Computing quality metrics")
                result.metrics_analysis = self._run_metrics_analysis(
                    result.spec_analysis,
                    result.code_analysis,
                    result.test_analysis,
                    result.debug_analysis,
                )

            # Step 6: Final Report Generation
            if "report_agent" in self.agents:
                logger.info("Generating final report")
                result.final_report = self._run_report_generation(
                    result.spec_analysis,
                    result.code_analysis,
                    result.test_analysis,
                    result.debug_analysis,
                    result.metrics_analysis,
                )

            logger.info("Code audit completed successfully")

        except Exception as e:
            logger.error(f"Error during audit: {e}")
            result.success = False
            result.errors.append(str(e))

        return result

    def _run_spec_analysis(
        self, spec_document: str, code_content: str
    ) -> Dict[str, Any]:
        """Run specification analysis"""
        try:
            agent = self.agents["spec_parser"]
            code_summary = self._generate_code_summary(code_content)
            return agent.run(spec_text=spec_document, code_summary=code_summary)
        except Exception as e:
            logger.error(f"Specification analysis failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Specification analysis failed",
            }

    def _run_code_analysis(self, code_content: str) -> Dict[str, Any]:
        """Run code analysis"""
        try:
            agent = self.agents["code_analyzer"]
            return agent.run(code_content=code_content)
        except Exception as e:
            logger.error(f"Code analysis failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Code analysis failed",
            }

    def _run_test_generation(
        self, code_content: str, spec_analysis: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Run test generation"""
        try:
            agent = self.agents["test_generator"]
            spec_context = str(spec_analysis) if spec_analysis else None
            return agent.run(code_content=code_content, spec_context=spec_context)
        except Exception as e:
            logger.error(f"Test generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Test generation failed",
            }

    def _run_debug_analysis(self, error_logs: str, code_content: str) -> Dict[str, Any]:
        """Run debug analysis"""
        try:
            agent = self.agents["debug_agent"]
            return agent.run(logs_content=error_logs, code_context=code_content)
        except Exception as e:
            logger.error(f"Debug analysis failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Debug analysis failed",
            }

    def _run_metrics_analysis(
        self,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
    ) -> Dict[str, Any]:
        """Run metrics analysis"""
        try:
            agent = self.agents["metrics_agent"]
            # Use direct computation if LLM fails
            try:
                return agent.run(
                    spec_results=spec_results,
                    code_results=code_results,
                    test_results=test_results,
                    debug_results=debug_results,
                )
            except Exception:
                # Fallback to direct computation
                return agent.compute_metrics_from_agents(
                    spec_results, code_results, test_results, debug_results
                )
        except Exception as e:
            logger.error(f"Metrics analysis failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Metrics analysis failed",
            }

    def _run_report_generation(
        self,
        spec_results: Optional[Dict],
        code_results: Optional[Dict],
        test_results: Optional[Dict],
        debug_results: Optional[Dict],
        metrics_results: Optional[Dict],
    ) -> Dict[str, Any]:
        """Run report generation"""
        try:
            agent = self.agents["report_agent"]
            # Use direct report generation if LLM fails
            try:
                return agent.run(
                    spec_results=spec_results,
                    code_results=code_results,
                    test_results=test_results,
                    debug_results=debug_results,
                    metrics_results=metrics_results,
                )
            except Exception:
                # Fallback to direct report generation
                return agent.generate_direct_report(
                    spec_results,
                    code_results,
                    test_results,
                    debug_results,
                    metrics_results,
                )
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "summary": "Report generation failed",
            }

    def _generate_code_summary(self, code_content: str) -> str:
        """Generate a summary of code structure"""
        lines = code_content.split("\n")

        # Extract basic information
        functions = []
        classes = []
        imports = []

        for line in lines:
            line = line.strip()
            if line.startswith("def "):
                func_name = line.split("(")[0].replace("def ", "")
                functions.append(func_name)
            elif line.startswith("class "):
                class_name = line.split("(")[0].split(":")[0].replace("class ", "")
                classes.append(class_name)
            elif line.startswith("import ") or line.startswith("from "):
                imports.append(line)

        summary_parts = []
        if imports:
            summary_parts.append(f"Imports: {', '.join(imports[:5])}")
        if classes:
            summary_parts.append(f"Classes: {', '.join(classes)}")
        if functions:
            summary_parts.append(f"Functions: {', '.join(functions[:10])}")

        summary_parts.append(f"Total lines: {len(lines)}")

        return "; ".join(summary_parts)

    def ask_question(self, question: str, audit_result: AuditResult) -> Dict[str, Any]:
        """Ask a question about the audit results"""
        if "qna_agent" not in self.agents:
            return {
                "answer": "Q&A functionality is not available.",
                "confidence_level": "low",
                "summary": "Q&A agent not enabled",
            }

        try:
            agent = self.agents["qna_agent"]

            # Prepare context from audit results
            analysis_results = {
                "spec_results": audit_result.spec_analysis,
                "code_results": audit_result.code_analysis,
                "test_results": audit_result.test_analysis,
                "debug_results": audit_result.debug_analysis,
                "metrics_results": audit_result.metrics_analysis,
                "report_results": audit_result.final_report,
            }

            # Try LLM-based Q&A first, fallback to direct analysis
            try:
                return agent.run(
                    question=question,
                    spec_context=audit_result.spec_analysis,
                    code_context=audit_result.code_analysis,
                    test_context=audit_result.test_analysis,
                    debug_context=audit_result.debug_analysis,
                    metrics_context=audit_result.metrics_analysis,
                    report_context=audit_result.final_report,
                )
            except Exception:
                # Fallback to direct question answering
                return agent.answer_question_directly(question, analysis_results)

        except Exception as e:
            logger.error(f"Q&A failed: {e}")
            return {
                "answer": f"Unable to answer question due to error: {e}",
                "confidence_level": "low",
                "summary": "Q&A failed",
            }

    def get_audit_summary(self, audit_result: AuditResult) -> Dict[str, Any]:
        """Get a high-level summary of audit results"""
        summary = {
            "overall_status": "completed" if audit_result.success else "failed",
            "agents_run": [],
            "key_metrics": {},
            "critical_issues": 0,
            "recommendations": [],
        }

        # Track which agents ran successfully
        if audit_result.spec_analysis and audit_result.spec_analysis.get(
            "success", True
        ):
            summary["agents_run"].append("SpecParserAgent")

        if audit_result.code_analysis and audit_result.code_analysis.get(
            "success", True
        ):
            summary["agents_run"].append("CodeAnalyzerAgent")
            # Count critical issues
            issues = audit_result.code_analysis.get("issues", [])
            summary["critical_issues"] = len(
                [i for i in issues if i.get("severity") == "critical"]
            )

        if audit_result.test_analysis and audit_result.test_analysis.get(
            "success", True
        ):
            summary["agents_run"].append("TestGeneratorAgent")

        if audit_result.debug_analysis and audit_result.debug_analysis.get(
            "success", True
        ):
            summary["agents_run"].append("DebugAgent")

        if audit_result.metrics_analysis and audit_result.metrics_analysis.get(
            "success", True
        ):
            summary["agents_run"].append("MetricsAgent")
            # Extract key metrics
            metrics = audit_result.metrics_analysis.get("quality_metrics", {})
            summary["key_metrics"] = {
                "overall_quality_score": metrics.get("overall_quality_score", 0),
                "security_score": metrics.get("security_score", 0),
                "test_coverage_score": metrics.get("test_coverage_score", 0),
            }
            summary["recommendations"] = audit_result.metrics_analysis.get(
                "recommendations", []
            )

        if audit_result.final_report and audit_result.final_report.get("success", True):
            summary["agents_run"].append("ReportAgent")

        if audit_result.errors:
            summary["errors"] = audit_result.errors

        return summary
