QUIET_FROM, QUIET_TO = 21, 8
outbox = []


def send(person_id, text):
    outbox.append({"to": person_id, "text": text})
