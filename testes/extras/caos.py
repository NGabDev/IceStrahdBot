"""Milhares de comandos aleatórios com as fichas reais, em memória, com as mesmas checagens que o Discord faz."""
import asyncio,random,sys,tempfile,time,traceback,json
from pathlib import Path
from collections import Counter
sys.path[:0]=['.','testes']
import bot
import isolar  # noqa: F401 (links de verdade ficam de fora)
from icebot.dados import ErroDeDado
from icebot.fichas import *
from icebot.historico import Historico
from icebot.ice5e import Pedidos
from test_bot import interacao
seed=int(sys.argv[1]) if len(sys.argv)>1 else int(time.time()); N=int(sys.argv[2]) if len(sys.argv)>2 else 20000
random.seed(seed); t=Path(tempfile.mkdtemp())
bot.historico=Historico(t/'h.jsonl'); bot.pedidos=Pedidos(t/'p.json')
bot.arquivo.vinculos={str(i+1):k for i,k in enumerate(bot.arquivo.fichas)}
bot.arquivo._gravar=staticmethod(lambda *a:None)
lixo=["","  ","-1","1d4","2","+3","1d6+2","0d6","1d0","999999d6","1d6+","d20","🎲","a"*300,"1d6 fogo","--1","²","١d6","1d6k9","4d6k3","2d20kl1","#1","#99999","#-1","\n","`","**","@everyone","nan","1e9","00000000000000000000001","9"*90,"1d1000","100d1000","<@1>"]
E=random.choice; b=lambda:E([True,False])
def nome():
    f=E(list(bot.arquivo.fichas.values())); a=[x['name'] for x in f.armas]+[bot.traducao.item(x['name']) for x in f.armas]+list(f.magias_de_ataque)+['Ataque mágico','raio místico']
    return E(a+lixo[:12])
perg=[l.split(' = ')[0] for l in open('testes/perguntas.txt',encoding='utf8') if ' = ' in l]
v=lambda:E([-1,0,1]); x=lambda:E(["","","","1d4","2","-1"]+lixo)
def sorteio(u):
    f=bot.arquivo.do_jogador(u); at=E(list(ATRIBUTOS))
    return E([
     (bot.cmd_rolar,(E(lixo+["2d6+3"]*20),),dict(secreto=b())),
     (bot.cmd_teste,(E(list(bot.TESTES)+[f"f:{q}" for q in (f.ferramentas if f else ())]*3+lixo+["Furtividade","ferramentas de ladrão"]),v(),b(),x(),E(["",at])),{}),
     (bot.cmd_salvaguarda,(at,v(),b(),x()),{}),(bot.cmd_iniciativa,(v(),),{}),(bot.cmd_morte,(v(),b(),x()),{}),
     (bot.cmd_ataque,(nome(),v(),b(),x(),b(),b(),x()),{}),
     (bot.ficha_ver,(),{}),(bot.ficha_analisar,(),{}),(bot.ficha_atualizar,(),{}),
     (bot.cmd_inventario,(E(["","tocha","prata"]+lixo),),{}),
     (bot.cmd_regra,(E(perg+lixo+[f"#{random.randrange(1300)}"]*30),b()),{}),
     (bot.cmd_historico,(E(["","rolagem","analise"]),random.randint(1,30)),{}),
     (bot.mestre_historico,(E(["",*[g.nome for g in bot.arquivo.fichas.values()],"x"]),E(["","ficha"]),random.randint(1,30)),{}),
     (bot.mestre_fichas,(),{}),(bot.mestre_ver,(E([*[g.nome for g in bot.arquivo.fichas.values()],"zz"]),),{}),(bot.mestre_pedidos,(),{}),(bot.mestre_analisar,(E([*[g.nome for g in bot.arquivo.fichas.values()],"zz"]),),{}),(bot.cmd_ajuda,(),{})])
def caber(e):
    d=e.to_dict(); tot=len(d.get('title',''))+len(d.get('description',''))+len(d.get('footer',{}).get('text',''))
    assert len(d.get('title',''))<=256 and len(d.get('description',''))<=4096 and len(d.get('footer',{}).get('text',''))<=2048
    for c in d.get('fields',[]):
        assert 1<=len(c['name'])<=256 and 1<=len(c['value'])<=1024,(c['name'],len(c['value'])); tot+=len(c['name'])+len(c['value'])
    assert tot<=6000,tot
    assert d.get('title') or d.get('description')
async def main():
    falhas=Counter(); usos=Counter(); erros=Counter(); lento=[]
    for n in range(N):
        u=random.randint(1,8); it=interacao(u,mestre=True); 
        for f in bot.arquivo.fichas.values(): f.combate['exhaustion']=E([0,0,0,1,3,4,5])
        cmd,a,k=sorteio(u); usos[cmd.qualified_name]+=1; t0=time.perf_counter()
        try:
            await cmd.callback(it,*a,**k)
            c=it.response.send_message.call_args
            assert it.response.send_message.await_count==1
            e=c.kwargs.get('embed')
            if e: caber(e)
            else: assert 0<len(c.args[0])<=2000
            if cmd.qualified_name.split()[0] in('ficha','inventario','historico','mestre') and cmd is not bot.ficha_atualizar: assert c.kwargs['ephemeral']
        except (ErroDeFicha,ErroDeDado) as er: erros[str(er)[:60]]+=1; assert len(str(er))<2000
        except Exception as er:
            falhas[(cmd.qualified_name,repr(er)[:120])]+=1
            if falhas[(cmd.qualified_name,repr(er)[:120])]==1: print(cmd.qualified_name,a,k); traceback.print_exc(limit=-3)
        dt=time.perf_counter()-t0
        if dt>.15: lento.append((round(dt,2),cmd.qualified_name,str(a)[:60]))
        if n%7==0:
            for fn in (bot.completar_arma,bot.completar_ferramenta,bot.completar_regra,bot.completar_personagem):
                r=await fn(it,E(lixo+perg)); assert len(r)<=25 and all(1<=len(c.name)<=100 and 1<=len(c.value)<=100 for c in r),(fn.__name__,[c.name for c in r])
    ruim=sum(falhas.values()); print('semente',seed,'|',N,'comandos | falhas',sum(falhas.values()),dict(falhas)); print('avisos ao usuário',erros.most_common(12)); print('lentos',len(lento),sorted(lento)[-5:]); print('histórico',(t/'h.jsonl').stat().st_size//1024,'KB'); return ruim
sys.exit(bool(asyncio.run(main())))
