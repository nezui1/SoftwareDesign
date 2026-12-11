"""Проверки HTTP-прототипа через реальные запросы к локальному серверу."""

import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread

import pytest

from scheduler.web import Handler


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHEDULER_DB", str(tmp_path / "test.sqlite3"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd.server_address[1]
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def request(port, method, path, payload=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if body else {}
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    content = response.read()
    connection.close()
    return response.status, content


def test_page_contains_form_and_action(server):
    status, content = request(server, "GET", "/")
    page = content.decode("utf-8")
    assert status == 200
    assert "<h1>Расписание</h1>" in page
    assert 'id="lessons"' in page
    assert 'id="generate"' in page


def test_api_generates_schedule_without_group_conflict(server):
    payload = {
        "lessons": [
            {"group": "A", "teacher": "Иванов", "subject": "Математика"},
            {"group": "A", "teacher": "Петров", "subject": "Физика"},
        ],
        "slots": [
            {"day": "Пн", "period": 1, "room": "101"},
            {"day": "Пн", "period": 2, "room": "101"},
        ],
    }
    status, content = request(server, "POST", "/api/schedule", payload)
    result = json.loads(content)
    assert status == 200
    assert len(result["schedule"]) == 2
    assert {item["period"] for item in result["schedule"]} == {1, 2}
    status, content = request(server, "GET", "/api/data")
    saved = json.loads(content)
    assert status == 200
    assert saved["lessons"] == payload["lessons"]
    assert saved["slots"] == payload["slots"]
    assert saved["schedule"] == result["schedule"]


def test_database_starts_empty(server):
    status, content = request(server, "GET", "/api/data")
    assert status == 200
    assert json.loads(content) == {"lessons": [], "slots": [], "schedule": []}


def test_api_reports_unschedulable_input(server):
    payload = {
        "lessons": [
            {"group": "A", "teacher": "Иванов", "subject": "Математика"},
            {"group": "A", "teacher": "Петров", "subject": "Физика"},
        ],
        "slots": [{"day": "Пн", "period": 1, "room": "101"}],
    }
    status, content = request(server, "POST", "/api/schedule", payload)
    assert status == 400
    assert "Нет свободного" in json.loads(content)["error"]


def test_api_rejects_incomplete_payload(server):
    status, content = request(server, "POST", "/api/schedule", {"lessons": []})
    assert status == 400
    assert "error" in json.loads(content)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"lessons": [], "slots": []}, "Добавьте хотя бы одно занятие"),
        (
            {"lessons": [{"group": "A", "teacher": "И", "subject": "М"}], "slots": []},
            "Добавьте хотя бы один слот",
        ),
        (
            {
                "lessons": [{"group": "A", "teacher": "И", "subject": "М"}],
                "slots": [{"day": "Случайный", "period": 1, "room": "101"}],
            },
            "день должен быть",
        ),
        (
            {
                "lessons": [{"group": "A", "teacher": "И", "subject": "М"}],
                "slots": [{"day": "Пн", "period": 9, "room": "101"}],
            },
            "номер пары должен быть",
        ),
        (
            {
                "lessons": [
                    {"group": "A", "teacher": "И", "subject": "М"},
                    {"group": "A", "teacher": "И", "subject": "М"},
                ],
                "slots": [{"day": "Пн", "period": 1, "room": "101"}],
            },
            "повтор занятия",
        ),
    ],
)
def test_api_validates_input(server, payload, message):
    status, content = request(server, "POST", "/api/schedule", payload)
    assert status == 400
    assert message in json.loads(content)["error"]


def test_invalid_input_does_not_replace_saved_schedule(server):
    payload = {
        "lessons": [{"group": "A", "teacher": "Иванов", "subject": "Математика"}],
        "slots": [{"day": "Пн", "period": 1, "room": "101"}],
    }
    assert request(server, "POST", "/api/schedule", payload)[0] == 200
    invalid = {**payload, "slots": [{"day": "Пн", "period": 9, "room": "101"}]}
    assert request(server, "POST", "/api/schedule", invalid)[0] == 400
    saved = json.loads(request(server, "GET", "/api/data")[1])
    assert saved["lessons"] == payload["lessons"]
    assert saved["slots"] == payload["slots"]
    assert len(saved["schedule"]) == 1


def test_unknown_page_returns_404(server):
    status, _ = request(server, "GET", "/missing")
    assert status == 404


def test_unknown_api_returns_404(server):
    status, _ = request(server, "POST", "/missing", {"lessons": [], "slots": []})
    assert status == 404


def test_invalid_json_returns_400(server):
    connection = HTTPConnection("127.0.0.1", server, timeout=3)
    connection.request("POST", "/api/schedule", body="{broken", headers={
        "Content-Type": "application/json"
    })
    response = connection.getresponse()
    content = response.read()
    connection.close()
    assert response.status == 400
    assert "error" in json.loads(content)
