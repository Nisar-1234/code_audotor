# Project Overview

This project is an AI-powered code quality auditor. It is a comprehensive tool that can be used as a command-line application, a web-based interactive dashboard, or as a Python library. The project uses a multi-agent AI system to analyze code, generate tests, debug issues, and provide actionable insights.

The project has two main interfaces:

1.  **Command-Line Interface (`main.py`):** A tool for auditing single files, and GitHub pull requests. It's designed for quick analysis and integration into CI/CD pipelines.

2.  **Web-based Interface (`streamlit_app.py`):** A rich, interactive dashboard that provides real-time code analysis, agent collaboration, and predictive insights. This interface is ideal for "vibe coding," pair programming, and getting live feedback on code.

The core of the application is the `Orchestrator` class, which manages a suite of specialized AI agents. Each agent is responsible for a specific task, such as parsing specifications, analyzing code, generating tests, and so on. The orchestrator runs these agents in a pipeline to perform a comprehensive code audit.

The project uses a `config.yaml` file for configuration, allowing users to specify the LLM provider (OpenAI or Anthropic), select which agents to run, and set quality thresholds.

# Project Structure

The project is structured as follows:

```
├── ai_code_auditor/           # Core application package
│   ├── agents/                # Contains the different AI agents
│   │   ├── code_analyzer_agent.py
│   │   ├── debug_agent.py
│   │   ├── metrics_agent.py
│   │   ├── qna_agent.py
│   │   ├── report_agent.py
│   │   ├── spec_parser_agent.py
│   │   └── test_generator_agent.py
│   ├── core/                  # Core components of the application
│   │   ├── communication.py
│   │   ├── memory_system.py
│   │   └── streaming_orchestrator.py
│   ├── integrations/          # Integrations with third-party services
│   │   ├── github_utils.py
│   │   └── sonar_integration.py
│   ├── prompts/               # Prompts for the AI agents
│   │   └── templates.py
│   ├── utils/                 # Utility functions
│   │   └── llm_client.py
│   ├── orchestrator.py        # The main orchestrator for the AI agents
│   └── __init__.py
├── sample_data/               # Sample data for testing and demonstration
├── tests/                     # Tests for the application
├── .env.example               # Example environment file
├── config.yaml                # Configuration file for the application
├── main.py                    # Entry point for the command-line interface
├── requirements.txt           # Python dependencies
├── setup.py                   # Setup script for the project
├── streamlit_app.py           # Entry point for the Streamlit web interface
└── README.md                  # Project README file
```

## Building and Running

### Prerequisites

*   Python 3.8+
*   An API key for either OpenAI or Anthropic.

### Installation

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Set up environment variables:**
    Create a `.env` file by copying the `.env.example` file and add your AI provider's API key.
    ```bash
    cp .env.example .env
    ```

### Running the Application

#### Command-Line Interface

The main entry point for the application is `main.py`. Here are some common commands:

*   **Run a demo:**
    ```bash
    python main.py demo
    ```

*   **Audit a single file:**
    ```bash
    python main.py audit-file path/to/your/code.py
    ```

*   **Audit a file with a specification document:**
    ```bash
    python main.py audit-file code.py --spec requirements.md --output report.md
    ```

*   **Audit a GitHub pull request:**
    ```bash
    python main.py audit-github https://github.com/owner/repo --pr 123
    ```

#### Web-based Interface

To run the web-based interface, use `streamlit`:

```bash
streamlit run streamlit_app.py
```

## Testing

To run the test suite, use `pytest`:

```bash
pytest tests/
```

To run with coverage:

```bash
pytest --cov=ai_code_auditor tests/
```

## Development Conventions

*   **Code Style:** The code follows standard Python conventions (PEP 8).
*   **Type Hinting:** The code uses type hints for better readability and maintainability.
*   **Modularity:** The application is structured into modules with clear responsibilities. The core logic is separated into the `ai_code_auditor` package, which contains the agents, orchestrator, and other components.
*   **Configuration:** Application configuration is managed through a `config.yaml` file.
*   **Command-Line Interface:** The application uses the `typer` library to create a clean and modern command-line interface.
*   **Dependencies:** Project dependencies are listed in the `requirements.txt` file.
