"""Run against a local server. Only the newly created task is changed."""
import json
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000") + "/api/tasks"


def call(method, path="", data=None, status=200):
    payload = json.dumps(data).encode() if data is not None else None
    req = Request(url + path, payload, {"Content-Type": "application/json"}, method=method)
    try:
        with urlopen(req, timeout=10) as response:
            assert response.status == status
            if status != 204:
                return json.load(response)
    except HTTPError as e:
        if e.code != status:
            raise


call("POST", data={"text": "  "}, status=422)
call("POST", data={"text": "test", "dueDate": "2026-01-01T09:00"}, status=422)
task = call("POST", data={"text": " Çalış "}, status=201)
path = "/" + str(task["id"])
try:
    assert task["text"] == "Çalış" and task["dueDate"] is None and not task["completed"]
    updated = call("PUT", path, {"text": "Bitti", "completed": True,
                                 "dueDate": "2026-01-01T09:00:00+03:00"})
    assert updated["completed"] and updated["dueDate"].startswith("2026-01-01T06:00:00")
    assert updated in call("GET")
finally:
    call("DELETE", path, status=204)
call("DELETE", path, status=404)
print("OK", url)
