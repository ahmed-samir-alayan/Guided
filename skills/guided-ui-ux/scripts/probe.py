#!/usr/bin/env python3
"""Measure web UI leads. Only use on approved read-safe routes. See references/instruments.md."""
import argparse, json, re, sys, os, hashlib
from pathlib import Path
from urllib.parse import urlsplit
from compare import compare

HERE=Path(__file__).parent
SOURCE_SMELLS = {
    "native-dialog": r"(?<![\w.])(alert|confirm|prompt)\s*\(",
    "swallowed-error": r"catch\s*(\([^)]*\))?\s*(=>)?\s*\{\s*\}",
    "focus-removed": r"outline\s*:\s*(none|0)\b|\boutline-none\b",
    "raw-html-injection": r"\.innerHTML\s*\+?=|dangerouslySetInnerHTML|\bv-html\b",
    "random-or-fake-data": r"Math\.random\(\)|\b(mockData|fakeData|dummyData)\b",
    "simulated-latency-or-success": r"setTimeout\([^;]{0,120}(success|saved|sent|done)",
    "dead-handler": r"(onClick|onPress)=\{\s*\(\)\s*=>\s*(\{\s*\}|console\.log)",
    "physical-direction": r"\b(margin|padding|border)-(left|right)\s*:|text-align\s*:\s*(left|right)",
    "unfinished": r"\b(TODO|FIXME)\b|[Cc]oming soon",
}

def scan_source(root):
    skip={"node_modules",".git","dist","build",".next","vendor","coverage",".ux-audit","target",".venv"}
    for directory,dirs,files in os.walk(root):
        dirs[:]=sorted(d for d in dirs if d not in skip)
        for name in sorted(files):
            f=Path(directory)/name
            if f.is_symlink() or f.suffix not in {".js",".jsx",".ts",".tsx",".vue",".svelte",".html",".css",".scss",".dart",".swift",".kt"}: continue
            if not f.is_file() or f.stat().st_size>400000: continue
            for n,line in enumerate(f.read_text(errors="ignore").splitlines(),1):
                for check,rx in SOURCE_SMELLS.items():
                    if re.search(rx,line):
                        yield {"check":check,"at":f"{f.relative_to(root)}:{n}"}

def local(u):
    return urlsplit(u).hostname in ('localhost','127.0.0.1','::1')

def route_id(url):
    # Keep distinct route variants without storing raw queries, userinfo or fragment values.
    p=urlsplit(url)
    return p.scheme+'://'+p.netloc.split('@')[-1]+(p.path or '/')+(
        '?variant='+hashlib.sha256(repr((p.query,p.fragment)).encode()).hexdigest()[:12] if p.query or p.fragment else '')

