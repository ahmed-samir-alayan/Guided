from datetime import timedelta

from .messages import send
from .store import load, save

LEAVE_CUTOFF_HOURS = 48


class Refused(Exception):
    pass


def enrol(course_id, person_id):
    data = load()
    course = data["courses"][course_id]
    if person_id in course["people"]:
        raise Refused("Already on this course")
    if len(course["people"]) >= course["seats"]:
        raise Refused("This course is full")
    course["people"].append(person_id)
    save(data)
    send(person_id, f"You are on {course['name']}")


def leave_course(course_id, person_id, now):
    data = load()
    course = data["courses"][course_id]
    if starts(course) - now < timedelta(hours=LEAVE_CUTOFF_HOURS):
        raise Refused("It is too late to leave")
    course["people"].remove(person_id)
    save(data)


def call_off_course(course_id):
    data = load()
    course = data["courses"][course_id]
    course["status"] = "called_off"
    save(data)
    for person_id in course["people"]:
        send(person_id, f"{course['name']} is called off")


def set_seats(course_id, seats):
    data = load()
    data["courses"][course_id]["seats"] = seats
    save(data)


def starts(course):
    from datetime import datetime
    return datetime.fromisoformat(course["starts"])
