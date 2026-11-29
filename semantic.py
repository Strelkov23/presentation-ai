"""Optional local vector retrieval. No external API or automatic model download."""
import math, os, re, struct
import knowledge

BATCH=24
MAX_DIM=4096

def model_info(api):
    name=os.environ.get('PRESENTATION_EMBED_MODEL','bge-m3:latest')
    if not name or 'cloud' in name.lower():raise ValueError('Укажите локальную модель эмбеддингов без облачных функций')
    for row in api('/api/tags').get('models',[]):
        if row.get('name')==name and isinstance(row.get('digest'),str) and row['digest']:
            return name,name+'@'+row['digest']
    raise ValueError(f'Локальная модель {name} не установлена. Установите её в Ollama и отключите облачные функции.')

def vectors(api,name,texts):
    raw=api('/api/embed',{'model':name,'input':texts,'truncate':False}).get('embeddings')
    if not isinstance(raw,list) or len(raw)!=len(texts):raise ValueError('Модель вернула неверное число векторов')
    out=[]
    for v in raw:
        if not isinstance(v,list) or not 1<=len(v)<=MAX_DIM or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):raise ValueError('Некорректный вектор модели')
        norm=math.hypot(*v)
        if not math.isfinite(norm) or norm<=0:raise ValueError('Нулевой вектор модели')
        out.append(tuple(x/norm for x in v))
    if len({len(v) for v in out})>1:raise ValueError('Размерности векторов различаются')
    return out

def schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS embeddings (doc_id TEXT NOT NULL REFERENCES docs(id) ON DELETE CASCADE, position INTEGER NOT NULL, model TEXT NOT NULL, vector BLOB NOT NULL, PRIMARY KEY(doc_id,position,model))')

def stats(db,key):
    total=db.execute('SELECT count(*) FROM fragments').fetchone()[0]
    indexed=db.execute('SELECT count(*) FROM embeddings WHERE model=?',(key,)).fetchone()[0]
    return {'total':total,'indexed':indexed,'complete':total==indexed}

def status(api):
    name,key=model_info(api)
    with knowledge.connect() as db:
        schema(db);return {'model':name,**stats(db,key)}

def index(api):
    name,key=model_info(api)
    with knowledge.connect() as db:
        schema(db)
        # Keep a single model revision to bound database growth.
        db.execute('DELETE FROM embeddings WHERE model<>?',(key,))
        rows=list(db.execute('SELECT f.doc_id,f.position,f.body FROM fragments f LEFT JOIN embeddings e ON e.doc_id=f.doc_id AND e.position=f.position AND e.model=? WHERE e.doc_id IS NULL ORDER BY f.doc_id,f.position LIMIT ?',(key,BATCH)))
        if rows:
            vec=vectors(api,name,[r['body'] for r in rows])
            if model_info(api)[1]!=key:raise ValueError('Модель изменилась во время индексации. Повторите операцию.')
            db.executemany('INSERT OR REPLACE INTO embeddings VALUES (?,?,?,?)',[(r['doc_id'],r['position'],key,struct.pack('<%df'%len(v),*v)) for r,v in zip(rows,vec)])
        return {'model':name,**stats(db,key)}

def search(api,query,expanded=True,doc_ids=None):
    pairs=knowledge.terms(query,expanded)
    selected=knowledge.document_scope(doc_ids)
    scope,args=knowledge.scope_condition(selected)
    name,key=model_info(api)
    with knowledge.connect() as db:
        schema(db)
        if selected is None:s=stats(db,key)
        else:
            total=db.execute('SELECT count(*) FROM fragments f WHERE 1=1'+scope,args).fetchone()[0]
            indexed=db.execute('SELECT count(*) FROM embeddings e JOIN fragments f ON f.doc_id=e.doc_id AND f.position=e.position WHERE e.model=?'+scope,(key,*args)).fetchone()[0]
            s={'total':total,'indexed':indexed,'complete':total==indexed}
        if not s['complete']:raise ValueError(f"Сначала обновите смысловой индекс: {s['indexed']} из {s['total']} фрагментов")
        if not s['total']:return []
        q=vectors(api,name,[query])[0]
        if model_info(api)[1]!=key:raise ValueError('Модель изменилась во время поиска. Обновите индекс.')
        rows=db.execute('SELECT d.name,f.doc_id,f.position,f.location,f.body,e.vector FROM embeddings e JOIN fragments f ON f.doc_id=e.doc_id AND f.position=e.position JOIN docs d ON d.id=f.doc_id WHERE e.model=?'+scope,(key,*args))
        # Scan bounded database, keep vectors out of returned source data.
        semantic=[]
        for row in rows:
            blob=row['vector']
            if len(blob)!=4*len(q):raise ValueError('Размерность индекса изменилась. Установите прежнюю модель или пересоздайте индекс.')
            v=struct.unpack('<%df'%len(q),blob);score=sum(a*b for a,b in zip(q,v))
            if score>=0.45:
                r=dict(row);del r['vector'];r['semantic_score']=round(min(1.,score),4);semantic.append(r)
    semantic.sort(key=lambda r:(-r['semantic_score'],r['name'],r['position']))
    lexical=knowledge.search(query,expanded,selected)
    by={};rank={}
    # Reciprocal rank fusion: lexical evidence and vector similarity both contribute.
    for source in (semantic[:60],lexical):
        for i,r in enumerate(source):
            k=(r['doc_id'],r['position']);by.setdefault(k,{}).update(r);rank[k]=rank.get(k,0)+1/(20+i+1)
    ordered=sorted(by,key=lambda k:(-rank[k],k));selected=[];deferred=[];counts={}
    for k in ordered:
        r=by[k];r.setdefault('matched_terms',0);r.setdefault('exact_terms',0);r.setdefault('total_terms',len(pairs));r.setdefault('semantic_score',None)
        if counts.get(k[0],0)>=3:deferred.append(r)
        else:selected.append(r);counts[k[0]]=counts.get(k[0],0)+1
    return (selected+deferred)[:15]
