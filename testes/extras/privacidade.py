"""Um jogador tenta ver ou usar o que é de outro."""
import sys,asyncio,tempfile; from pathlib import Path; sys.path[:0]=['.','testes']
import bot; from icebot.fichas import ErroDeFicha,normalizar; from icebot.historico import Historico; from icebot.ice5e import Pedidos; from test_bot import interacao
import isolar  # noqa: F401 (links de verdade ficam de fora)
t=Path(tempfile.mkdtemp()); bot.historico=Historico(t/'h'); bot.pedidos=Pedidos(t/'p')
fs=list(bot.arquivo.fichas.values()); bot.arquivo.vinculos={str(i+1):k for i,k in enumerate(bot.arquivo.fichas)}
for i,f in enumerate(fs): bot.historico.registrar('rolagem','SEGREDO '+f.nome,'x',usuario=i+1,ficha=normalizar(f.nome),secreto=True)
def txt(it):
    c=it.response.send_message.call_args; e=c.kwargs.get('embed'); return (str(e.to_dict()) if e else c.args[0]),c.kwargs.get('ephemeral')
n=ruim=0
for i,f in enumerate(fs):
    for cmd,a in ((bot.ficha_ver,()),(bot.ficha_analisar,()),(bot.cmd_inventario,()),(bot.cmd_historico,()),(bot.ficha_atualizar,())):
        it=interacao(i+1); asyncio.run(cmd.callback(it,*a)); s,ef=txt(it); n+=1
        outros=[g.nome for g in fs if g is not f and g.nome in s]
        if outros or (cmd is not bot.ficha_atualizar and not ef): ruim+=1; print('RUIM',f.nome,cmd.qualified_name,outros,ef)
    it=interacao(i+1); asyncio.run(bot.cmd_rolar.callback(it,'1d20',True)); n+=1; ruim+=not txt(it)[1]
    for g in fs:  # arma de outro personagem
        for a in g.armas:
            if normalizar(a['name']) in {normalizar(x['name']) for x in f.armas}: continue
            n+=1
            try: asyncio.run(bot.cmd_ataque.callback(interacao(i+1),a['name'])); ruim+=1; print('atacou com arma alheia',f.nome,a['name'])
            except ErroDeFicha: pass
for cmd in (bot.ficha_ver,bot.cmd_inventario,bot.ficha_analisar):  # visitante sem ficha
    n+=1
    try: asyncio.run(cmd.callback(interacao(99))); ruim+=1; print('visitante viu',cmd.qualified_name)
    except ErroDeFicha: pass
print(n,'tentativas |',ruim,'vazamentos'); sys.exit(bool(ruim))
