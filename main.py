#!/usr/bin/env python3
"""
AI Code Quality Auditor - Main CLI Interface
"""

import logging
import os
import sys
from pathlib import Path
from typing import Optional

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import typer
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    from ai_code_auditor.integrations.github_utils import GitHubIntegration
    from ai_code_auditor.orchestrator import AuditInput, Orchestrator
except ImportError:
    print(
        "Required packages not installed. Please run: pip install -r requirements.txt"
    )
    sys.exit(1)

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = typer.Typer(help="AI-powered code quality auditor")
console = Console()


def _read_file_content(
    file_path: Optional[str], file_description: str
) -> Optional[str]:
    """Reads content from a file, printing status to the console."""
    if not file_path:
        return None
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            console.print(f"{file_description} file: [cyan]{file_path}[/cyan]")
            return f.read()
    else:
        console.print(
            f"[yellow]Warning: {file_description} file '{file_path}' not found[/yellow]"
        )
        return None


@app.command()
def audit_file(
    file_path: str = typer.Argument(help="Path to the code file to audit"),
    spec_file: Optional[str] = typer.Option(
        None, "--spec", "-s", help="Path to specification document"
    ),
    log_file: Optional[str] = typer.Option(
        None, "--logs", "-l", help="Path to error logs"
    ),
    output_file: Optional[str] = typer.Option(
        None, "--output", "-o", help="Path to save the audit report"
    ),
    config_file: Optional[str] = typer.Option(
        None, "--config", "-c", help="Path to configuration file"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Enable verbose output"
    ),
):
    """Audit a single code file"""

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    console.print("[bold blue]AI Code Quality Auditor[/bold blue]")
    console.print(f"Auditing file: [cyan]{file_path}[/cyan]")

    try:
        code_content = _read_file_content(file_path, "Code")
        if code_content is None:
            console.print(f"[red]Error: File '{file_path}' not found[/red]")
            raise typer.Exit(1)

        spec_content = _read_file_content(spec_file, "Specification")
        log_content = _read_file_content(log_file, "Log")

        # Initialize orchestrator
        console.print("\n[yellow]Initializing AI Code Auditor...[/yellow]")
        orchestrator = Orchestrator(config_path=config_file)

        # Create audit input
        audit_input = AuditInput(
            code_content=code_content,
            spec_document=spec_content,
            error_logs=log_content,
        )

        # Run audit
        console.print("[yellow]Running comprehensive code audit...[/yellow]")
        with console.status("[bold green]Analyzing code..."):
            result = orchestrator.audit(audit_input)

        # Display results
        display_audit_results(result)

        # Save report if output file specified
        if output_file and result.final_report:
            save_report(result.final_report, output_file)
            console.print(f"\n[green]Report saved to: {output_file}[/green]")

        # Interactive Q&A
        if result.success:
            interactive_qa(orchestrator, result)

    except Exception as e:
        console.print(f"[red]Error during audit: {e}[/red]")
        if verbose:
            import traceback

            console.print(traceback.format_exc())
        raise typer.Exit(1) from e


@app.command()
def audit_github(
    repo_url: str = typer.Argument(help="GitHub repository URL"),
    pr_number: Optional[int] = typer.Option(
        None, "--pr", help="Pull request number to audit"
    ),
    output_file: Optional[str] = typer.Option(
        None, "--output", "-o", help="Path to save the audit report"
    ),
    config_file: Optional[str] = typer.Option(
        None, "--config", "-c", help="Path to configuration file"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Enable verbose output"
    ),
):
    """Audit a GitHub repository or pull request"""

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    console.print("[bold blue]AI Code Quality Auditor - GitHub Integration[/bold blue]")
    console.print(f"Repository: [cyan]{repo_url}[/cyan]")

    try:
        # Initialize GitHub integration
        github = GitHubIntegration()
        if not github.github:
            console.print(
                "[red]Error: GitHub integration not available. Check your GITHUB_TOKEN.[/red]"
            )
            raise typer.Exit(1)

        if pr_number:
            console.print(f"Pull Request: [cyan]#{pr_number}[/cyan]")

            # Get PR diff
            console.print("\n[yellow]Fetching pull request diff...[/yellow]")
            pr_diff = github.get_pull_request_diff(repo_url, pr_number)
            if not pr_diff:
                console.print("[red]Error: Could not fetch PR diff[/red]")
                raise typer.Exit(1)

            code_content = pr_diff
        else:
            console.print(
                "[red]Error: Repository-wide audit not yet implemented. Please specify a PR number.[/red]"
            )
            raise typer.Exit(1)

        # Initialize orchestrator
        console.print("\n[yellow]Initializing AI Code Auditor...[/yellow]")
        orchestrator = Orchestrator(config_path=config_file)

        # Create audit input
        audit_input = AuditInput(code_content=code_content)

        # Run audit
        console.print("[yellow]Running comprehensive code audit...[/yellow]")
        with console.status("[bold green]Analyzing code..."):
            result = orchestrator.audit(audit_input)

        # Display results
        display_audit_results(result)

        # Save report if output file specified
        if output_file and result.final_report:
            save_report(result.final_report, output_file)
            console.print(f"\n[green]Report saved to: {output_file}[/green]")

    except Exception as e:
        console.print(f"[red]Error during GitHub audit: {e}[/red]")
        if verbose:
            import traceback

            console.print(traceback.format_exc())
        raise typer.Exit(1) from e


