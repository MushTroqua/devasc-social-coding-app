import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from dotenv import load_dotenv
from services.github_client import GitHubClient, GitHubAPIError
from services.webex_notifier import WebexNotifier, WebexNotificationError

load_dotenv()


def create_app(github_client=None, webex_notifier=None):
    """Application factory enabling clean state isolation during pytest runs."""
    app = Flask(__name__)

    gh = github_client or GitHubClient()
    webex = webex_notifier or WebexNotifier()

    features = [
        {
            "id": 1,
            "title": "Core REST API Scaffolding",
            "branch": "feature/core-api",
            "author": "Lanze",
            "status": "deployed",
            "created_at": "2026-12-01T08:00:00Z",
        },
        {
            "id": 2,
            "title": "Webex Teams Bot Deployment Notifier",
            "branch": "feature/https-apis",
            "author": "Arvey",
            "status": "deployed",
            "created_at": "2026-12-03T10:30:00Z",
        },
    ]

    deployments = [
        {
            "id": 1,
            "feature_title": "Core REST API Scaffolding",
            "contributor": "Lanze",
            "branch": "main",
            "commit_sha": "a1b2c3d",
            "webex_notified": True,
            "deployed_at": "2026-12-01T09:00:00Z",
        }
    ]

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({
            "service": "Social Coding Collaboration App",
            "course": "IT26210 (DEVASC)",
            "version": "1.0.0",
            "endpoints": [
                "/api/health",
                "/api/features",
                "/api/github/latest",
                "/api/contributors",
                "/api/deployments",
                "/api/stats",
            ],
        }), 200

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }), 200

    @app.route("/api/features", methods=["GET"])
    def list_features():
        status_filter = request.args.get("status")
        if status_filter:
            filtered = [f for f in features if f["status"].lower() == status_filter.lower()]
            return jsonify(filtered), 200
        return jsonify(features), 200

    @app.route("/api/features", methods=["POST"])
    def register_feature():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Request body must be valid JSON"}), 400

        required_fields = ["title", "branch", "author"]
        missing = [field for field in required_fields if not str(data.get(field, "")).strip()]
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        new_feature = {
            "id": len(features) + 1,
            "title": data["title"].strip(),
            "branch": data["branch"].strip(),
            "author": data["author"].strip(),
            "status": data.get("status", "in_review").strip(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        features.append(new_feature)
        return jsonify(new_feature), 201

    @app.route("/api/github/latest", methods=["GET"])
    def github_latest_commit():
        branch = request.args.get("branch", "main")
        try:
            commit = gh.get_latest_commit(branch=branch)
            return jsonify(commit), 200
        except GitHubAPIError as exc:
            return jsonify({"error": str(exc)}), 502

    @app.route("/api/contributors", methods=["GET"])
    def github_contributors():
        try:
            contributors = gh.get_contributors()
            return jsonify(contributors), 200
        except GitHubAPIError as exc:
            return jsonify({"error": str(exc)}), 502

    @app.route("/api/deployments", methods=["GET"])
    def list_deployments():
        return jsonify(deployments), 200

    @app.route("/api/deployments", methods=["POST"])
    def record_deployment():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Request body must be valid JSON"}), 400

        contributor = str(data.get("contributor", "")).strip()
        feature_title = str(data.get("feature_title", "")).strip()
        if not contributor or not feature_title:
            return jsonify({"error": "Fields 'contributor' and 'feature_title' are required"}), 400

        commit_sha = str(data.get("commit_sha", "HEAD")).strip()
        branch = str(data.get("branch", "main")).strip()
        notify = bool(data.get("notify", False))
        webex_notified = False

        if notify:
            try:
                webex.send_deployment_alert(
                    contributor=contributor,
                    feature_summary=feature_title,
                    branch=branch,
                    commit_sha=commit_sha,
                    build_url=str(data.get("build_url", "")),
                )
                webex_notified = True
            except WebexNotificationError as exc:
                return jsonify({"error": str(exc)}), 502

        record = {
            "id": len(deployments) + 1,
            "feature_title": feature_title,
            "contributor": contributor,
            "branch": branch,
            "commit_sha": commit_sha,
            "webex_notified": webex_notified,
            "deployed_at": datetime.now(timezone.utc).isoformat(),
        }
        deployments.append(record)
        return jsonify(record), 201

    @app.route("/api/stats", methods=["GET"])
    def collaboration_stats():
        authors = {f["author"] for f in features} | {d["contributor"] for d in deployments}
        deployed_count = sum(1 for f in features if f["status"] == "deployed")
        return jsonify({
            "total_features": len(features),
            "deployed_features": deployed_count,
            "total_deployments": len(deployments),
            "active_contributors": sorted(authors),
        }), 200

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
