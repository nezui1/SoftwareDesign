"""Проверки ввода через HTTP API прототипа."""

import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread

import pytest

from scheduler.web import Handler


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd.server_address[1]
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def post(port: int, payload: dict) -> tuple[int, dict]:
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    connection.request(
        "POST",
        "/api/schedule",
        body=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    response = connection.getresponse()
    result = json.loads(response.read())
    connection.close()
    return response.status, result


def test_valid_input_creates_schedule(server):
    status, result = post(
        server,
        {
            "lessons": [{"group": "A", "teacher": "Иванов", "subject": "Математика"}],
            "slots": [{"day": "Пн", "period": 1, "room": "101"}],
        },
    )
    assert status == 200
    assert result["schedule"][0]["subject"] == "Математика"


@pytest.mark.parametrize(
    ("slots", "message"),
    [
        ([], "Добавьте хотя бы один слот"),
        ([{"day": "Не день", "period": 1, "room": "101"}], "день должен быть"),
        ([{"day": "Пн", "period": 9, "room": "101"}], "номер пары должен быть"),
    ],
)
def test_invalid_slots_return_clear_error(server, slots, message):
    status, result = post(
        server,
        {
            "lessons": [{"group": "A", "teacher": "Иванов", "subject": "Математика"}],
            "slots": slots,
        },
    )
    assert status == 400
    assert message in result["error"]
