# Master Prompt: Building the End-to-End AI Code Auditor Application

**Overall Goal:** Transform the existing `ai_code_auditor` codebase into a complete, production-ready, and end-to-end application by systematically addressing the gaps identified in `gap.md`.

This plan is broken down into a sequence of phases and actionable prompts. Execute them in order.

---

### Phase 1: Foundational Tooling & Project Formalization

**Objective:** Establish professional-grade development standards and formalize project documentation.

**➡️ Prompt 1: Implement Development Standards**

"As a senior developer, your task is to professionalize the development environment for the `ai_code_auditor` project.

1.  **Initialize `pyproject.toml`:** If one doesn't exist, create it.
2.  **Configure Tooling:** Add and configure `ruff` for high-speed linting and `black` for code formatting within `pyproject.toml`.
3.  **Enforce Standards:** Create a `.pre-commit-config.yaml` file and configure a pre-commit hook that runs `ruff` and `black` on staged files.
4.  **Apply Changes:** Run the pre-commit hooks across the entire codebase to format and lint all existing files, committing the changes."

---

**➡️ Prompt 2: Generate Core Documentation**

"To improve design clarity and maintainability, your task is to generate formal documentation.

1.  **Architecture Design Document:** Create a new file named `ARCHITECTURE.md`. In this file, formally document the system's architecture. Describe the `Orchestrator`, the role of each `Agent`, the data flow between them (`AuditInput`, `AuditResult`), and the purpose of the `main.py` CLI and the `streamlit_app.py` web interface.
2.  **API Specification (Initial):** Even though the app is not a traditional REST API, the Streamlit interface represents the primary user interaction point. Create an `API_SPEC.md` that describes the main user-facing functions:
    *   `audit_file`: Inputs (file, spec, logs), Output (report).
    *   `audit_github`: Inputs (repo URL, PR number), Output (report).
    *   `interactive_qa`: Input (question), Output (answer)."

---

### Phase 2: Comprehensive Testing & Quality Assurance

**Objective:** Dramatically increase test coverage and ensure the reliability of all components.

**➡️ Prompt 3: Implement a Comprehensive Test Suite**

"The current test coverage is critically low. Your task is to build a robust test suite.

1.  **Target Coverage:** Aim for at least 80% test coverage.
2.  **Agent Unit Tests:** For each agent in `ai_code_auditor/agents/`, create a corresponding test file (e.g., `tests/test_code_analyzer_agent.py`). Write unit tests that mock the `LLMClient` and verify that each agent's `run` method processes inputs and returns the expected output structure.
3.  **Orchestrator Integration Tests:** Expand `tests/test_orchestrator.py` to include integration tests. Write tests that run the full `orchestrator.audit()` flow, ensuring that the agents are called in the correct order and that the final `AuditResult` is correctly assembled.
4.  **CLI Tests:** Create `tests/test_main.py`. Use a test runner like `typer.testing.CliRunner` to write tests for the CLI commands in `main.py` (`audit-file`, `demo`), ensuring they execute and handle errors correctly.
5.  **Run and Verify:** Execute `pytest --cov=ai_code_auditor tests/` and confirm that the coverage has significantly increased."

---

### Phase 3: Deployment & Automation (CI/CD)

**Objective:** Make the application reproducible, deployable, and automatically validated.

**➡️ Prompt 4: Containerize the Application**

"To ensure a consistent runtime environment, containerize the application using Docker.

1.  **Create a `Dockerfile`:** In the project root, create a `Dockerfile`. It should:
    *   Start from a suitable Python base image (e.g., `python:3.10-slim`).
    *   Set up a working directory.
    *   Copy `requirements.txt` and install dependencies.
    *   Copy the entire application source code.
    *   Define a default `CMD` to run the Streamlit application: `streamlit run streamlit_app.py`.
2.  **Create `docker-compose.yml`:** Create a `docker-compose.yml` file for easy local development. It should define a single service for the application, build from the `Dockerfile`, map the container's port (e.g., 8501) to a host port, and include a way to pass environment variables (like API keys) into the container."

---

**➡️ Prompt 5: Build the CI/CD Pipeline**

"Automate the testing and build process using GitHub Actions.

1.  **Create Workflow Directory:** Create the `.github/workflows/` directory.
2.  **Create `ci.yml`:** Inside the directory, create a `ci.yml` file with the following workflow:
    *   **Trigger:** On `push` to the `main` branch and on `pull_request`.
    *   **Jobs:**
        *   A `lint_and_test` job that:
            *   Checks out the code.
            *   Sets up Python.
            *   Installs dependencies.
            *   Runs the linter (`ruff check .`).
            *   Runs the test suite (`pytest --cov=ai_code_auditor tests/`).
        *   (Optional Bonus) A `build_docker_image` job that depends on the first job passing, which builds the Docker image to ensure the `Dockerfile` is valid."

---

### Phase 4: Finalize End-to-End Functionality

**Objective:** Activate the full functionality of the web interface by integrating the backend logic.

**➡️ Prompt 6: Integrate the Orchestrator into the Streamlit App**

"This is a critical task. The Streamlit app currently uses simulated data. You must replace this with real data from the `Orchestrator`.

1.  **Locate the Target:** Open `streamlit_app.py` and find the `run_code_analysis` function.
2.  **Remove Simulation:** Delete the `time.sleep(2)` call and the mocked `results` dictionary.
3.  **Instantiate Orchestrator:** Inside the `try` block, instantiate the orchestrator: `orchestrator = Orchestrator()`.
4.  **Create Audit Input:** Create an `AuditInput` object using the code from the UI: `audit_input = AuditInput(code_content=code)`.
5.  **Execute Real Audit:** Call the orchestrator to get real results: `result = orchestrator.audit(audit_input)`.
6.  **Populate Session State:** Instead of a mock dictionary, populate `st.session_state.analysis_results` with the actual `result` object from the audit.
7.  **Update UI:** Ensure the `show_analysis_results` function is updated to correctly parse and display the data from the real `AuditResult` object, not the old mock structure. Test this thoroughly."
