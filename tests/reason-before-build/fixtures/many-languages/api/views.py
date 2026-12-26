import csv


def open_claims(request):
    return Claim.objects.exclude(status__in=["approved", "rejected"])


def undecided(request):
    return Claim.objects.filter(decided_at__isnull=True)


def approve(claim):
    claim.status = "approved"
    claim.decided_at = now()
    claim.save()


def describe(claim):
    if claim.status == "approved":
        return "Paid soon"
    elif claim.status == "rejected":
        return "Refused"
    else:
        return "Waiting"


def totals(request):
    return Claim.objects.values("status").annotate(n=Count("id"))
