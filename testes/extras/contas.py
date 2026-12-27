"""Refaz por outro caminho as contas dos dados e dos bônus das fichas reais, e compara com o bot."""
import sys,re,random,json,math; from pathlib import Path; sys.path.insert(0,'.')
from icebot.dados import rolar,ErroDeDado
import bot; from icebot.fichas import Ficha,PERICIAS,ATRIBUTOS
import isolar  # noqa: F401 (links de verdade ficam de fora)
random.seed(int(sys.argv[1])); ruim=0
def conta(expr,det):  # soma refeita só a partir do que o jogador lê no detalhe
    t=0
    for sin,p in re.findall(r'(^|[+−] )([^+−]+)',det):
        if '[' in p:
            v=p.split('→')[1] if '→' in p else p[p.index('[')+1:p.index(']')]; x=sum(int(a) for a in re.findall(r'\d+',v))
        else: x=int(p)
        t+=-x if sin.startswith('−') else x
    return t
N=60000
for _ in range(N):
    ts=[]
    for i in range(random.randint(1,4)):
        n,l=random.randint(1,12),random.choice([4,6,8,10,12,20,100]); k=random.randint(1,n)
        ts.append((random.choice('+-') if i or random.random()<.1 else '')+random.choice([f'{n}d{l}',f'd{l}',f'{n}d{l}k{k}',f'{n}d{l}kh{k}',f'{n}d{l}kl{k}',str(random.randint(0,30))]))
    e=''.join(ts); c=random.random()<.3
    r=rolar(e if random.random()<.5 else e.replace('+',' + ').upper(),critico=c)
    if conta(e,r.detalhe)!=r.total: ruim+=1; print('SOMA',e,r)
    for (n,l,lh,k),(n2,l2,ds,fic) in zip(re.findall(r'(\d*)d(\d+)(?:k([hl]?)(\d+))?',e),re.findall(r'(\d+)d(\d+) \[([^\]]*)\](?: → ([\d, ]+))?',r.detalhe)):
        ds=[int(x) for x in ds.split(',')]; esp=int(n or 1)*(2 if c else 1)
        if len(ds)!=esp or l!=l2 or not all(1<=x<=int(l) for x in ds): ruim+=1; print('DADOS',e,c,r)
        if k and sorted(int(x) for x in fic.split(','))!=sorted(sorted(ds)[:int(k)] if lh=='l' else sorted(ds)[-int(k):]): ruim+=1; print('MANTER',e,r)
print(N,'expressões |',ruim,'erros')
H={'acrobatics':'dexterity','arcana':'intelligence','athletics':'strength','stealth':'dexterity','perception':'wisdom','insight':'wisdom','persuasion':'charisma'}
n=difs=0
for p in Path('fichas').glob('*.json'):
    c=json.loads(p.read_text('utf8'))['character']; f=Ficha.de_bytes(p.read_bytes()); nv=sum(k['level'] for k in c['details']['classes']); pr=math.ceil(nv/4)+1
    M={a:math.floor((v['score']-10)/2) for a,v in c['attributes'].items() if isinstance(v,dict) and 'score' in v}
    for k,(nome,at) in PERICIAS.items():
        s=c['skills'].get(k,{}); esp=M[at]+pr*(2 if s.get('expertise') else 1 if s.get('proficiency') else 0)+(s.get('bonus') or 0); n+=1
        if f.pericia(k)!=esp or (k in H and H[k]!=at): difs+=1; print('PERICIA',f.nome,k,f.pericia(k),esp)
    for a in ATRIBUTOS:
        n+=1
        if f.salvaguarda(a)!=M[a]+pr*bool(c['attributes'][a].get('savingThrowProficiency')): difs+=1; print('SALV',f.nome,a)
    w=0
    for i in c['equipment'].get('items') or []: w+=(i.get('weight') or 0)*(i.get('quantity') if i.get('quantity') is not None else 1)
    n+=1; q=c['equipment']; w+=0 if q.get('ignoreCoinWeight',True) else sum((q.get('currency') or {}).values())/50
    if abs(w-f.peso)>1e-6: difs+=1; print('PESO',f.nome,w,f.peso)
print(n,'valores de ficha conferidos |',difs,'diferenças'); sys.exit(bool(ruim or difs))
