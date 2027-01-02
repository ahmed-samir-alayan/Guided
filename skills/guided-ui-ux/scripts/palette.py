#!/usr/bin/env python3
"""Check that severity/status colors stay visible and distinct on every theme.

Usage:  python palette.py tokens.json
tokens.json: {"themes": {"light": {"surfaces": ["#ffffff"], "levels": {"low": {"fg": "#..", "solid": "#..", "on": "#.."}}}}}
Levels are listed in severity order. fg = text and marks on a surface; solid/on = badge fill and its text.
Exit 1 if fg or on/solid is under 4.5:1. Color distance under simulated color blindness is reported,
and LOW pairs mean shape and label are what tells them apart.
"""
import json, sys, itertools, re
CVD = {  # Machado et al. 2009, severity 1.0, applied to linear RGB
 "normal": ((1,0,0),(0,1,0),(0,0,1)),
 "protan": ((.152286,1.052583,-.204868),(.114503,.786281,.099216),(-.003882,-.048116,1.051998)),
 "deutan": ((.367322,.860646,-.227968),(.280085,.672501,.047413),(-.01182,.04294,.968881)),
 "tritan": ((1.255528,-.076749,-.178779),(-.078411,.930809,.147602),(.004733,.691367,.3039)),
}
def lin(h):
    if not isinstance(h,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",h): raise ValueError("expected opaque #RRGGBB")
    h = h[1:]
    return [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4))]
def contrast(a, b):
    y = [.2126*c[0] + .7152*c[1] + .0722*c[2] for c in (lin(a), lin(b))]
    return (max(y)+.05) / (min(y)+.05)
def oklab(rgb):
    r, g, b = rgb
    l, m, s = (max(0, x) ** (1/3) for x in (.4122214708*r+.5363325363*g+.0514459929*b,
              .2119034982*r+.6806995451*g+.1073969566*b, .0883024619*r+.2817188376*g+.6299787005*b))
    return (.2104542553*l+.793617785*m-.0040720468*s, 1.9779984951*l-2.428592205*m+.4505937099*s,
            .0259040371*l+.7827717662*m-.808675766*s)
def distance(a, b, kind):
    p, q = (oklab([max(0, min(1, sum(k*c for k, c in zip(row, lin(x))))) for row in CVD[kind]]) for x in (a, b))
    return 100 * sum((i-j)**2 for i, j in zip(p, q)) ** .5

def report(data):
    failed = 0
    if not data["themes"]:raise ValueError("empty palette")
    for theme, t in data["themes"].items():
        if not t["levels"] or not t["surfaces"]: raise ValueError("empty levels or surfaces")
        print(f"## {theme}")
        for name, c in t["levels"].items():
            onsurf = min(contrast(c["fg"], s) for s in t["surfaces"])
            onfill = contrast(c["on"], c["solid"])
            ok = onsurf >= 4.5 and onfill >= 4.5
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {name:9s} fg {c['fg']} {onsurf:.1f}:1 | {c['on']} on {c['solid']} {onfill:.1f}:1")
        if len(t["levels"])<2:continue
        for role in ("fg", "solid"):
            worst = min((distance(t["levels"][a][role], t["levels"][b][role], k), a, b, k)
                        for a, b in itertools.combinations(t["levels"], 2) for k in CVD)
            flag = "LOW: rely on shape + label" if worst[0] < 10 else "distinct"
            print(f"     closest {role}: {worst[1]}/{worst[2]} under {worst[3]} = {worst[0]:.1f} ({flag})")
    return failed

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    try: sys.exit(1 if report(json.load(open(sys.argv[1], encoding="utf-8"))) else 0)
    except (ValueError,KeyError,AttributeError,TypeError,OSError) as exc:
        print("Invalid palette:",exc,file=sys.stderr); sys.exit(2)
