# IceStrahdBot

Bot de Discord para mesas de D&D 5e (2014) que usam fichas do Ice5e. Ele rola dados com os bônus da ficha, confere a ficha, mostra o inventário e consulta regras. Não tem nenhuma informação da campanha.

## Ligar

1. No arquivo `.env`, preencha `DISCORD_TOKEN` e `GUILD_ID` e salve.
2. No VS Code, aperte **F5**. Sem o VS Code: `.venv\Scripts\python bot.py`.

O bot fica online enquanto o programa estiver rodando. Para desligar, use Ctrl+C.

Em outro computador, antes: `python -m venv .venv`, depois `.venv\Scripts\pip install -r requirements.txt`, e copie `.env.example` para `.env`.

## Primeira vez no servidor

Use `/mestre vincular` para ligar cada jogador ao personagem. Os comandos `/mestre` exigem a permissão **Gerenciar servidor**.

## Comandos

| Comando | O que faz | Quem vê |
|---|---|---|
| `/rolar` `/teste` `/salvaguarda` `/ataque` `/iniciativa` | Rola dados; todos menos `/rolar` usam a ficha | todos (há a opção `secreto`, menos na iniciativa) |
| `/ficha ver` `/ficha analisar` `/ficha atualizar` | Só a própria ficha | só o jogador |
| `/inventario` | Itens, moedas e peso | só o jogador |
| `/regra` | Regras, condições, magias, equipamento | só quem pediu (há a opção `publico`) |
| `/mestre vincular` `enviar` `fichas` `analisar` | Administra as fichas | só o Mestre |

## Limites

- As regras vêm de três lugares: 500 páginas em português conferidas (`banco/pacotes/`), páginas do Notion do Mestre e o SRD 5.1, em inglês, para o resto (quase todas as magias de 4º nível ou mais e classes que a mesa não usa). Juntos, ainda não cobrem o livro inteiro.
- Para mudar uma página conferida, edite o arquivo em `banco/pacotes/`, rode `python ferramentas/juntar_banco.py` e reinicie o bot. Os registros da conferência estão em `banco/checagem/`.
- Sinônimos da busca e palavras bloqueadas da campanha ficam em `icebot/sinonimos.py`.
- As páginas do Notion são uma cópia: se mudarem lá, é preciso importar de novo (`ferramentas/importar_notion.py`). Só entram as páginas da lista fechada desse arquivo, e a importação para se achar um termo da campanha.
- A análise não confere compra de pontos, quantidade de perícias e idiomas, magias nem equipamento inicial.
- Bônus que dependem da situação (Fúria, Ataque Furtivo, Bênção) entram em `dano_extra` ou em `/rolar`.
- O bot não busca a ficha no Ice5e: quando ela mudar, é preciso enviar o JSON novo.

## Testes

`.venv\Scripts\python -m pytest`

## Créditos

Regras: System Reference Document 5.1, © Wizards of the Coast LLC, licença [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode), adaptado a partir dos dados de [5e-bits/5e-database](https://github.com/5e-bits/5e-database) (MIT).