def sample(browser,a,url,i,w,theme,queue,result):
    ctx=f'{w}px-{theme}'
    page=dict(url=route_id(url),context=ctx,status='unverified')
    result['pages'].append(page)
    c=browser.new_context(service_workers='block',viewport={'width':w,'height':800},
        color_scheme=theme,reduced_motion='reduce',storage_state=a.state,is_mobile=w<600,has_touch=w<600)
    c.set_default_timeout(6000)
    pg=c.new_page()
    def add(f):
        result['runtime'].append(dict(f,url=page['url'],seen_at=[ctx]))
    def ev(name,sev,detail,sel='network/console'):
        add(dict(check=name,severity=sev,selector=sel,detail=detail[:180]))
    def guard(r):
        req=r.request
        if req.method not in ('GET','HEAD','OPTIONS'):
            ev('write-blocked-on-load','info',req.method+' '+route_id(req.url))
            page['blocked_write']=True
            return r.abort()
        if urlsplit(req.url)[:2]!=urlsplit(url)[:2] and not a.cross_origin:
            page['external_blocked']=True
            return r.abort()
        try:
            response=r.fetch(max_redirects=0, timeout=8000)
            if 300<=response.status<400 and 'location' in response.headers:
                page['redirect_blocked']=True
                return r.abort()
            r.fulfill(response=response)
        except Exception:
            page['interception_failed']=True
            try:r.abort()
            except Exception:pass
    try:
        c.route('**/*',guard)
        if hasattr(c,'route_web_socket'): c.route_web_socket('**/*',lambda ws:page.update(socket_blocked=True))
        # Page-controlled console messages can contain tokens, form values and personal data.
        pg.on('pageerror', lambda _: ev('console-error', 'high', 'Uncaught page exception'))
        pg.on('console', lambda message: message.type == 'error' and
              ev('console-error', 'medium', 'Browser console error'))
        pg.on('requestfailed',lambda r:ev('request-failed','medium',route_id(r.url)))
        pg.on('response',lambda r:r.status>=400 and ev('request-failed','medium',f'{r.status} {route_id(r.url)}'))
        pg.on('dialog',lambda d:(ev('native-dialog','medium',d.type),d.dismiss()))
        response=pg.goto(url,wait_until='load',timeout=15000)
        if not response or response.status>=400: raise ValueError('document unavailable')
        if a.dark and theme=='dark':
            kind,value=a.dark.split(':',1)
            pg.evaluate("""([k,v])=>{const d=document.documentElement;if(k=='class')d.classList.add(v);else{const[n,x]=v.split('=');d.setAttribute(n,x)}}""",[kind,value])
        if a.ready: pg.locator(a.ready).first.wait_for(state='visible')
        pg.wait_for_timeout(a.settle)
        page['final']=route_id(pg.url)
        if a.crawl:
            for h in pg.eval_on_selector_all('a[href]',"n=>n.filter(x=>x.origin==location.origin&&!x.search&&!x.hash).map(x=>x.href)"):
                if len(queue)>=len(a.urls)+a.crawl: break
                if h not in queue and urlsplit(h).netloc==urlsplit(url).netloc and not re.search(r'log.?out|sign.?out|delete|remove|unsubscribe|activate|reset|confirm|toggle|export',h,re.I):
                    queue.append(h)
        if not a.no_shots:
            page['image']=f'page{i}-{ctx}.png'
            pg.screenshot(path=str(a.out/page['image']),full_page=True)
        for f in pg.evaluate((HERE/'dom.js').read_text()):add(f)
        n=pg.evaluate("document.getAnimations().filter(x=>x.playState=='running'&&x.effect?.getTiming().iterations===Infinity).length")
        if n:ev('reduced-motion','medium',f'{n} endless animation(s) in reduced motion. Check purpose.','document')
        if w==max(a.widths):
            focus=page['focus']=pg.evaluate((HERE/'focus.js').read_text())
            focus['reached']=0
            focus['selectors']=[]
            for _ in range(focus['sampled']+2):
                pg.keyboard.press('Tab')
                row=pg.evaluate("window.__guidedCheckFocus()")
                if row:
                    focus['reached']+=1
                    focus['selectors'].append(row['selector'])
                    if row['unchanged']:ev('focus-invisible','high','No sampled focus style change. Check actual ring and custom proxy.',row['selector'])
                if focus['reached']==focus['sampled']:break
            pg.evaluate("delete window.__guidedCheckFocus")
            if focus['reached']<focus['sampled']:
                ev('focus-unverified','info',f"Reached {focus['reached']} of {focus['sampled']} sampled Tab candidates. Check keyboard order and traps.",'document')
                page['focus_incomplete']=True
        if page['url']!=route_id(pg.url):raise ValueError('route changed: probe final URL directly')
        gaps=[k for k in ('blocked_write','external_blocked','socket_blocked','redirect_blocked','interception_failed','focus_incomplete') if page.get(k)]
        if gaps: raise ValueError(', '.join(gaps))
        page['status']='measured'
    except Exception as e:
        result['errors'].append(f"{page['url']} [{ctx}]: {str(e).splitlines()[0][:150]}")
    finally:c.close()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('urls',nargs='*')
    for key in ['source','state','ready','dark','baseline']:ap.add_argument('--'+key)
    ap.add_argument('--out',type=Path,default=Path('probe-out'))
    ap.add_argument('--widths',default='360,768,1280')
    ap.add_argument('--themes',default='light,dark')
    ap.add_argument('--crawl',type=int,default=0)
    ap.add_argument('--settle',type=int,default=350)
    ap.add_argument('--profile',default='default',help='stable fixture, role and app identifier')
    for key in ['no-shots','public-read','cross-origin']:ap.add_argument('--'+key,action='store_true')
    a=ap.parse_args()
    if not a.urls and not a.source:ap.error('provide URL or --source')
    if a.source and not Path(a.source).is_dir():ap.error('invalid --source')
    if a.dark and not re.fullmatch(r'class:[\w-]+|attr:[\w-]+=[\w-]+',a.dark):ap.error('use class:dark or attr:data-theme=dark')
    if any(urlsplit(u).scheme not in ('http','https') or urlsplit(u).username is not None or not urlsplit(u).hostname or not(local(u) or a.public_read) for u in a.urls):ap.error('use a loopback HTTP(S) URL or --public-read for approved read-safe pages')
    if a.crawl and not all(local(u) for u in a.urls):ap.error('crawl requires local fixture')
    a.widths=list(dict.fromkeys(int(x) for x in a.widths.split(',')))
    themes=list(dict.fromkeys(a.themes.split(',')))
    if not set(themes)<=set(['light','dark']) or min(a.widths)<1 or a.settle<0:ap.error('check widths, themes and settle')
    dest=a.out/'findings.json'
    if a.baseline and Path(a.baseline).resolve()==dest.resolve():ap.error('choose a different output for reruns')
    a.out.mkdir(exist_ok=True,parents=True)
    instrument=hashlib.sha256(b''.join((HERE/f).read_bytes() for f in ('probe.py','dom.js','focus.js','compare.py'))).hexdigest()[:12]
    profile=dict(schema=5,instrument=instrument,authenticated=bool(a.state),role=a.profile,dark=a.dark,ready=a.ready,settle=a.settle,focus_width=max(a.widths),external=a.cross_origin)
    data=dict(profile=profile,pages=[],runtime=[],source_leads=[],errors=[])
    if a.source:data['source_leads']=list(scan_source(a.source))
    if a.urls:
        from playwright.sync_api import sync_playwright
        from browser_support import launch
        with sync_playwright() as p:
            browser=launch(p)
            profile['browser']=browser.version
            queue=list(dict.fromkeys(a.urls))
            for i,url in enumerate(queue):
                for theme in themes:
                    for w in a.widths:sample(browser,a,url,i,w,theme,queue,data)
            browser.close()
    merged={}
    for f in data['runtime']:
        k=(f['url'],f['check'],f['selector'],f['detail'])
        if k in merged:merged[k]['seen_at']+=f['seen_at']
        else:merged[k]=f
    data['runtime']=list(merged.values())
    lines=[f"# UI leads • {sum(x['status']=='measured' for x in data['pages'])}/{len(data['pages'])} page contexts measured"]
    for items in [data['runtime'],data['source_leads']]:
        for k in sorted({r['check'] for r in items}):
            rows=[r for r in items if r['check']==k]
            samples=', '.join(r.get('selector',r.get('at'))[:70] for r in rows[:2])
            lines.append(f"- {rows[0].get('severity','source')} {k} ×{len(rows)} • {samples}")
    if a.baseline:
        d=data['comparison']=compare(json.loads(Path(a.baseline).read_text()),data)
        lines.append('## Paired observations • '+', '.join(f'{k} {len(v)}' for k,v in d.items() if isinstance(v,list)))
        lines.append('Disappearance needs a journey retest. Check missing pages and profile before comparing.')
    lines+=['- UNVERIFIED '+e for e in data['errors']]
    dest.write_text(json.dumps(data,indent=1,ensure_ascii=False),encoding='utf8')
    (a.out/'findings.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('\n'.join(lines))
    if data['errors'] or (a.baseline and (not d['same_profile'] or d['missing_pages'] or not d['comparable_pages'])):return 2
    return 0
if __name__=='__main__':sys.exit(main())
