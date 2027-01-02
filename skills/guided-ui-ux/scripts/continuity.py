"""Local checks for technical tokens and identity across a round trip.

Call with synthetic evidence. No browser, network, writes or source strings in
returned results. The checks supplement matched screenshots and real inputs.
"""
from math import isfinite


def _result(failed, unknown):
    return {"status": "failed" if failed else "unverified" if unknown else "matched",
            "failed": failed, "unverified": unknown}


def token_cycle(loaded, fresh, reopened, *, raw_equal, insertion, restored):
    """Check inspect_token samples of compact LTR references in mixed prose.

    Capture loaded and freshly authored references of comparable shape,
    then the same authored reference after reopening. Supply independent
    booleans from exact raw comparison and actual pointer edit/undo.
    None means unverified. Sample only after bringing text into view.
    """
    failed, unknown = [], []
    zoom = []
    for part, sample in (("loaded", loaded), ("fresh", fresh), ("reopened", reopened)):
        if type(sample) is not dict or sample.get("status") != "sampled":
            unknown.append(part)
            continue
        scale = sample.get("visual_scale")
        if type(scale) not in (int, float) or not 0 < scale <= 100 or not isfinite(scale):
            unknown.append(part + ".scale")
        else:
            zoom.append(scale)
        if sample.get("inside_viewport") is not True or sample.get("possible_clip") is not False:
            unknown.append(part + ".visibility")
        if sample.get("one_line") is False:
            unknown.append(part + ".wrapped")
        elif sample.get("one_line") is not True or type(sample.get("ltr")) is not bool:
            unknown.append(part + ".order")
        elif sample["ltr"] is False:
            failed.append(part + ".order")
    if zoom and max(zoom) - min(zoom) > 0.01:
        unknown.append("scale_changed")
    for field, value in (("raw", raw_equal), ("insertion", insertion), ("undo", restored)):
        if value is False:
            failed.append(field)
        elif value is not True:
            unknown.append(field)
    return _result(failed, unknown)


def same_destination(expected, actual):
    """Compare a complete nonempty tuple of stable ID strings, ignoring order.

    Include a discriminant such as occurrence time in each ID. Repeated labels
    or duplicate IDs cannot establish identity. Do not pass private content.
    """
    for ids in (expected, actual):
        if (type(ids) not in (list, tuple) or not ids
                or any(type(i) is not str or not i.strip() for i in ids)
                or len(set(ids)) != len(ids)):
            return _result([], ["identity"])
    return _result([] if set(expected) == set(actual) else ["identity"], [])
