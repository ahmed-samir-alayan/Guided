from .store import load, save


def sweep(now):
    data = load()
    for course in data["courses"].values():
        if course["status"] == "open" and course["starts"] < now.isoformat():
            course["status"] = "started"
    save(data)
