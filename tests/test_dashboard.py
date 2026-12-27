import json
from http.client import HTTPConnection
from threading import Thread
from unittest.mock import patch

import pytest

from app.dashboard import make_server, preview, review


@pytest.fixture
def repo(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "example.py").write_text("return_value = 1")
    return tmp_path


def test_local_server_checks_origin_and_host(repo):
    with make_server(repo, 0) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            host = f"127.0.0.1:{server.server_port}"
            conn = HTTPConnection(host, timeout=10)
            conn.request("GET", "/api/files")
            workspace = json.load(conn.getresponse())
            assert workspace["files"] == ["example.py"]
            assert len(workspace["workspace"]) == 64
            assert str(repo) not in workspace["workspace"]
            for path in ("/", "/dashboard.js", "/style.css"):
                conn.request("GET", path)
                response = conn.getresponse()
                body = response.read()
                if response.status == 503:
                    assert b"npm run build" in body
                else:
                    assert response.status == 200 and body
                    assert "default-src 'self'" in response.getheader(
                        "Content-Security-Policy"
                    )
            conn.request("GET", "/../frontend/src/main.js")
            assert conn.getresponse().status == 404
            conn.request("GET", "/", headers={"Host": "outside.test"})
            assert conn.getresponse().status == 403
            conn.request("POST", "/api/review", "{}", {
                "Origin": "https://outside.test", "Content-Type": "application/json"
            })
            assert conn.getresponse().status == 403
            conn.close()
        finally:
            server.shutdown()
            worker.join()


def test_source_changed_after_preview(repo):
    with patch("app.dashboard.OllamaClient") as model:
        data = preview(repo, "example.py", False, False)
        (repo / "example.py").write_text("return_value = 2")
        with pytest.raises(ValueError, match="changed"):
            review(repo, "example.py", False, False, data["snapshot"])
        model.assert_not_called()


def test_diff_review_uses_previewed_references(repo):
    diff = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-x = 2\n+x = 0\n"
    record = {"source": "README.md:1", "text": "Divide by two."}
    context = json.dumps(record)
    with (
        patch("app.dashboard.inspect_repository", return_value=json.dumps({
            "diff": diff, "ruff": {
                "sha256": "new", "head_sha256": "old", "findings": [], "error": None,
            },
        })) as read,
        patch("app.dashboard.review_context", return_value=context) as retrieve,
        patch("app.dashboard.OllamaClient") as model,
    ):
        data = preview(repo, "example.py", True, True)
        assert data["references"] == [record]
        model.assert_not_called()
        retrieve.return_value = ""
        with pytest.raises(ValueError, match="changed"):
            review(repo, "example.py", True, True, data["snapshot"])
        model.assert_not_called()
        retrieve.return_value = context
        model.return_value.analyze_diff.return_value = "Check the divisor."
        result = review(repo, "example.py", True, True, data["snapshot"])
        read.assert_awaited_with(repo, "example.py", diff=True, checks=True)
        model.return_value.analyze_diff.assert_called_once_with(
            diff, source_name="example.py", context=context
        )
        assert result["status"] == "UNVERIFIED"
        assert result["origin"] == "model-suspected"
        assert result["findings"] == "Check the divisor."
        assert result["ruff"]["findings"] == []
        assert "0 new" in result["static_report"]


def test_clean_diff_skips_model(repo):
    with (
        patch("app.dashboard.inspect_repository", return_value=""),
        patch("app.dashboard.OllamaClient") as model,
        pytest.raises(ValueError, match="No changes"),
    ):
        data = preview(repo, "example.py", True, False)
        review(repo, "example.py", True, False, data["snapshot"])
    model.assert_not_called()
