"""Persistent local document index. Exact/prefix lexical retrieval, not a fact checker."""
import hashlib, os, re, sqlite3
from pathlib import Path
from contextlib import contextmanager
import documents

MAX_DOCS=100
MAX_TEXT=400_000
CHUNK=1400

def db_path():
    return Path(os.environ.get('PRESENTATION_KNOWLEDGE_DB', str(Path.home()/'.presentation_ai'/'knowledge.sqlite3')))

@contextmanager
def connect():
    path=db_path();path.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(path,timeout=10)
    conn.row_factory=sqlite3.Row
    try:
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('CREATE TABLE IF NOT EXISTS docs (id TEXT PRIMARY KEY, name TEXT NOT NULL, characters INTEGER NOT NULL, truncated INTEGER NOT NULL, warnings TEXT NOT NULL)')
        conn.execute('CREATE VIRTUAL TABLE IF NOT EXISTS fragments USING fts5(doc_id UNINDEXED, position UNINDEXED, location UNINDEXED, body, tokenize="unicode61")')
        with conn: yield conn
    finally: conn.close()

def chunks(text):
    location=''; buf=''; pos=0
    for line in text.splitlines():
        if re.fullmatch(r'\[(?:Страница \d+|Лист: [^\]\n]+)\]',line.strip()):
            if buf.strip():
                pos+=1;yield pos,location,buf.strip();buf=''
            location=line.strip();continue
        remaining=line.strip()
        while remaining:
            space=CHUNK-len(buf)-bool(buf)
            if space<100 and buf:
                pos+=1;yield pos,location,buf.strip();buf='';continue
            if len(remaining)>space:
                n=remaining.rfind(' ',0,space+1)
                if n<space//2:n=space
            else:n=len(remaining)
            buf+= ('\n' if buf else '')+remaining[:n]
            remaining=remaining[n:].lstrip()
            if remaining:
                pos+=1;yield pos,location,buf.strip();buf=''
    if buf.strip():yield pos+1,location,buf.strip()

def add(name,raw):
    import json
    result=documents.extract(name,raw,maximum=MAX_TEXT)
    doc_id=hashlib.sha256(raw).hexdigest()
    with connect() as db:
        existing=db.execute('SELECT * FROM docs WHERE id=?',(doc_id,)).fetchone()
        if existing:return {'id':doc_id,'name':existing['name'],'duplicate':True,'characters':existing['characters'],'truncated':bool(existing['truncated']),'warnings':json.loads(existing['warnings'])}
        if db.execute('SELECT count(*) FROM docs').fetchone()[0]>=MAX_DOCS:raise ValueError('База заполнена: максимум 100 документов')
        db.execute('INSERT INTO docs VALUES (?,?,?,?,?)',(doc_id,name,result['characters'],int(result['truncated']),json.dumps(result['warnings'],ensure_ascii=False)))
        db.executemany('INSERT INTO fragments(doc_id,position,location,body) VALUES (?,?,?,?)',((doc_id,p,l,b) for p,l,b in chunks(result['text'])))
    return {k:v for k,v in result.items() if k!='text'}|{'id':doc_id,'duplicate':False}

def list_docs():
    import json
    with connect() as db:
        return [{**dict(r),'truncated':bool(r['truncated']),'warnings':json.loads(r['warnings'])} for r in db.execute('SELECT * FROM docs ORDER BY name,id')]

def delete(doc_id):
    if not isinstance(doc_id,str) or not re.fullmatch('[a-f0-9]{64}',doc_id):raise ValueError('Некорректный идентификатор')
    with connect() as db:
        db.execute('DELETE FROM fragments WHERE doc_id=?',(doc_id,))
        return {'deleted':bool(db.execute('DELETE FROM docs WHERE id=?',(doc_id,)).rowcount)}

# Local, conservative query expansion: Russian inflections and common stop words.
# This is lexical retrieval, not embeddings or a semantic model.
STOP=set("и в во на по из за для о об от до к ко с со у над под при через не что как это а но или же ли мы вы он она они их его ее её быть the a an of in on for to and or with by is are".split())
ENDINGS=sorted(set("иями ями ами иями ого его ому ему ыми ими ая яя ое ее ые ие ой ей ый ий ых их ом ем ам ям ах ях ов ев ей ью ию ия ию ие ий и ы а я у ю е о ь".split()),key=len,reverse=True)

def terms(query,expanded=True):
    if not isinstance(query,str) or not 1<=len(query)<=500:raise ValueError('Введите запрос длиной до 500 символов')
    words=list(dict.fromkeys(re.findall(r'[^\W_]+',query.lower(),re.UNICODE)))
    words=[w for w in words if len(w)>=2 and w not in STOP][:20]
    if not words:raise ValueError('Введите поисковые слова')
    out=[]
    for w in words:
        stem=w
        if expanded and re.fullmatch('[а-яё]+',w):
            for e in ENDINGS:
                if w.endswith(e) and len(w)-len(e)>=4:
                    stem=w[:-len(e)];break
        out.append((w,stem))
    return out

def document_scope(doc_ids):
    """None means all documents; an explicit list must be nonempty and valid."""
    if doc_ids is None:return None
    if not isinstance(doc_ids,list) or not 1<=len(doc_ids)<=MAX_DOCS or any(not isinstance(i,str) or not re.fullmatch('[a-f0-9]{64}',i) for i in doc_ids):
        raise ValueError('Некорректный выбор документов')
    return list(dict.fromkeys(doc_ids))

