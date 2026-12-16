from unittest.mock import MagicMock, patch
import pytest
from app import create_app
from services.github_client import GitHubAPIError
from services.webex_notifier import WebexNotificationError, WebexNotifier


@pytest.fixture
def mock_github():
    client = MagicMock()
    client.get_latest_commit.return_value = {
        "sha": "9f8e7d6",
        "author": "Arvey",
        "email": "arvey@example.com",
        "message": "Add GitHub and Webex HTTPS integrations",
        "url": "https://github.com/org/repo/commit/9f8e7d6",
        "source": "github_https_api",
    }
    client.get_contributors.return_value = [
        {"username": "Lanze", "contributions": 10, "profile_url": "https://github.com/Lanze"},
        {"username": "Arvey", "contributions": 9, "profile_url": "https://github.com/Arvey"},
        {"username": "RamBanglos", "contributions": 8, "profile_url": "https://github.com/RamBanglos"},
    ]
    return client


@pytest.fixture
def mock_webex():
    notifier = MagicMock()
    notifier.send_deployment_alert.return_value = {"id": "Y2lzY29zcGFyazovL3VzL01FU1NBR0UvMTIz"}
    return notifier


@pytest.fixture
def client(mock_github, mock_webex):
    app = create_app(github_client=mock_github, webex_notifier=mock_webex)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_index_and_health(client):
    res_index = client.get("/")
    assert res_index.status_code == 200
    assert res_index.get_json()["service"] == "Social Coding Collaboration App"

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    assert res_health.get_json()["status"] == "healthy"


def test_list_and_register_feature(client):
    res_initial = client.get("/api/features")
    assert res_initial.status_code == 200
    assert len(res_initial.get_json()) == 2

    res_create = client.post(
        "/api/features",
        json={
            "title": "Add Pytest Automation Suite",
            "branch": "feature/pytest-suite",
            "author": "Ram Banglos",
            "status": "deployed",
        },
    )
    assert res_create.status_code == 201
    created = res_create.get_json()
    assert created["id"] == 3
    assert created["author"] == "Ram Banglos"

    res_filtered = client.get("/api/features?status=deployed")
    assert len(res_filtered.get_json()) == 3


def test_register_feature_validation_error(client):
    res = client.post("/api/features", json={"title": "Incomplete Feature"})
    assert res.status_code == 400
    assert "Missing required fields" in res.get_json()["error"]


def test_github_https_endpoints(client, mock_github):
    res_commit = client.get("/api/github/latest?branch=main")
    assert res_commit.status_code == 200
    assert res_commit.get_json()["sha"] == "9f8e7d6"
    mock_github.get_latest_commit.assert_called_once_with(branch="main")

    res_contrib = client.get("/api/contributors")
    assert res_contrib.status_code == 200
    assert len(res_contrib.get_json()) == 3


def test_github_https_upstream_failure(client, mock_github):
    mock_github.get_latest_commit.side_effect = GitHubAPIError("GitHub API rate limit")
    res = client.get("/api/github/latest")
    assert res.status_code == 502
    assert "GitHub API rate limit" in res.get_json()["error"]


def test_record_deployment_with_webex_alert(client, mock_webex):
    res = client.post(
        "/api/deployments",
        json={
            "contributor": "Arvey",
            "feature_title": "Webex Markdown Card Formatter",
            "branch": "main",
            "commit_sha": "9f8e7d6",
            "notify": True,
        },
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["webex_notified"] is True
    mock_webex.send_deployment_alert.assert_called_once()


def test_record_deployment_webex_failure(client, mock_webex):
    mock_webex.send_deployment_alert.side_effect = WebexNotificationError("Invalid Webex token")
    res = client.post(
        "/api/deployments",
        json={
            "contributor": "Arvey",
            "feature_title": "Broken Token Test",
            "notify": True,
        },
    )
    assert res.status_code == 502
    assert "Invalid Webex token" in res.get_json()["error"]


def test_collaboration_stats(client):
    res = client.get("/api/stats")
    assert res.status_code == 200
    stats = res.get_json()
    assert stats["total_features"] == 2
    assert stats["total_deployments"] == 1
    assert "Lanze" in stats["active_contributors"]


@patch("services.webex_notifier.requests.post")
def test_webex_notifier_https_payload(mock_post):
    mock_response = MagicMock()
    mock_response.json.return_value = {"id": "msg-001"}
    mock_response.raise_for_status.return_value = None
    mock_post.return_value = mock_response

    notifier = WebexNotifier(access_token="test-token", room_id="test-room")
    result = notifier.send_deployment_alert(
        contributor="Lanze",
        feature_summary="Add /api/stats route",
        branch="main",
        commit_sha="abc1234",
    )

    assert result["id"] == "msg-001"
    mock_post.assert_called_once()
    call_kwargs = mock_post.call_args.kwargs
    assert call_kwargs["verify"] is True
    assert call_kwargs["headers"]["Authorization"] == "Bearer test-token"
    assert "Lanze" in call_kwargs["json"]["markdown"]
    assert "Add /api/stats route" in call_kwargs["json"]["markdown"]
