import requests,re,sys,feedparser,concurrent.futures as cf
H={"User-Agent":"Mozilla/5.0 (compatible; ModelMonitor/1.0; +local)","Accept":"*/*"}
def probe(u):
    try:
        r=requests.get(u,headers=H,timeout=20,allow_redirects=True)
    except Exception as e:
        return u,f"ERR {type(e).__name__}"
    ct=(r.headers.get('content-type') or '').split(';')[0]
    t=r.text; info=f"{r.status_code} {ct} {len(t)}B"
    if r.url.rstrip('/')!=u.rstrip('/'): info+=f" ->{r.url[:70]}"
    if r.status_code==200:
        if re.search(r'<(rss|feed)\b',t[:2000]):
            f=feedparser.parse(r.content); import time; ds=sorted([time.strftime('%Y-%m-%d',e.get('published_parsed') or e.get('updated_parsed')) for e in f.entries if (e.get('published_parsed') or e.get('updated_parsed'))])
            info+=f" FEED n={len(f.entries)} newest={ds[-1] if ds else None} oldest={ds[0] if ds else None} first={f.entries[0].get('title','')[:50] if f.entries else ''}"
        elif '<urlset' in t or '<sitemapindex' in t:
            lm=sorted(re.findall(r'<lastmod>(.*?)</lastmod>',t)); info+=f" SITEMAP locs={t.count('<loc>')} lastmod_max={lm[-1] if lm else None}"
        else:
            alts=re.findall(r'<link[^>]+type="application/(?:rss|atom)\+xml"[^>]*>',t)
            alts=[re.search(r'href="([^"]+)"',a).group(1) for a in alts if re.search(r'href="([^"]+)"',a)]
            if alts: info+=f" ALT={alts[:3]}"
            m=re.search(r'<title[^>]*>(.*?)</title>',t,re.S); 
            if m: info+=" T="+re.sub(r'\s+',' ',m.group(1))[:60]
            nd=re.findall(r'(?:__NEXT_DATA__|application/json|/_next/data|api/)[^"\s]{0,60}',t)[:0]
    return u,info
urls=[l.strip() for l in open(sys.argv[1]) if l.strip()]
with cf.ThreadPoolExecutor(8) as ex:
    for u,i in ex.map(probe,urls): print(u,"\n    ",i)
