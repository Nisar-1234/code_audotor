import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

try:
    from github import Github, PullRequest, Repository

    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False
    Github = Repository = PullRequest = None

logger = logging.getLogger(__name__)


@dataclass
class PRInfo:
    """Pull request information"""

    number: int
    title: str
    body: str
    author: str
    base_branch: str
    head_branch: str
    url: str
    files_changed: List[str]
    additions: int
    deletions: int


@dataclass
class RepoInfo:
    """Repository information"""

    name: str
    owner: str
    default_branch: str
    description: str
    language: str
    url: str


class GitHubIntegration:
    """GitHub API integration for code auditing"""

    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        if not self.token:
            logger.warning("GitHub token not provided. Some features may not work.")

        self.github = None
        if GITHUB_AVAILABLE and self.token:
            try:
                self.github = Github(self.token)
                logger.info("GitHub client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize GitHub client: {e}")

    def get_repository_info(self, repo_url: str) -> Optional[RepoInfo]:
        """Get repository information from GitHub URL"""
        if not self.github:
            logger.error("GitHub client not available")
            return None

        try:
            # Parse repository from URL
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return None

            repo = self.github.get_repo(repo_path)

            return RepoInfo(
                name=repo.name,
                owner=repo.owner.login,
                default_branch=repo.default_branch,
                description=repo.description or "",
                language=repo.language or "Unknown",
                url=repo.html_url,
            )

        except Exception as e:
            logger.error(f"Failed to get repository info: {e}")
            return None

    def get_pull_request_info(self, repo_url: str, pr_number: int) -> Optional[PRInfo]:
        """Get pull request information"""
        if not self.github:
            logger.error("GitHub client not available")
            return None

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return None

            repo = self.github.get_repo(repo_path)
            pr = repo.get_pull(pr_number)

            # Get changed files
            files_changed = [f.filename for f in pr.get_files()]

            return PRInfo(
                number=pr.number,
                title=pr.title,
                body=pr.body or "",
                author=pr.user.login,
                base_branch=pr.base.ref,
                head_branch=pr.head.ref,
                url=pr.html_url,
                files_changed=files_changed,
                additions=pr.additions,
                deletions=pr.deletions,
            )

        except Exception as e:
            logger.error(f"Failed to get PR info: {e}")
            return None

    def get_pull_request_diff(self, repo_url: str, pr_number: int) -> Optional[str]:
        """Get pull request diff"""
        if not self.github:
            logger.error("GitHub client not available")
            return None

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return None

            # Use GitHub API to get diff
            api_url = f"https://api.github.com/repos/{repo_path}/pulls/{pr_number}"
            headers = {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github.v3.diff",
            }

            response = requests.get(api_url, headers=headers)
            response.raise_for_status()

            return response.text

        except Exception as e:
            logger.error(f"Failed to get PR diff: {e}")
            return None

    def get_repository_files(
        self, repo_url: str, path: str = "", branch: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get files from repository"""
        if not self.github:
            logger.error("GitHub client not available")
            return []

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return []

            repo = self.github.get_repo(repo_path)
            ref = branch or repo.default_branch

            contents = repo.get_contents(path, ref=ref)
            if not isinstance(contents, list):
                contents = [contents]

            files = []
            for content in contents:
                files.append(
                    {
                        "name": content.name,
                        "path": content.path,
                        "type": content.type,  # 'file' or 'dir'
                        "size": content.size,
                        "download_url": content.download_url,
                    }
                )

            return files

        except Exception as e:
            logger.error(f"Failed to get repository files: {e}")
            return []

    def get_file_content(
        self, repo_url: str, file_path: str, branch: Optional[str] = None
    ) -> Optional[str]:
        """Get content of a specific file"""
        if not self.github:
            logger.error("GitHub client not available")
            return None

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return None

            repo = self.github.get_repo(repo_path)
            ref = branch or repo.default_branch

            file_content = repo.get_contents(file_path, ref=ref)

            # Decode content
            content = file_content.decoded_content.decode("utf-8")
            return content

        except Exception as e:
            logger.error(f"Failed to get file content: {e}")
            return None

    def post_pr_comment(self, repo_url: str, pr_number: int, comment: str) -> bool:
        """Post a comment on a pull request"""
        if not self.github:
            logger.error("GitHub client not available")
            return False

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return False

            repo = self.github.get_repo(repo_path)
            pr = repo.get_pull(pr_number)

            pr.create_issue_comment(comment)
            logger.info(f"Posted comment on PR #{pr_number}")
            return True

        except Exception as e:
            logger.error(f"Failed to post PR comment: {e}")
            return False

    def post_pr_review(
        self, repo_url: str, pr_number: int, review_body: str, event: str = "COMMENT"
    ) -> bool:
        """Post a review on a pull request"""
        if not self.github:
            logger.error("GitHub client not available")
            return False

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return False

            repo = self.github.get_repo(repo_path)
            pr = repo.get_pull(pr_number)

            # Valid events: APPROVE, REQUEST_CHANGES, COMMENT
            pr.create_review(body=review_body, event=event)
            logger.info(f"Posted review on PR #{pr_number}")
            return True

        except Exception as e:
            logger.error(f"Failed to post PR review: {e}")
            return False

    def get_repository_languages(self, repo_url: str) -> Dict[str, int]:
        """Get programming languages used in repository"""
        if not self.github:
            logger.error("GitHub client not available")
            return {}

        try:
            repo_path = self._parse_repo_from_url(repo_url)
            if not repo_path:
                return {}

            repo = self.github.get_repo(repo_path)
            return repo.get_languages()

        except Exception as e:
            logger.error(f"Failed to get repository languages: {e}")
            return {}

    def _parse_repo_from_url(self, repo_url: str) -> Optional[str]:
        """Parse repository path from GitHub URL"""
        try:
            # Handle different URL formats
            if repo_url.startswith("https://github.com/"):
                path = repo_url.replace("https://github.com/", "")
            elif repo_url.startswith("git@github.com:"):
                path = repo_url.replace("git@github.com:", "")
            else:
                # Assume it's already in owner/repo format
                path = repo_url

            # Remove .git suffix if present
            if path.endswith(".git"):
                path = path[:-4]

            # Remove trailing slash
            path = path.rstrip("/")

            # Validate format (should be owner/repo)
            if "/" not in path:
                logger.error(f"Invalid repository format: {repo_url}")
                return None

            parts = path.split("/")
            if len(parts) < 2:
                logger.error(f"Invalid repository format: {repo_url}")
                return None

            return f"{parts[0]}/{parts[1]}"

        except Exception as e:
            logger.error(f"Failed to parse repository URL: {e}")
            return None


class GitHubWebhookHandler:
    """Handle GitHub webhook events"""

    def __init__(self, github_integration: GitHubIntegration):
        self.github = github_integration

    def handle_pull_request_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle pull request webhook event"""
        try:
            action = payload.get("action")
            pr_data = payload.get("pull_request", {})
            repo_data = payload.get("repository", {})

            if action not in ["opened", "synchronize", "reopened"]:
                return {"status": "ignored", "reason": f"Action {action} not supported"}

            repo_url = repo_data.get("html_url", "")
            pr_number = pr_data.get("number")

            if not repo_url or not pr_number:
                return {
                    "status": "error",
                    "reason": "Missing repository URL or PR number",
                }

            # Get PR information
            pr_info = self.github.get_pull_request_info(repo_url, pr_number)
            if not pr_info:
                return {"status": "error", "reason": "Failed to get PR information"}

            # Get PR diff
            pr_diff = self.github.get_pull_request_diff(repo_url, pr_number)
            if not pr_diff:
                return {"status": "error", "reason": "Failed to get PR diff"}

            return {
                "status": "success",
                "action": action,
                "pr_info": pr_info,
                "pr_diff": pr_diff,
                "repo_url": repo_url,
            }

        except Exception as e:
            logger.error(f"Failed to handle PR event: {e}")
            return {"status": "error", "reason": str(e)}

    def handle_push_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle push webhook event"""
        try:
            repo_data = payload.get("repository", {})
            commits = payload.get("commits", [])
            ref = payload.get("ref", "")

            repo_url = repo_data.get("html_url", "")
            branch = (
                ref.replace("refs/heads/", "") if ref.startswith("refs/heads/") else ref
            )

            if not repo_url:
                return {"status": "error", "reason": "Missing repository URL"}

            return {
                "status": "success",
                "repo_url": repo_url,
                "branch": branch,
                "commits": commits,
                "commit_count": len(commits),
            }

        except Exception as e:
            logger.error(f"Failed to handle push event: {e}")
            return {"status": "error", "reason": str(e)}
