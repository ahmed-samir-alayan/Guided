from .store import load, save


def merge_people(keep_id, drop_id):
    data = load()
    for course in data["courses"].values():
        course["people"] = list(dict.fromkeys(keep_id if p == drop_id else p for p in course["people"]))
    del data["people"][drop_id]
    save(data)


def delete_person(person_id):
    data = load()
    for course in data["courses"].values():
        course["people"] = [p for p in course["people"] if p != person_id]
    del data["people"][person_id]
    save(data)
