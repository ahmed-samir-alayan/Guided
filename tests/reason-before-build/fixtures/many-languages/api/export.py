LABELS = {"pending": "Waiting", "approved": "Approved", "rejected": "Rejected"}


def export_csv(rows, writer):
    for row in rows:
        writer.writerow([row.id, LABELS[row.status]])
