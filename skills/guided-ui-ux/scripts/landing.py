"""Check several small anchors together without scrolling or exposing page text.

Call after route/data readiness, then again when layout has settled. A layout
observation cannot establish selection identity, actual legibility or task success.
"""
if __package__:
    from .composition import sample_group
else:
    from composition import sample_group


def observe(page, selectors):
    """Sample one to eight unique CSS anchors in a single browser evaluation."""
    if (type(selectors) not in (list, tuple) or not 1 <= len(selectors) <= 8
            or any(type(s) is not str or not s.strip() for s in selectors)
            or len(set(selectors)) != len(selectors)):
        raise ValueError("Supply one to eight different CSS selectors")
    shot = sample_group(page, selectors)
    if shot.get('status') != 'sampled':
        return {'status': 'unverified'}
    detail = []
    for i, a in enumerate(shot['anchors']):
        state = a['state']
        if state == 'inside' and a.get('center_in_subtree') is not True:
            state = 'check coverage'
        detail.append([i, state])
    states = {s for _, s in detail}
    if states.intersection({'unsupported', 'invalid', 'ambiguous'}):
        result = 'unverified'
    elif states != {'inside'}:
        result = 'review'
    else:
        result = 'in frame'
    report = dict(status=result, anchors=detail, screen=shot['screen'], scale=shot['scale'])
    if any(state == 'unsupported' for _, state in detail):
        # A delayed second observation, never a positive visibility verdict.
        report['viewport_only'] = page.evaluate("""sels => {
          const v = visualViewport;
          if (!v || window !== window.top) return [];
          return sels.map(s => {
            let a;
            try { a = document.querySelectorAll(s) } catch { return null }
            if (a.length !== 1) return null;
            const r = a[0].getBoundingClientRect();
            if (!r.width || !r.height) return null;
            const x = r.left - v.offsetLeft, y = r.top - v.offsetTop;
            return {top: Math.round(y), fits: x >= 0 && y >= 0 &&
              x + r.width <= v.width && y + r.height <= v.height};
          });
        }""", list(selectors))
    return report