def scope_condition(doc_ids, column='f.doc_id'):
    # Column names are chosen by callers, never by request data.
    return (' AND '+column+' IN ('+','.join('?' for _ in doc_ids)+')',doc_ids) if doc_ids else ('',[])

def search(query,expanded=True,doc_ids=None):
    if type(expanded) is not bool:raise ValueError('Некорректный режим поиска')
    pairs=terms(query,expanded)
    # All words are tokenized, quoted and never interpreted as FTS operators.
    match=' OR '.join('"'+w+'"'+('*' if expanded and len(w)>=4 else '') for w in dict.fromkeys(stem for _,stem in pairs))
    scope,args=scope_condition(document_scope(doc_ids))
    with connect() as db:
        rows=list(db.execute('SELECT d.name,f.doc_id,f.position,f.location,f.body,bm25(fragments) AS rank FROM fragments f JOIN docs d ON d.id=f.doc_id WHERE fragments MATCH ?'+scope+' ORDER BY rank, d.name, f.position LIMIT 150',(match,*args)))
    scored=[]
    for r in rows:
        r=dict(r);tokens=set(re.findall(r'[^\W_]+',r['body'].lower(),re.UNICODE))
        exact=sum(w in tokens for w,_ in pairs)
        matched=sum((any(t.startswith(stem) for t in tokens) if expanded and len(stem)>=4 else stem in tokens) for _,stem in pairs)
        if not matched:continue
        r.update(matched_terms=matched,total_terms=len(pairs),exact_terms=exact)
        scored.append(r)
    scored.sort(key=lambda r:(-r['matched_terms'],-r['exact_terms'],r['rank'],r['name'],r['position']))
    # Preserve the best result, then limit crowding by repeated fragments from one document.
    selected=[];deferred=[];counts={}
    for r in scored:
        k=r['doc_id']
        if counts.get(k,0)>=3:deferred.append(r);continue
        selected.append(r);counts[k]=counts.get(k,0)+1
    return [{k:v for k,v in r.items() if k!='rank'} for r in (selected+deferred)[:15]]

def context_rank(query,results,expanded=True):
    """Keep the leading ranked result, then favor uncovered query terms among
    similarly relevant candidates. No extra inference or external requests.
    Semantic-only matches keep their original rank when lexical novelty is absent.
    """
    pairs=terms(query,expanded)
    def hits(row):
        tokens=set(re.findall(r'[^\W_]+',row['body'].lower(),re.UNICODE))
        return {word for word,stem in pairs if
                any(t.startswith(stem) for t in tokens) if expanded and len(stem)>=4} | {
                word for word,stem in pairs if not (expanded and len(stem)>=4) and stem in tokens}
    remaining=[(i,r,hits(r)) for i,r in enumerate(results)]
    ordered=[];covered=set()
    while remaining:
        # Only reorder within the next four original ranks and at most one
        # matched term below the highest-ranked candidate.
        _,_,top=remaining[0]
        eligible=[v for v in remaining[:4] if len(v[2])>=len(top)-1]
        chosen=max(eligible,key=lambda v:(len(v[2]-covered),-v[0])) if ordered else remaining[0]
        remaining.remove(chosen)
        ordered.append(chosen[1]);covered.update(chosen[2])
    return ordered


def context(query,material='',expanded=True,results=None,slide_count=None):
    if not isinstance(material,str) or len(material)>20000:raise ValueError('Материал должен содержать не более 20 000 символов')
    if slide_count is not None and (type(slide_count) is not int or slide_count not in (5,10,15,20)):
        raise ValueError('Недопустимое число слайдов')
    results=search(query,expanded) if results is None else results
    new=material;chosen=[];skipped=0;counts={}
    limit={5:4,10:6,15:8,20:8}.get(slide_count,8)
    ordered=context_rank(query,results,expanded) if slide_count is not None else results
    # Exact repeated text from imported versions should not fill the context.
    # Do not strip punctuation, case, signs or numbers.
    seen_bodies=set()
    duplicate_fragments=0
    # Prefer broad coverage of the available source documents without inventing facts.
    for r in ordered:
        if len(chosen)>=limit:break
        fingerprint=' '.join(r['body'].split())
        if slide_count is not None and fingerprint in seen_bodies:
            skipped+=1;duplicate_fragments+=1;continue
        name=re.sub(r'[\r\n\[\]]','_',r['name'])
        block=f'[Источник: {name}]\n'+(r['location']+'\n' if r['location'] else '')+r['body']
        addition=('\n\n' if new else '')+block
        if block in new or counts.get(r['doc_id'],0)>=3 or len(new)+len(addition)>20000:
            skipped+=1;continue
        new+=addition;chosen.append({k:r[k] for k in ('name','doc_id','position','location','matched_terms','total_terms')});counts[r['doc_id']]=counts.get(r['doc_id'],0)+1
        seen_bodies.add(fingerprint)
    return {'material':new,'sources':chosen,'found':len(results),'skipped':skipped,'characters':len(new),
            **({'fragment_limit':limit,'duplicate_fragments':duplicate_fragments} if slide_count is not None else {})}
