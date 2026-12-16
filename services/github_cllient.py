import os
import subprocess
import requests


class GitHubAPIError(Exception):
    """Raised when an outbound HTTPS request to the GitHub API fails."""


class GitHubClient:
    """Client for querying repository metadata over HTTPS from the GitHub REST API."""

    BASE_URL = "https://api.github.com"

    def __init__(self, owner=None, repo=None, token=None, timeout=10):
        self.owner = owner or os.getenv("GITHUB_OWNER", "")
        self.repo = repo or os.getenv("GITHUB_REPO", "")
        self.token = token or os.getenv("GITHUB_TOKEN", "")
        self.timeout = timeout

    def _headers(self):
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def get_latest_commit(self, branch="main"):
        """Fetch latest commit metadata for a branch via HTTPS, with local git fallback."""
        if self.owner and self.repo:
            url = f"{self.BASE_URL}/repos/{self.owner}/{self.repo}/commits/{branch}"
            try:
                response = requests.get(
                    url,
                    headers=self._headers(),
                    timeout=self.timeout,
                    verify=True,
                )
                response.raise_for_status()
                data = response.json()
                commit_info = data.get("commit", {})
                author_info = commit_info.get("author", {})
                github_user = data.get("author") or {}
                return {
                    "sha": data.get("sha", "")[:7],
                    "author": github_user.get("login") or author_info.get("name", "Unknown"),
                    "email": author_info.get("email", ""),
                    "message": commit_info.get("message", "").splitlines()[0],
                    "url": data.get("html_url", ""),
                    "source": "github_https_api",
                }
            except requests.RequestException as exc:
                raise GitHubAPIError(f"GitHub HTTPS request failed: {exc}") from exc

        return self._get_local_git_commit()

    def get_contributors(self):
        """Fetch repository contributors and commit counts via HTTPS."""
        if not self.owner or not self.repo:
            raise GitHubAPIError("GITHUB_OWNER and GITHUB_REPO must be configured.")

        url = f"{self.BASE_URL}/repos/{self.owner}/{self.repo}/contributors"
        try:
            response = requests.get(
                url,
                headers=self._headers(),
                timeout=self.timeout,
                verify=True,
            )
            response.raise_for_status()
            return [
                {
                    "username": item.get("login"),
                    "contributions": item.get("contributions", 0),
                    "profile_url": item.get("html_url"),
                }
                for item in response.json()
            ]
        except requests.RequestException as exc:
            raise GitHubAPIError(f"Failed to fetch contributors: {exc}") from exc

    @staticmethod
    def _get_local_git_commit():
        """Fallback to local git metadata when running inside Jenkins workspace."""
        try:
            sha = subprocess.check_output(
                ["git", "log", "-1", "--pretty=format:%h"], text=True
            ).strip()
            author = subprocess.check_output(
                ["git", "log", "-1", "--pretty=format:%an"], text=True
            ).strip()
            message = subprocess.check_output(
                ["git", "log", "-1", "--pretty=format:%s"], text=True
            ).strip()
            return {
                "sha": sha or "local",
                "author": author or "Team Contributor",
                "email": "",
                "message": message or "Feature update merged to main",
                "url": "",
                "source": "local_git",
            }
        except (subprocess.SubprocessError, FileNotFoundError):
            return {
                "sha": "unknown",
                "author": os.getenv("GIT_AUTHOR", "Team Contributor"),
                "email": "",
                "message": os.getenv("GIT_COMMIT_MSG", "Feature update merged to main"),
                "url": "",
                "source": "environment",
            }
