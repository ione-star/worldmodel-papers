"""Daily public-only arXiv refresh. No credentials, no private data sources."""
import json,re,time,urllib.parse,urllib.request,unicodedata,xml.etree.ElementTree as ET
from pathlib import Path

queries=[
 ('高斯表示','gaussian splatting','skeleton,skinning,rigging,articulated'),
 ('物理仿真','gaussian splatting,3DGS','collision,contact,physics'),
 ('世界模型','world model','motion,skeleton,human pose')]
def norm(s):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKC',s.lower()))

def fetch(a,b):
    query=' AND '.join('('+' OR '.join('all:"'+s+'"' for s in group.split(','))+')' for group in [a,b])
    url='https://export.arxiv.org/api/query?'+urllib.parse.urlencode(dict(search_query=query,start=0,max_results=30,sortBy='submittedDate',sortOrder='descending'))
    req=urllib.request.Request(url,headers={'User-Agent':'WorldModelPapers/1.0 (+https://github.com/ione-star/worldmodel-papers)'})
    with urllib.request.urlopen(req,timeout=45) as response:
        entries=ET.fromstring(response.read()).findall('{*}entry')
    if not entries: raise ValueError('Empty feed')
    for entry in entries:
        aid=re.search(r'/abs/(\d{4}\.\d{4,5})',entry.findtext('{*}id',''))
        if not aid: raise ValueError('Invalid feed')
        title=' '.join(entry.findtext('{*}title','').split())
        authors=', '.join(e.text or '' for e in entry.findall('{*}author/{*}name')[:5])
        yield dict(title=title,authors=authors,date=entry.findtext('{*}published')[:10],
                   url='https://arxiv.org/abs/'+aid[1],radar=True,venue='arXiv',tags=[],code='',desc='')
def main():
    path=Path('papers.js')
    cards=json.loads(path.read_text(encoding='utf8').strip().removeprefix('const papers=').removesuffix(';'))
    urls={c['url']:c for c in cards}
    titles={norm(c['title']) for c in cards}
    failures=0
    for i,(tag,a,b) in enumerate(queries):
        if i:time.sleep(4)
        try: entries=list(fetch(a,b))
        except Exception as e:
            print(tag,e)
            failures+=1
            continue
        for row in entries:
            if row['url'] in urls:continue
            title=norm(row['title'])
            if not title or title in titles:continue
            titles.add(title)
            row['tags']=[tag]
            cards.append(row)
            urls[row['url']]=row
    if failures==len(queries):raise RuntimeError('All queries failed, retaining existing index')
    print(len(cards),'cards;',failures,'failed queries')
    text=json.dumps(cards,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    path.write_text('const papers='+text+';\n',encoding='utf8')
if __name__=='__main__':main()
