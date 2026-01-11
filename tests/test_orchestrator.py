"""
Test cases for the Orchestrator class
"""

import os
import tempfile
from unittest.mock import patch

import pytest

from ai_code_auditor.orchestrator import AuditInput, AuditResult, Orchestrator
from ai_code_auditor.utils.llm_client import LLMClient


class MockLLMClient(LLMClient):
    """Mock LLM client for testing"""

    def generate(self, prompt: str, **kwargs) -> str:
        # Return a mock JSON response
        return """
        {
            "summary": "Mock analysis completed",
            "success": true,
            "issues": [],
            "quality_metrics": {
                "overall_quality_score": 85.0,
                "security_score": 90.0,
                "test_coverage_score": 75.0
            }
        }
        """


@pytest.fixture
def mock_llm_client():
    """Create a mock LLM client"""
    return MockLLMClient()


@pytest.fixture
def sample_config():
    """Sample configuration for testing"""
    return {
        "llm": {
            "provider": "anthropic",
            "model": "claude-3-sonnet-20240229",
            "api_key_env": "ANTHROPIC_API_KEY",
            "max_tokens": 4000,
            "temperature": 0.1,
        },
        "orchestrator": {
            "enabled_agents": ["code_analyzer", "metrics_agent", "report_agent"],
            "timeouts": {"code_analyzer": 60, "metrics_agent": 15, "report_agent": 30},
        },
    }


@pytest.fixture
def sample_code():
    """Sample code for testing"""
    return """
def hello_world():
    print("Hello, World!")
    return "Hello, World!"

def add_numbers(a, b):
    return a + b

class Calculator:
    def multiply(self, x, y):
        return x * y
"""


@pytest.fixture
def sample_spec():
    """Sample specification for testing"""
    return """
# Calculator Requirements

## REQ-001: Basic Operations
The system shall provide basic arithmetic operations.

## REQ-002: Hello World
The system shall provide a hello world function.
"""


