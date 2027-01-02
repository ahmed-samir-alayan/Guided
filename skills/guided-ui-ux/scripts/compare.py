"""Compare measured observations within identical pages, inputs and instrumentation."""

def compare(old, new):
    def matrix(doc):
        return {(x['url'],x['context']) for x in doc.get('pages',[]) if x['status']=='measured'}
    def observations(doc):
        return {(row['url'],ctx,row['check'],row['selector'],
                 row['detail'] if row['check'] in ('request-failed','console-error','duplicate-id','aria-reference') else '')
                for row in doc['runtime'] for ctx in row['seen_at']}
    a,b=matrix(old),matrix(new)
    same=bool(old.get('profile')) and old['profile']==new.get('profile')
    common=(a&b) if same else set()
    def focus(doc):
        return {(r['url'],r['context'],selector) for r in doc['pages'] for selector in r.get('focus',{}).get('selectors',[])}
    reached=(focus(old)&focus(new)) if same else set()
    x,y=observations(old),observations(new)
    paired=lambda rows:{k for k in rows if k[:2] in common and (k[2]!='focus-invisible' or (k[0],k[1],k[3]) in reached)}
    p,q=paired(x),paired(y)
    return dict(comparable_pages=len(common),missing_pages=sorted(a-common),
                extra_pages=sorted(b-common),unverified=sorted(x-p),
                unpaired_current=sorted(y-q),no_longer_seen=sorted(p-q),
                new=sorted(q-p),remaining=sorted(p&q),same_profile=same)
