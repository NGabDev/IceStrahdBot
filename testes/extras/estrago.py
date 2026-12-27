"""Estraga cada campo das fichas reais, um de cada vez, e usa todos os comandos de ficha."""
import asyncio,copy,json,sys,random,tempfile,traceback
from pathlib import Path
from collections import Counter
sys.path[:0]=['.','testes']
import bot
import isolar  # noqa: F401 (links de verdade ficam de fora)
from icebot.fichas import *; from icebot.dados import ErroDeDado
from icebot.historico import Historico
from test_bot import interacao
bot.historico=Historico(Path(tempfile.mkdtemp())/'h.jsonl')
R=[None,"",[],{}, "texto",-5,10**12,True,3.7,[None],{"a":None},"NaN",float('nan')]
def caminhos(o,p=()):
    if len(p)>5: return
    it=o.items() if isinstance(o,dict) else list(enumerate(o))[:3] if isinstance(o,list) else ()
    for k,v in it: yield p+(k,); yield from caminhos(v,p+(k,))
async def usar(f):
    bot.arquivo.fichas={normalizar(f.nome):f}; bot.arquivo.vinculos={'1':normalizar(f.nome)}
    for c,a in [(bot.ficha_ver,()),(bot.ficha_analisar,()),(bot.cmd_inventario,("",)),(bot.cmd_inventario,("a",)),(bot.cmd_iniciativa,()),(bot.cmd_teste,("p:stealth",)),(bot.cmd_salvaguarda,("wisdom",)),(bot.mestre_fichas,())]+[(bot.cmd_ataque,(str(x["name"]),0,True)) for x in f.armas[:3]]+[(bot.cmd_ataque,("Ataque mágico",)),(bot.completar_arma,("",)),(bot.completar_ferramenta,("",))]:
        it=interacao()
        try: await (c.callback(it,*a) if hasattr(c,'callback') else c(it,*a))
        except (ErroDeFicha,ErroDeDado): pass
parte,partes=(int(x) for x in (sys.argv[1:3] or (0,1)))  # ex.: 0 4 = primeira de quatro partes
def main():
    import logging; logging.disable(50); falhas=Counter(); n=0
    for p in sorted(Path('fichas').glob('*.json')):
        d=json.loads(p.read_text('utf-8'))
        d['character'].pop('magic_x',None)
        cs=[c for c in caminhos(d) if not any(x in c for x in('combatSession','levelUpSummaries','description','traitId','id'))]
        random.seed(5); random.shuffle(cs)
        for c in cs[:900][parte::partes]:
            x=copy.deepcopy(d); o=x
            for k in c[:-1]: o=o[k]
            o[c[-1]]=random.choice(R); n+=1
            try: f=Ficha.de_bytes(json.dumps(x).encode()); bot.ensaiar(f)
            except ErroDeFicha: continue
            except Exception as e: falhas[('ler',repr(e)[:90])]+=1; continue
            try: asyncio.run(usar(f))
            except Exception as e:
                tb=traceback.extract_tb(e.__traceback__)[-1]; k=(tb.filename[-14:],tb.lineno,repr(e)[:80]); falhas[k]+=1
                if falhas[k]==1: print(c,repr(o[c[-1]]),k)
    print(n,'fichas estragadas;',sum(falhas.values()),'quebras,',len(falhas),'tipos'); return sum(falhas.values())
sys.exit(bool(main()))
