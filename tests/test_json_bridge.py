import io
import json
from syncplay.ui.json_bridge import JsonBridgeUI


def test_json_bridge_emits_events():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    ui.showMessage("Hello Syncplay", isMotd=True)
    ui.updateRoomName("TestRoom")

    lines = [json.loads(line) for line in out.getvalue().strip().splitlines()]
    assert lines[0] == {"type": "message", "payload": {"text": "Hello Syncplay", "isMotd": True}}
    assert lines[1] == {"type": "room_updated", "payload": {"room": "TestRoom"}}


def test_json_bridge_handles_invalid_json():
    out = io.StringIO()
    ui = JsonBridgeUI(stdin=io.StringIO(""), stdout=out)
    ui.handleCommand("{not-valid-json")

    event = json.loads(out.getvalue().strip())
    assert event["type"] == "error"
    assert "Invalid JSON command" in event["payload"]["text"]
