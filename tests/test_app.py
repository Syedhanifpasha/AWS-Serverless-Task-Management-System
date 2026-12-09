import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import app


def event(method, path, body=None, task_id=None):
    return {
        "requestContext": {"http": {"method": method}},
        "rawPath": path,
        "pathParameters": {"taskId": task_id} if task_id else None,
        "body": json.dumps(body) if body is not None else None,
    }


def setup_function():
    app._TABLE = MagicMock()


def payload(response):
    return json.loads(response["body"])


def test_list_tasks_returns_items():
    app._TABLE.scan.return_value = {"Items": [{"taskId": "a1", "title": "Study"}]}
    result = app.lambda_handler(event("GET", "/tasks"), None)
    assert result["statusCode"] == 200
    assert payload(result)["tasks"][0]["title"] == "Study"


def test_create_task_saves_valid_task():
    result = app.lambda_handler(event("POST", "/tasks", {"title": "  Learn AWS  "}), None)
    assert result["statusCode"] == 201
    task = payload(result)["task"]
    assert task["title"] == "Learn AWS"
    assert task["status"] == "pending"
    app._TABLE.put_item.assert_called_once()


def test_create_task_rejects_missing_title():
    result = app.lambda_handler(event("POST", "/tasks", {"description": "No title"}), None)
    assert result["statusCode"] == 400
    app._TABLE.put_item.assert_not_called()


def test_create_task_rejects_invalid_json():
    request = event("POST", "/tasks")
    request["body"] = "{bad json"
    result = app.lambda_handler(request, None)
    assert result["statusCode"] == 400


def test_update_task_returns_updated_record():
    app._TABLE.update_item.return_value = {
        "Attributes": {"taskId": "a1", "title": "New title", "status": "completed"}
    }
    result = app.lambda_handler(
        event("PUT", "/tasks/a1", {"title": "New title", "status": "completed"}, "a1"), None
    )
    assert result["statusCode"] == 200
    assert payload(result)["task"]["status"] == "completed"


def test_update_task_rejects_unknown_status():
    result = app.lambda_handler(
        event("PUT", "/tasks/a1", {"status": "finished"}, "a1"), None
    )
    assert result["statusCode"] == 400
    app._TABLE.update_item.assert_not_called()


def test_delete_task():
    result = app.lambda_handler(event("DELETE", "/tasks/a1", task_id="a1"), None)
    assert result["statusCode"] == 200
    app._TABLE.delete_item.assert_called_once()


def test_unknown_route_returns_404():
    result = app.lambda_handler(event("GET", "/unknown"), None)
    assert result["statusCode"] == 404


def test_options_preflight():
    result = app.lambda_handler(event("OPTIONS", "/tasks"), None)
    assert result["statusCode"] == 204