@app.command()
def demo():
    """Run a demo with sample code"""
    console.print("[bold blue]AI Code Quality Auditor - Demo[/bold blue]")

    # Sample Python code with various issues
    sample_code = '''
import os
import sys

def authenticate_user(username, password, session_data, user_preferences, admin_settings, security_flags, debug_mode):
    """
    This function authenticates a user with multiple parameters and has several issues
    """
    if username == "admin" and password == "password123":  # Hardcoded credentials
        return True

    # Long method with multiple responsibilities
    user_data = get_user_data(username)
    if user_data is None:
        log_error("User not found")
        return False

    if verify_password(password, user_data.password_hash):
        if user_data.account_status == "active":
            if security_flags.get("two_factor_enabled"):
                if verify_two_factor(user_data.two_factor_secret):
                    if session_data.get("ip_address") in user_data.allowed_ips:
                        if user_preferences.get("remember_me"):
                            set_long_term_session(user_data.user_id)
                        else:
                            set_short_term_session(user_data.user_id)
                        return True
                    else:
                        log_security_violation(session_data.get("ip_address"))
                        return False
                else:
                    return False
            else:
                return True
        else:
            return False
    else:
        return False

def get_user_data(username):
    # TODO: Implement proper database query
    pass

def verify_password(password, hash):
    # FIXME: Add proper password verification
    return eval("True")  # Security risk

class UserManager:
    def __init__(self):
        self.users = []

    def create_user(self):
        pass

    def delete_user(self):
        pass

    def update_user(self):
        pass

    def get_user(self):
        pass

    def list_users(self):
        pass

    def activate_user(self):
        pass

    def deactivate_user(self):
        pass

    def reset_password(self):
        pass

    def change_permissions(self):
        pass

    def audit_user_actions(self):
        pass

    def generate_user_report(self):
        pass

    def export_user_data(self):
        pass

    def import_user_data(self):
        pass

    def backup_user_data(self):
        pass

    def restore_user_data(self):
        pass

    def validate_user_data(self):
        pass

    def encrypt_user_data(self):
        pass

    def decrypt_user_data(self):
        pass

    def hash_user_password(self):
        pass

    def send_user_notification(self):
        pass
'''

    sample_spec = """
# User Authentication System Requirements

## REQ-001: User Authentication
The system shall support secure user authentication with username and password.

## REQ-002: Session Management
The system shall manage user sessions with configurable timeout periods.

## REQ-003: Security
The system shall implement proper password hashing and protection against common vulnerabilities.

## REQ-004: Two-Factor Authentication
The system should support optional two-factor authentication for enhanced security.

## REQ-005: Audit Logging
The system shall log all authentication attempts and security events.
"""

    sample_logs = """
2024-01-15 10:30:45 ERROR: Authentication failed for user 'john_doe' from IP 192.168.1.100
2024-01-15 10:31:02 WARNING: Multiple failed login attempts detected for user 'admin'
2024-01-15 10:31:15 ERROR: Database connection timeout in get_user_data()
Traceback (most recent call last):
  File "auth.py", line 45, in get_user_data
    result = db.query("SELECT * FROM users WHERE username = ?", username)
  File "database.py", line 123, in query
    return self.connection.execute(query, params)
TimeoutError: Database connection timed out after 30 seconds
2024-01-15 10:32:01 CRITICAL: Security violation - eval() function called in verify_password()
2024-01-15 10:32:30 INFO: User 'alice_smith' logged in successfully
"""

    console.print("Running demo with sample authentication code...")

    try:
        # Initialize orchestrator
        console.print("\n[yellow]Initializing AI Code Auditor...[/yellow]")
        orchestrator = Orchestrator()

        # Create audit input
        audit_input = AuditInput(
            code_content=sample_code, spec_document=sample_spec, error_logs=sample_logs
        )

        # Run audit
        console.print("[yellow]Running comprehensive code audit...[/yellow]")
        with console.status("[bold green]Analyzing code..."):
            result = orchestrator.audit(audit_input)

        # Display results
        display_audit_results(result)

        # Interactive Q&A
        if result.success:
            interactive_qa(orchestrator, result)

    except Exception as e:
        console.print(f"[red]Error during demo: {e}[/red]")
        import traceback

        console.print(traceback.format_exc())
        raise typer.Exit(1) from e


