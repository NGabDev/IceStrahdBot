"""Mata o bot à força no meio de uma sessão simulada, muitas vezes, e confere se algo se perdeu. Usa cópias temporárias."""
import json,random,shutil,subprocess,sys,tempfile,time
from pathlib import Path
S=Path(__file__).parent; seed=int(sys.argv[1]); random.seed(seed); t=Path(tempfile.mkdtemp())
sys.path.insert(0,'.')
import bot
import isolar  # noqa: F401 (links de verdade ficam de fora)
(t/'fichas').mkdir()
for p in Path('fichas').glob('*.json'): shutil.copy(p,t/'fichas')
from icebot.fichas import Arquivo
a=Arquivo(t/'fichas',t/'v.json')
for i,f in enumerate(a.fichas.values()): a.vincular(i+1,f.nome)
certos=dict(a.vinculos); acks=set(); ped={}; n=0; ruins=[]; mortes=0; fim=time.time()+45
while time.time()<fim:
    p=subprocess.Popen([sys.executable,str(S/'quedas_filho.py'),str(t),str(seed*100+mortes),str(n)],stdout=subprocess.PIPE,text=True,encoding='utf8')
    volta=p.stdout.readline().split()
    if volta!=['volta','7','7','0']: ruins.append(('volta',mortes,volta))
    import threading
    threading.Timer(random.uniform(.05,1.2),p.kill).start()
    for l in p.stdout:
        w=l.split()
        if not l.endswith('\n') or not w: continue
        if w[0]=='ok': acks.add(int(w[1])); n=max(n,int(w[1]))
        elif w[0]=='pedido': ped[' '.join(w[1:-1])]=int(w[-1]); n=max(n,int(w[-1]))
    p.wait(); mortes+=1; n+=5
    if volta[:1]!=['volta']: break
lidas=set(); cortadas=0
for l in (t/'h.jsonl').read_text('utf-8',errors='replace').splitlines():
    try: e=json.loads(l)
    except ValueError: cortadas+=1; continue
    if e['titulo'].startswith('acao '): lidas.add(int(e['titulo'][5:]))
fim=Arquivo(t/'fichas',t/'v.json'); pf=bot.Pedidos(t/'p.json').abertos
print(f'semente {seed}: {mortes} quedas | {len(acks)} rolagens confirmadas, {len(acks-lidas)} perdidas, {cortadas} linhas cortadas | vínculos iguais: {fim.vinculos==certos} | pedidos perdidos: {[k for k,v in ped.items() if int(pf.get(k,-1))<v]} | problemas: {ruins[:4]}')
perdidos=[k for k,v in ped.items() if int(pf.get(k,-1))<v]; shutil.rmtree(t); sys.exit(bool(acks-lidas or cortadas or ruins or perdidos or fim.vinculos!=certos))
