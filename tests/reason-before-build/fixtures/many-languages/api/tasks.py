@shared_task
def remind():
    for claim in Claim.objects.exclude(status=Claim.Status.APPROVED):
        send_mail("Reminder", claim.title)
