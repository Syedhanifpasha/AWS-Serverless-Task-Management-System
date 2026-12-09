import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Attr

_TABLE = None
ALLOWED_STATUSES = {"pending", "in_progress", "completed"}


def _table():
    global _TABLE
    if _TABLE is None:
        table_name = os.environ.get("TASKS_TABLE")
        if not table_name:
            raise RuntimeError("TASKS_TABLE environment variable is not configured")
        _TABLE = boto3.resource("dynamodb").Table(table_name)
    return _TABLE


def _json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
        },
        "body": json.dumps(body, default=_json_default),
    }


def _body(event):
    raw = event.get("body")
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        raise ValueError("Request body must contain valid JSON")


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("rawPath", "")
    path_parameters = event.get("pathParameters") or {}
    task_id = path_parameters.get("taskId")

    if method == "OPTIONS":
        return _response(204, {})
    try:
        if method == "GET" and path.rstrip("/") == "/tasks":
            result = _table().scan()
            return _response(200, {"tasks": result.get("Items", [])})

        if method == "POST" and path.rstrip("/") == "/tasks":
            data = _body(event)
            title = data.get("title")
            if not isinstance(title, str) or not title.strip():
                return _response(400, {"error": "A non-empty title is required"})
            now = datetime.now(timezone.utc).isoformat()
            task = {
                "taskId": str(uuid.uuid4()),
                "title": title.strip(),
                "description": str(data.get("description", "")).strip(),
                "status": "pending",
                "createdAt": now,
                "updatedAt": now,
            }
            _table().put_item(Item=task)
            return _response(201, {"task": task})

        if task_id and method == "PUT":
            data = _body(event)
            allowed = {"title", "description", "status"}
            updates = {key: value for key, value in data.items() if key in allowed}
            if not updates:
                return _response(400, {"error": "Provide title, description, or status to update"})
            if "title" in updates and (
                not isinstance(updates["title"], str) or not updates["title"].strip()
            ):
                return _response(400, {"error": "Title must be a non-empty string"})
            if "status" in updates and updates["status"] not in ALLOWED_STATUSES:
                return _response(400, {"error": "Status must be pending, in_progress, or completed"})
            updates["updatedAt"] = datetime.now(timezone.utc).isoformat()
            names = {f"#{key}": key for key in updates}
            values = {f":{key}": value.strip() if key in {"title", "description"} and isinstance(value, str) else value
                      for key, value in updates.items()}
            expression = "SET " + ", ".join(f"#{key} = :{key}" for key in updates)
            result = _table().update_item(
                Key={"taskId": task_id},
                UpdateExpression=expression,
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=values,
                ConditionExpression=Attr("taskId").exists(),
                ReturnValues="ALL_NEW",
            )
            return _response(200, {"task": result["Attributes"]})

        if task_id and method == "DELETE":
            _table().delete_item(
                Key={"taskId": task_id},
                ConditionExpression=Attr("taskId").exists(),
            )
            return _response(200, {"message": "Task deleted", "taskId": task_id})

        return _response(404, {"error": "Route not found"})
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except Exception as exc:
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code")
        if error_code == "ConditionalCheckFailedException":
            return _response(404, {"error": "Task not found"})
        print(f"Unhandled application error: {type(exc).__name__}: {exc}")
        return _response(500, {"error": "Internal server error"})
