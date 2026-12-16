import os
import sys
import requests
from dotenv import load_dotenv
from services.github_client import GitHubClient, GitHubAPIError

load_dotenv()


class WebexNotificationError(Exception):
    """Raised when an outbound HTTPS request to the Webex Teams API fails."""


class WebexNotifier:
    """Sends deployment announcements to a Webex Teams space over HTTPS."""

    MESSAGES_URL = "https://webexapis.com/v1/messages"

    def __init__(self, access_token=None, room_id=None, timeout=10):
        self.access_token = access_token or os.getenv("WEBEX_ACCESS_TOKEN", "")
        self.room_id = room_id or os.getenv("WEBEX_ROOM_ID", "")
        self.timeout = timeout

    def send_deployment_alert(
        self,
        contributor,
        feature_summary,
        branch="main",
        commit_sha="N/A",
        build_url="",
        commit_url="",
    ):
        """Post a formatted Markdown announcement to Webex Teams via HTTPS POST."""
        if not self.access_token or not self.room_id:
            raise WebexNotificationError(
                "WEBEX_ACCESS_TOKEN and WEBEX_ROOM_ID must be set."
            )

        commit_ref = f"[`{commit_sha}`]({commit_url})" if commit_url else f"`{commit_sha}`"
        build_line = f"\n* **Jenkins Build:** [View Pipeline Logs]({build_url})" if build_url else ""

        markdown_body = (
            f"### New Feature Deployed to `{branch}`\n"
            f"* **Contributor:** {contributor}\n"
            f"* **Feature / Commit:** {feature_summary}\n"
            f"* **Commit SHA:** {commit_ref}\n"
            f"* **CI/CD Status:** Passed Pytest & Deployed{build_line}"
        )

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "roomId": self.room_id,
            "markdown": markdown_body,
        }

        try:
            response = requests.post(
                self.MESSAGES_URL,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                verify=True,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            raise WebexNotificationError(f"Webex HTTPS POST failed: {exc}") from exc


def main():
    """CLI entrypoint executed by Jenkins CI/CD on successful main branch builds."""
    gh_client = GitHubClient()
    try:
        commit = gh_client.get_latest_commit(branch=os.getenv("GIT_BRANCH", "main"))
    except GitHubAPIError:
        commit = gh_client._get_local_git_commit()

    contributor = os.getenv("GIT_AUTHOR") or commit["author"]
    summary = os.getenv("GIT_COMMIT_MSG") or commit["message"]
    commit_sha = commit["sha"]
    commit_url = commit["url"]
    build_url = os.getenv("BUILD_URL", "")

    notifier = WebexNotifier()
    try:
        result = notifier.send_deployment_alert(
            contributor=contributor,
            feature_summary=summary,
            branch="main",
            commit_sha=commit_sha,
            build_url=build_url,
            commit_url=commit_url,
        )
        print(f"Webex notification delivered (Message ID: {result.get('id', 'ok')}).")
    except WebexNotificationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
