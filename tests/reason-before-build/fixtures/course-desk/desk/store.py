import json
from pathlib import Path

FILE = Path(__file__).parent.parent / "data" / "desk.json"


def load():
    return json.loads(FILE.read_text("utf-8"))


def save(data):
    FILE.write_text(json.dumps(data, indent=1) + "\n", "utf-8")
