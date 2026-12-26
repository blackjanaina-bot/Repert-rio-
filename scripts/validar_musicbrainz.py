import json, time, urllib.request, urllib.parse, unicodedata, re, pathlib, argparse
p=argparse.ArgumentParser()
p.add_argument('--limit',type=int,default=0)
args=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1]
catalog=json.loads((root/'catalogo_videoke_v2.json').read_text(encoding='utf-8'))
out=root/'mapeamento'/'validacao_musicbrainz.json'
results=json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s).casefold() if c.isalnum())
def quote(s):
    return '"'+s.replace(chr(92),chr(92)*2).replace('"',chr(92)+'"')+'"'
def request(query):
    url='https://musicbrainz.org/ws/2/recording?'+urllib.parse.urlencode({'query':query,'fmt':'json','limit':100})
    for i in range(4):
        time.sleep(1.2 if i==0 else 5*2**i)
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'RepertorioVideoke/1.0 (https://github.com/blackjanaina-bot/Repert-rio-)'})
            with urllib.request.urlopen(req,timeout=30) as response: return json.load(response),url
        except (OSError,ValueError) as e: error=str(e)
    raise RuntimeError(error)
def save():
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(results,ensure_ascii=False),encoding='utf-8')
    tmp.replace(out)
done=0
for s in catalog:
    k=str(s['codigo'])
    if k in results and results[k].get('status')!='erro': continue
    if args.limit and done>=args.limit: break
    name=s['interprete']; title=s['titulo']
    if '...' in name or '…' in name:
        results[k]={'status':'truncado_revisar'}; continue
    try:
        data,url=request('artist:'+quote(name)+' AND recording:'+quote(title))
        hits=[]
        for rec in data.get('recordings',[]):
            if norm(rec.get('title',''))!=norm(title): continue
            credits=rec.get('artist-credit',[])
            if not any(norm(x.get('name',''))==norm(name) or norm(x.get('artist',{}).get('name',''))==norm(name) for x in credits): continue
            hits.append({'mbid':rec['id'],'artistas':[x.get('artist',{}).get('id') for x in credits],'fonte':'https://musicbrainz.org/recording/'+rec['id']})
        identities={tuple(x['artistas']) for x in hits}
        results[k]={'status':'titulo_credito_corroborado' if hits and len(identities)==1 else 'ambiguo' if hits else 'sem_correspondencia','consulta':url,'candidatos':hits}
    except RuntimeError as e:
        results[k]={'status':'erro','erro':str(e)}
        save()
        break
    done+=1
    save()
save()
print('Registros:',len(results),'Consultas nesta execução:',done)