def _display_summary_table(result):
    """Display the audit summary table."""
    table = Table(title="Audit Summary")
    table.add_column("Agent", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Summary", style="white")

    agents_data = [
        ("Specification Parser", result.spec_analysis),
        ("Code Analyzer", result.code_analysis),
        ("Test Generator", result.test_analysis),
        ("Debug Analyzer", result.debug_analysis),
        ("Metrics Calculator", result.metrics_analysis),
        ("Report Generator", result.final_report),
    ]

    for agent_name, agent_result in agents_data:
        if agent_result:
            status = "✓ Success" if agent_result.get("success", True) else "✗ Failed"
            summary = agent_result.get("summary", "No summary available")[:50] + "..."
            table.add_row(agent_name, status, summary)
    console.print(table)


def _display_metrics(result):
    """Display the key metrics panel."""
    if result.metrics_analysis and "quality_metrics" in result.metrics_analysis:
        metrics = result.metrics_analysis["quality_metrics"]
        metrics_panel = Panel.fit(
            f"""[bold]Quality Score:[/bold] {metrics.get('overall_quality_score', 0):.1f}/100
[bold]Security Score:[/bold] {metrics.get('security_score', 0):.1f}/100
[bold]Test Coverage:[/bold] {metrics.get('test_coverage_score', 0):.1f}%
[bold]Maintainability:[/bold] {metrics.get('maintainability_index', 0):.1f}/100
[bold]Technical Debt:[/bold] {metrics.get('technical_debt_hours', 0):.1f} hours""",
            title="Key Metrics",
            border_style="blue",
        )
        console.print(metrics_panel)


def _display_critical_issues(result):
    """Display any critical issues found."""
    if result.code_analysis and "issues" in result.code_analysis:
        issues = result.code_analysis["issues"]
        critical_issues = [i for i in issues if i.get("severity") == "critical"]

        if critical_issues:
            console.print(
                f"\n[red]⚠️  {len(critical_issues)} Critical Issues Found:[/red]"
            )
            for issue in critical_issues[:5]:  # Show first 5
                console.print(f"  • {issue.get('description', 'No description')}")

            if len(critical_issues) > 5:
                console.print(f"  ... and {len(critical_issues) - 5} more")


def _display_executive_summary(result):
    """Display the executive summary."""
    if result.final_report and "executive_summary" in result.final_report:
        exec_summary = result.final_report["executive_summary"]
        assessment = exec_summary.get("overall_assessment", "No assessment available")

        summary_panel = Panel.fit(
            assessment, title="Executive Summary", border_style="green"
        )
        console.print(summary_panel)


def display_audit_results(result):
    """Display audit results in a formatted way"""
    if not result.success:
        console.print("[red]Audit failed with errors:[/red]")
        for error in result.errors:
            console.print(f"  - {error}")
        return

    console.print("\n[bold green]✓ Audit completed successfully![/bold green]")
    _display_summary_table(result)
    _display_metrics(result)
    _display_critical_issues(result)
    _display_executive_summary(result)


def save_report(report_data, output_file):
    """Save the audit report to a file"""
    try:
        # Create output directory if it doesn't exist
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if output_file.endswith(".md"):
            # Save as markdown
            markdown_content = report_data.get(
                "report_markdown", "No markdown report available"
            )
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(markdown_content)
        else:
            # Save as JSON
            import json

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)

    except Exception as e:
        console.print(f"[red]Error saving report: {e}[/red]")


def interactive_qa(orchestrator, audit_result):
    """Interactive Q&A session"""
    console.print("\n[bold cyan]Interactive Q&A Session[/bold cyan]")
    console.print("Ask questions about the audit results (type 'quit' to exit):")

    while True:
        try:
            question = typer.prompt("\n❓ Your question")

            if question.lower() in ["quit", "exit", "q"]:
                break

            # Get answer
            with console.status("[bold green]Thinking..."):
                answer_data = orchestrator.ask_question(question, audit_result)

            # Display answer
            answer = answer_data.get("answer", "No answer available")
            confidence = answer_data.get("confidence_level", "unknown")

            console.print(
                f"\n[bold green]Answer (Confidence: {confidence}):[/bold green]"
            )
            console.print(answer)

            # Show supporting evidence if available
            evidence = answer_data.get("supporting_evidence", [])
            if evidence:
                console.print("\n[dim]Supporting evidence:[/dim]")
                for item in evidence[:3]:  # Show first 3 pieces of evidence
                    source = item.get("source", "Unknown")
                    finding = item.get("finding", "No details")
                    console.print(f"  • [{source}] {finding}")

        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[red]Error processing question: {e}[/red]")

    console.print("\n[cyan]Thank you for using AI Code Quality Auditor![/cyan]")


@app.command()
def version():
    """Show version information"""
    console.print("[bold blue]AI Code Quality Auditor[/bold blue]")
    console.print("Version: 1.0.0")
    console.print("A comprehensive AI-powered code quality auditing tool")


if __name__ == "__main__":
    app()