class TestOrchestrator:
    """Test cases for Orchestrator class"""

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_init_with_mock_client(self, mock_llm_client, sample_config):
        """Test orchestrator initialization with mock client"""
        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = sample_config

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            assert orchestrator.llm_client == mock_llm_client
            assert orchestrator.config == sample_config
            assert len(orchestrator.agents) > 0

    def test_load_default_config(self):
        """Test loading default configuration"""
        orchestrator = Orchestrator.__new__(Orchestrator)
        config = orchestrator._get_default_config()

        assert "llm" in config
        assert "orchestrator" in config
        assert "quality_thresholds" in config
        assert config["llm"]["provider"] == "anthropic"

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_audit_basic_flow(self, mock_llm_client, sample_config, sample_code):
        """Test basic audit flow"""
        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = sample_config

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            audit_input = AuditInput(code_content=sample_code)
            result = orchestrator.audit(audit_input)

            assert isinstance(result, AuditResult)
            assert result.success is True
            assert result.code_analysis is not None

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_audit_with_spec(
        self, mock_llm_client, sample_config, sample_code, sample_spec
    ):
        """Test audit with specification document"""
        # Enable spec parser in config
        config_with_spec = sample_config.copy()
        config_with_spec["orchestrator"]["enabled_agents"].append("spec_parser")

        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = config_with_spec

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            audit_input = AuditInput(
                code_content=sample_code, spec_document=sample_spec
            )
            result = orchestrator.audit(audit_input)

            assert result.success is True
            assert result.spec_analysis is not None
            assert result.code_analysis is not None

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_audit_with_logs(self, mock_llm_client, sample_config, sample_code):
        """Test audit with error logs"""
        # Enable debug agent in config
        config_with_debug = sample_config.copy()
        config_with_debug["orchestrator"]["enabled_agents"].append("debug_agent")

        sample_logs = """
        2024-01-01 10:00:00 ERROR: Something went wrong
        Traceback (most recent call last):
          File "test.py", line 10, in test_function
            result = process_data()
        ValueError: Invalid input data
        """

        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = config_with_debug

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            audit_input = AuditInput(code_content=sample_code, error_logs=sample_logs)
            result = orchestrator.audit(audit_input)

            assert result.success is True
            assert result.debug_analysis is not None

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_ask_question(self, mock_llm_client, sample_config, sample_code):
        """Test Q&A functionality"""
        # Enable QnA agent in config
        config_with_qna = sample_config.copy()
        config_with_qna["orchestrator"]["enabled_agents"].append("qna_agent")

        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = config_with_qna

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            # First, run an audit
            audit_input = AuditInput(code_content=sample_code)
            result = orchestrator.audit(audit_input)

            # Then ask a question
            answer = orchestrator.ask_question("What is the quality score?", result)

            assert "answer" in answer
            assert "confidence_level" in answer

    def test_generate_code_summary(self, mock_llm_client, sample_config):
        """Test code summary generation"""
        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = sample_config

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            code = """
import os
import sys

def test_function():
    pass

class TestClass:
    def method(self):
        pass
"""

            summary = orchestrator._generate_code_summary(code)

            assert "import" in summary.lower()
            assert "functions" in summary.lower() or "function" in summary.lower()
            assert "classes" in summary.lower() or "class" in summary.lower()

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_get_audit_summary(self, mock_llm_client, sample_config, sample_code):
        """Test audit summary generation"""
        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = sample_config

            orchestrator = Orchestrator(llm_client=mock_llm_client)

            audit_input = AuditInput(code_content=sample_code)
            result = orchestrator.audit(audit_input)

            summary = orchestrator.get_audit_summary(result)

            assert "overall_status" in summary
            assert "agents_run" in summary
            assert "key_metrics" in summary
            assert summary["overall_status"] in ["completed", "failed"]

    def test_audit_input_dataclass(self):
        """Test AuditInput dataclass"""
        audit_input = AuditInput(
            code_content="print('hello')",
            spec_document="# Requirements",
            error_logs="ERROR: Something failed",
        )

        assert audit_input.code_content == "print('hello')"
        assert audit_input.spec_document == "# Requirements"
        assert audit_input.error_logs == "ERROR: Something failed"
        assert audit_input.config_overrides is None

    def test_audit_result_dataclass(self):
        """Test AuditResult dataclass"""
        result = AuditResult()

        assert result.success is True
        assert result.errors == []
        assert result.spec_analysis is None
        assert result.code_analysis is None

        # Test with errors
        result_with_errors = AuditResult(success=False, errors=["Error 1", "Error 2"])
        assert result_with_errors.success is False
        assert len(result_with_errors.errors) == 2


class TestOrchestratorIntegration:
    """Integration tests for Orchestrator"""

    def test_config_file_loading(self):
        """Test loading configuration from file"""
        config_content = """
llm:
  provider: openai
  model: gpt-4
  temperature: 0.2

orchestrator:
  enabled_agents:
    - code_analyzer
    - metrics_agent
"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            orchestrator = Orchestrator.__new__(Orchestrator)
            config = orchestrator._load_config(config_file)

            assert config["llm"]["provider"] == "openai"
            assert config["llm"]["model"] == "gpt-4"
            assert config["llm"]["temperature"] == 0.2
            assert "code_analyzer" in config["orchestrator"]["enabled_agents"]

        finally:
            os.unlink(config_file)

    def test_config_file_not_found(self):
        """Test handling of missing configuration file"""
        orchestrator = Orchestrator.__new__(Orchestrator)
        config = orchestrator._load_config("/nonexistent/config.yaml")

        # Should return default config
        assert "llm" in config
        assert config["llm"]["provider"] == "anthropic"

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_api_key(self, sample_config):
        """Test handling of missing API key"""
        with patch(
            "ai_code_auditor.orchestrator.Orchestrator._load_config"
        ) as mock_load_config:
            mock_load_config.return_value = sample_config

            with pytest.raises(ValueError, match="API key not found"):
                Orchestrator()


if __name__ == "__main__":
    pytest.main([__file__])
