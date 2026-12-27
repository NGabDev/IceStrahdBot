# joga sem parar na pasta temporária até ser morto; só avisa "ok" depois de o jogador receber a resposta
import asyncio,random,sys
from pathlib import Path
sys.path[:0]=['.','testes']
import bot
import isolar  # noqa: F401 (links de verdade ficam de fora)
from icebot.fichas import Arquivo,ATRIBUTOS
from icebot.historico import Historico
from icebot.ice5e import Pedidos
from test_bot import interacao
t=Path(sys.argv[1]); random.seed(int(sys.argv[2])); inicio=int(sys.argv[3])
bot.arquivo=Arquivo(t/'fichas',t/'v.json'); bot.historico=Historico(t/'h.jsonl'); bot.pedidos=Pedidos(t/'p.json')
print('volta',len(bot.arquivo.fichas),len(bot.arquivo.vinculos),len(bot.arquivo.problemas),flush=True)
chaves=list(bot.arquivo.fichas)
async def main():
    n=inicio
    while True:
        n+=1; u=random.randint(1,7); it=interacao(u); f=bot.arquivo.do_jogador(u); r=random.random()
        if r<.8:
            bot.anotar(it,'rolagem',f'acao {n}','x',f)
        elif r<.9: await bot.cmd_iniciativa.callback(it,0)
        elif r<.95:
            k=random.choice(chaves); bot.pedidos.abrir(k,str(n)); print('pedido',k,n,flush=True); continue
        else:
            bot.arquivo.vincular(u,f.nome)
        if r<.8: print('ok',n,flush=True)
asyncio.run(main())
