# AI-Powered Code Quality Auditor

A comprehensive multi-agent AI system for analyzing code quality, generating tests, debugging issues, and providing actionable insights.

## 🚀 Features

### Core Capabilities
- **Multi-Agent Architecture**: Specialized AI agents for different aspects of code analysis
- **Comprehensive Analysis**: Code quality, security, performance, and maintainability assessment
- **Test Generation**: Automated test case creation with coverage analysis
- **Debug Analysis**: Runtime error analysis with fix suggestions
- **Metrics Computation**: Quality scores, technical debt estimation, and benchmarking
- **Interactive Q&A**: Ask questions about your code audit results
- **Multiple Integrations**: GitHub, SonarQube, and other development tools

### Agents Overview

1. **SpecParserAgent** - Maps requirements to code implementation
2. **CodeAnalyzerAgent** - Identifies code smells, security issues, and violations
3. **TestGeneratorAgent** - Creates comprehensive test suites
4. **DebugAgent** - Analyzes errors and provides debugging guidance
5. **MetricsAgent** - Computes quality metrics and KPIs
6. **ReportAgent** - Generates executive summaries and detailed reports
7. **QnAAgent** - Provides interactive question-answering capabilities

## 📋 Requirements

- Python 3.8+
- OpenAI API key or Anthropic API key
- Optional: GitHub token for repository integration
- Optional: SonarQube credentials for enhanced analysis

## 🛠 Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd ai-code-auditor
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` - AI provider API key
- `GITHUB_TOKEN` - GitHub personal access token (optional)
- `SONAR_TOKEN` - SonarQube token (optional)
- `SONAR_URL` - SonarQube server URL (optional)

## 🎯 Quick Start

### Run the Demo
```bash
python main.py demo
```
This runs a demonstration with sample code that contains various quality issues.

### Audit a Single File
```bash
python main.py audit-file path/to/your/code.py
```

### Audit with Specification
```bash
python main.py audit-file code.py --spec requirements.md --output report.md
```

### Audit with Error Logs
```bash
python main.py audit-file code.py --logs error.log --verbose
```

### Audit GitHub Pull Request
```bash
python main.py audit-github https://github.com/owner/repo --pr 123
```

## 📖 Usage Examples

### Basic File Audit
```bash
# Audit a Python file
python main.py audit-file sample_data/sample_code.py

# Audit with specification document
python main.py audit-file sample_data/sample_code.py \
  --spec sample_data/sample_spec.md \
  --output audit_report.md

# Audit with error logs
python main.py audit-file sample_data/sample_code.py \
  --logs sample_data/sample_logs.txt \
  --verbose
```

### GitHub Integration
```bash
# Audit a pull request
python main.py audit-github https://github.com/owner/repo --pr 42

# Save the report
python main.py audit-github https://github.com/owner/repo \
  --pr 42 \
  --output pr_audit.json
```

### Using as a Python Library

```python
from ai_code_auditor.orchestrator import Orchestrator, AuditInput

# Initialize the orchestrator
orchestrator = Orchestrator()

# Create audit input
with open('code.py', 'r') as f:
    code_content = f.read()

audit_input = AuditInput(
    code_content=code_content,
    spec_document=spec_content,  # Optional
    error_logs=log_content       # Optional
)

# Run the audit
result = orchestrator.audit(audit_input)

# Check results
if result.success:
    print(f"Quality Score: {result.metrics_analysis['quality_metrics']['overall_quality_score']}")

    # Generate markdown report
    markdown_report = result.final_report['report_markdown']
    print(markdown_report)

    # Ask questions about the results
    answer = orchestrator.ask_question("What are the main security issues?", result)
    print(answer['answer'])
```

## ⚙️ Configuration

The system can be configured via `config.yaml`:

```yaml
llm:
  provider: "anthropic"  # or "openai"
  model: "claude-3-sonnet-20240229"
  api_key_env: "ANTHROPIC_API_KEY"
  max_tokens: 4000
  temperature: 0.1

orchestrator:
  enabled_agents:
    - spec_parser
    - code_analyzer
    - test_generator
    - debug_agent
    - metrics_agent
    - report_agent
    - qna_agent

quality_thresholds:
  min_quality_score: 70
  max_defect_density: 1.0
  min_test_coverage: 80
```

## 📊 Output Formats

### Console Output
- Interactive terminal interface with rich formatting
- Real-time progress indicators
- Summary tables and metrics
- Interactive Q&A session

### Markdown Report
```markdown
# AI Code Quality Audit Report

## Executive Summary
The codebase demonstrates fair quality with several areas needing improvement...

## Quality Dashboard
- **Overall Score:** 65.2/100
- **Security Score:** 45.0/100
- **Test Coverage:** 23.1%

## Key Findings
- 3 critical security vulnerabilities
- High cyclomatic complexity in authentication module
- Missing input validation
```

### JSON Report
```json
{
  "executive_summary": {
    "overall_assessment": "The codebase demonstrates fair quality...",
    "key_findings": [...],
    "recommended_actions": [...]
  },
  "quality_dashboard": {
    "overall_score": 65.2,
    "key_metrics": {...}
  },
  "detailed_findings": {...}
}
```

## 🔧 Advanced Features

### GitHub Integration
- Automatic PR analysis
- Comment posting on pull requests
- Repository-wide auditing
- Webhook support for CI/CD

### SonarQube Integration
- Import existing SonarQube analysis
- Enhanced security vulnerability detection
- Quality gate integration
- Historical trend analysis

### Custom Agents
Extend the system with custom agents:

```python
from ai_code_auditor.agents.base_agent import BaseAgent

class CustomAgent(BaseAgent):
    def get_prompt_template(self) -> str:
        return "Your custom prompt template..."

    def process_input(self, **kwargs) -> str:
        # Process input and create prompt
        pass

    def parse_output(self, response: str) -> Dict[str, Any]:
        # Parse LLM response
        pass
```

## 🧪 Testing

Run the test suite:
```bash
pytest tests/
```

Run with coverage:
```bash
pytest --cov=ai_code_auditor tests/
```

## 📈 Metrics and KPIs

The system computes various quality metrics:

- **Overall Quality Score** (0-100): Weighted composite score
- **Defect Density**: Issues per 1000 lines of code
- **Maintainability Index** (0-100): Code maintainability assessment
- **Security Score** (0-100): Security vulnerability assessment
- **Test Coverage**: Estimated test coverage percentage
- **Technical Debt**: Effort required to address issues (hours)
- **Specification Compliance**: Adherence to requirements

## 🔒 Security Considerations

- API keys are stored in environment variables only
- No code content is logged or persisted
- All external API calls use secure connections
- Configurable timeouts and rate limiting
- Input validation and sanitization

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

**API Key Not Found**
```
Error: API key not found in environment variable: ANTHROPIC_API_KEY
```
Solution: Set your API key in the environment or `.env` file.

**GitHub Integration Not Working**
```
Error: GitHub integration not available. Check your GITHUB_TOKEN.
```
Solution: Set the `GITHUB_TOKEN` environment variable with a valid GitHub personal access token.

**Out of Memory Errors**
Solution: Reduce the file size or configure smaller chunk sizes in the configuration.

### Debug Mode
Enable verbose logging:
```bash
python main.py audit-file code.py --verbose
```

### Performance Optimization
- Use smaller files for faster analysis
- Disable unnecessary agents in configuration
- Configure appropriate timeouts
- Use caching for repeated analyses

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Review the sample code and examples

---

**Made with ❤️ by the AI Code Auditor Team**
