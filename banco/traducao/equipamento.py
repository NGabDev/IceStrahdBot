"""Traduz o lote de equipamento do SRD. Uso: python banco/traducao/equipamento.py"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
NOMES = dict(l.split("=", 1) for l in """\
874=Porrete
875=Adaga
876=Clava Grande
877=Machadinha
878=Azagaia
879=Martelo Leve
880=Maça
881=Bordão
882=Foice Curta
883=Lança
884=Besta Leve
885=Dardo
886=Arco Curto
887=Funda
888=Machado de Batalha
889=Mangual
890=Glaive
891=Machado Grande
892=Espada Grande
893=Alabarda
894=Lança de Montaria
895=Espada Longa
896=Malho
897=Maça Estrela
898=Pique
899=Rapieira
900=Cimitarra
901=Espada Curta
902=Tridente
903=Picareta de Guerra
904=Martelo de Guerra
905=Chicote
906=Zarabatana
907=Besta de Mão
908=Besta Pesada
909=Arco Longo
911=Armadura Acolchoada
912=Armadura de Couro
913=Armadura de Couro Batido
914=Gibão de Peles
915=Camisão de Malha
916=Brunea
917=Peitoral
918=Meia-Armadura
919=Cota de Anéis
920=Cota de Malha
921=Cota de Talas
922=Armadura de Placas
924=Ábaco
927=Caixa de Esmolas
928=Flechas, 20
929=Bloco de Incenso
930=Agulhas de Zarabatana, 50
931=Incensário
932=Virotes de Besta, 20
933=Balas de Funda, 20
934=Amuleto
936=Cristal
937=Orbe
938=Bastão
939=Cajado
940=Varinha
941=Mochila
942=Esferas de Metal, saco com 1.000
943=Barril
944=Cesto
945=Saco de Dormir
946=Sino
947=Cobertor
948=Roldana e Polia
949=Livro
950=Garrafa de Vidro
951=Balde
952=Estrepes
953=Vela
954=Estojo de Virotes
955=Estojo de Mapas ou Pergaminhos
956=Corrente, 10 pés
957=Giz, 1 pedaço
958=Baú
959=Roupas Comuns
960=Roupas de Fantasia
961=Roupas Finas
962=Roupas de Viajante
964=Pé de Cabra
965=Ramo de Visco
966=Totem
967=Cajado de Madeira
968=Varinha de Teixo
969=Emblema
970=Equipamento de Pesca
971=Frasco ou Caneca
972=Arpéu
973=Martelo
974=Marreta
976=Ampulheta
977=Armadilha de Caça
978=Tinta, frasco de 1 onça
979=Caneta Tinteiro
980=Jarro
981=Kit de Escalada
982=Kit de Disfarce
983=Kit de Falsificação
984=Kit de Herbalismo
986=Kit de Refeição
987=Kit de Venenos
988=Escada de Mão, 10 pés
989=Lamparina
990=Lanterna Furta-Fogo
991=Lanterna Coberta
992=Saquinho de Areia
993=Fechadura
994=Lupa
995=Algemas
996=Espelho de Aço
998=Papel, uma folha
999=Pergaminho, uma folha
1000=Perfume, frasco
1001=Picareta de Minerador
1002=Píton
1003=Veneno Básico, frasco
1004=Vara, 10 pés
1005=Panela de Ferro
1006=Algibeira
1007=Aljava
1008=Aríete Portátil
1009=Rações de Viagem, 1 dia
1010=Relicário
1011=Robe
1012=Corda de Cânhamo, 50 pés
1013=Corda de Seda, 50 pés
1014=Saco
1015=Balança de Mercador
1016=Cera para Lacre
1017=Pá
1018=Apito
1019=Anel de Sinete
1020=Faca Pequena
1021=Sabão
1023=Cravos de Ferro, 10
1024=Luneta
1025=Barbante, 10 pés
1026=Tenda para Duas Pessoas
1027=Caixa de Fogo
1028=Tocha
1029=Vestes Religiosas
1030=Frasco Pequeno
1031=Odre
1032=Pedra de Amolar
1033=Pacote de Assaltante
1034=Pacote de Diplomata
1035=Pacote de Masmorra
1036=Pacote de Artista
1037=Pacote de Aventureiro
1038=Pacote de Sacerdote
1039=Pacote de Estudioso
1040=Suprimentos de Alquimista
1041=Suprimentos de Cervejeiro
1042=Suprimentos de Calígrafo
1043=Ferramentas de Carpinteiro
1044=Ferramentas de Cartógrafo
1045=Ferramentas de Sapateiro
1046=Utensílios de Cozinheiro
1047=Ferramentas de Vidreiro
1048=Ferramentas de Joalheiro
1049=Ferramentas de Coureiro
1050=Ferramentas de Pedreiro
1051=Suprimentos de Pintor
1052=Ferramentas de Oleiro
1053=Ferramentas de Ferreiro
1054=Ferramentas de Funileiro
1055=Ferramentas de Tecelão
1056=Ferramentas de Entalhador
1057=Jogo de Dados
1058=Baralho
1059=Gaita de Foles
1060=Tambor
1061=Dulcimer
1062=Flauta
1063=Alaúde
1064=Lira
1065=Trompa
1066=Flauta de Pã
1067=Charamela
1068=Viola
1069=Ferramentas de Navegador
1071=Camelo
1072=Burro
1073=Mula
1074=Elefante
1075=Cavalo de Carga
1076=Cavalo de Montaria
1077=Mastim
1078=Pônei
1079=Cavalo de Guerra
1080=Barda Acolchoada
1081=Barda de Couro
1082=Barda de Couro Batido
1083=Barda de Peles
1084=Barda, Camisão de Malha
1085=Barda, Brunea
1086=Barda, Peitoral
1087=Barda, Meia-Armadura
1088=Barda, Cota de Anéis
1089=Barda, Cota de Malha
1090=Barda, Cota de Talas
1091=Barda de Placas
1092=Freio e Rédeas
1093=Carruagem
1094=Carroça
1095=Biga
1096=Ração para Animais, 1 dia
1097=Sela Exótica
1098=Sela Militar
1099=Sela de Carga
1100=Sela de Montaria
1101=Alforjes
1102=Trenó
1103=Estábulo, 1 dia
1104=Carroção
1105=Galé
1106=Barco de Quilha
1107=Dracar
1108=Barco a Remo
1109=Veleiro
1110=Navio de Guerra""".splitlines())
CATEGORIAS = {"Armor": "Armadura", "Adventuring Gear": "Equipamento de aventura",
              "Tools": "Ferramenta", "Mounts and Vehicles": "Montaria ou veículo"}
DANOS = {"Bludgeoning": "concussão", "Piercing": "perfuração", "Slashing": "corte"}
PROPS = {"Light": "Leve", "Finesse": "Acuidade", "Thrown": "Arremesso", "Two-Handed": "Duas Mãos",
         "Versatile": "Versátil", "Ammunition": "Munição", "Loading": "Recarga", "Heavy": "Pesada",
         "Reach": "Alcance", "Special": "Especial"}
# distância normal/longa em pés (Livro do Jogador, tabela de armas)
DISTANCIA = {875: (20, 60), 877: (20, 60), 878: (30, 120), 879: (20, 60), 883: (20, 60), 884: (80, 320),
             885: (20, 60), 886: (80, 320), 887: (30, 120), 902: (20, 60), 906: (25, 100), 907: (30, 120),
             908: (100, 400), 909: (150, 600)}
SAGRADO = ("Símbolo que representa um deus ou panteão: um amuleto, um emblema gravado no escudo ou uma caixinha com um "
           "fragmento de relíquia. Clérigo e Paladino podem usá-lo como foco de conjuração. Para isso, é preciso "
           "segurá-lo na mão, usá-lo à vista ou levá-lo no escudo.")
ARCANO = ("É um foco arcano: item feito para canalizar magia arcana, como orbe, cristal, bastão, cajado ou varinha. "
          "Feiticeiro, Bruxo e Mago podem usá-lo como foco de conjuração.")
DRUIDICO = ("É um foco druídico: ramo de visco ou azevinho, varinha ou cetro de teixo ou outra madeira especial, cajado "
            "tirado inteiro de uma árvore viva, ou totem com penas, pelos, ossos e dentes de animais sagrados. "
            "O Druida pode usá-lo como foco de conjuração.")
ARTESAO = ("Ferramentas de um ofício. Com proficiência nelas, você soma o bônus de proficiência aos testes de atributo "
           "feitos com as ferramentas desse ofício. Cada tipo exige uma proficiência separada.")
JOGO = ("Com proficiência neste jogo, você soma o bônus de proficiência aos testes de atributo para jogá-lo. "
        "Cada tipo de jogo exige uma proficiência separada.")
MUSICA = ("Com proficiência neste instrumento, você soma o bônus de proficiência aos testes de atributo para tocá-lo. "
          "O Bardo pode usá-lo como foco de conjuração. Cada instrumento exige uma proficiência separada.")
BARDA = ("Armadura para proteger cabeça, pescoço, peito e corpo de um animal. Qualquer armadura da tabela pode ser "
         "comprada como barda: custa quatro vezes a versão humanoide e pesa o dobro.")
RIO = ("Usado em lagos e rios. Descendo o rio, some a velocidade da correnteza (em geral 3 milhas, ou 4,8 km, por hora) "
       "à do barco. Não dá para remar contra uma correnteza forte, mas animais de carga na margem podem puxá-lo rio "
       "acima. Um barco a remo pesa 100 lb (45 kg), caso precisem carregá-lo por terra.")
KIT = "Com proficiência neste kit, você soma o bônus de proficiência aos testes de atributo para "
TEXTOS = {
    927: "Caixinha para esmolas. Costuma vir no pacote de sacerdote.",
    929: "Bloco de incenso. Costuma vir no pacote de sacerdote.",
    931: "Incensário. Costuma vir no pacote de sacerdote.",
    942: "Com uma ação, você espalha as esferas e cobre uma área plana quadrada de 10 pés (3 m) de lado.\n- Quem atravessa a área faz um teste de resistência de Destreza CD 10; se falhar, fica caído.\n- Quem passa com metade do deslocamento não precisa fazer o teste.",
    948: "Conjunto de roldanas com cabo e gancho. Permite içar até quatro vezes o peso que você normalmente consegue erguer.",
    949: "Pode conter poesia, relatos históricos, informações de um campo de estudo, diagramas ou qualquer coisa que caiba em texto e imagem. Um livro de magias é o grimório, item à parte.",
    952: "Com uma ação, você espalha um saco de estrepes numa área quadrada de 5 pés (1,5 m) de lado.\n- Quem entra na área faz um teste de resistência de Destreza CD 15. Se falhar, para de se mover neste turno e sofre 1 de dano de perfuração.\n- Esse dano reduz o deslocamento de caminhada em 10 pés (3 m) até a criatura recuperar ao menos 1 PV.\n- Quem passa com metade do deslocamento não precisa fazer o teste.",
    953: "Por 1 hora, emite luz plena num raio de 5 pés (1,5 m) e penumbra por mais 5 pés (1,5 m).",
    954: "Estojo de madeira para até 20 virotes de besta.",
    955: "Estojo cilíndrico de couro para até 10 folhas de papel ou 5 de pergaminho, enroladas.",
    956: "Tem 10 PV. Pode ser arrebentada com um teste de Força CD 20.",
    964: "Dá vantagem nos testes de Força em que a alavanca do pé de cabra possa ser usada.",
    970: "Inclui vara de madeira, linha de seda, boias de cortiça, anzóis de aço, pesos de chumbo, iscas de veludo e rede fina.",
    977: "Com uma ação, você arma um anel de aço dentado que se fecha quando uma criatura pisa na placa do centro. Uma corrente pesada o prende a algo imóvel, como uma árvore ou um cravo no chão.\n- Quem pisa faz um teste de resistência de Destreza CD 13. Se falhar, sofre 1d4 de dano de perfuração e para de se mover.\n- Até se soltar, só se move até onde a corrente alcança (em geral 3 pés, 0,9 m).\n- Com uma ação, a criatura presa, ou outra que a alcance, faz um teste de Força CD 13 para soltá-la. Cada falha causa 1 de dano de perfuração na criatura presa.",
    981: "Inclui pítons especiais, ponteiras para botas, luvas e um arnês. Com uma ação, você se ancora: não cai mais de 25 pés (7,5 m) do ponto da âncora, nem consegue escalar mais de 25 pés (7,5 m) além dele sem desfazê-la.",
    982: "Cosméticos, tinta de cabelo e pequenos adereços para mudar a aparência. " + KIT + "criar um disfarce visual.",
    983: "Papéis, pergaminhos, penas, tintas, selos, cera e folhas de ouro e prata para forjar documentos. " + KIT + "criar a falsificação física de um documento.",
    984: "Tesouras, pilão, bolsinhas e frascos para fazer remédios e poções. " + KIT + "identificar ou aplicar ervas. A proficiência também é exigida para criar antídoto e poções de cura.",
    986: "Caixa de lata com copo e talheres simples. Ela se prende por um fecho: um lado serve de panela e o outro de prato ou tigela rasa.",
    987: "Frascos, substâncias e equipamento para criar venenos. " + KIT + "criar ou usar venenos.",
    989: "Emite luz plena num raio de 15 pés (4,5 m) e penumbra por mais 30 pés (9 m). Queima por 6 horas com 1 frasco de óleo (cerca de meio litro).",
    990: "Emite luz plena num cone de 60 pés (18 m) e penumbra por mais 60 pés (18 m). Queima por 6 horas com 1 frasco de óleo (cerca de meio litro).",
    991: "Emite luz plena num raio de 30 pés (9 m) e penumbra por mais 30 pés (9 m). Queima por 6 horas com 1 frasco de óleo (cerca de meio litro). Com uma ação, você baixa a cobertura e a luz vira penumbra num raio de 5 pés (1,5 m).",
    992: "Saquinho de areia. Costuma vir no pacote de estudioso.",
    993: "Vem com a chave. Sem ela, uma criatura proficiente com ferramentas de ladrão pode abri-la com um teste de Destreza CD 15. O Mestre pode decidir que há fechaduras melhores, mais caras.",
    994: "Serve para ver de perto objetos pequenos e para acender fogo no lugar de pederneira: exige luz tão forte quanto a do sol, material inflamável e cerca de 5 minutos.\nDá vantagem nos testes de atributo para avaliar ou inspecionar um item pequeno ou muito detalhado.",
    995: "Prendem uma criatura Pequena ou Média.\n- Escapar: teste de Destreza CD 20.\n- Quebrar: teste de Força CD 20. As algemas têm 15 PV.\n- Vêm com 1 chave. Sem ela, uma criatura proficiente com ferramentas de ladrão pode abri-las com um teste de Destreza CD 15.",
    1003: "Com uma ação, você cobre com o veneno uma arma cortante ou perfurante, ou até 3 munições. A criatura atingida faz um teste de resistência de Constituição CD 10; se falhar, sofre 1d4 de dano de veneno. Depois de aplicado, dura 1 minuto antes de secar.",
    1006: "De pano ou couro, leva até 20 balas de funda ou 50 agulhas de zarabatana, entre outras coisas. A versão com divisórias para componentes de magia é a bolsa de componentes, item à parte.",
    1007: "Leva até 20 flechas.",
    1008: "Serve para derrubar portas: você recebe +4 no teste de Força. Outro personagem pode ajudar, o que lhe dá vantagem no teste.",
    1009: "Comida seca para viagens longas: carne-seca, frutas secas, biscoito duro e castanhas.",
    1012: "Tem 2 PV e pode ser arrebentada com um teste de Força CD 17.",
    1013: "Tem 2 PV e pode ser arrebentada com um teste de Força CD 17.",
    1015: "Balança pequena com pratos e pesos de até 2 lb (0,9 kg). Mede o peso exato de objetos pequenos, como metais preciosos e mercadorias, para ajudar a saber quanto valem.",
    1020: "Faca pequena. Costuma vir no pacote de estudioso.",
    1024: "Objetos vistos por ela aparecem com o dobro do tamanho.",
    1025: "Barbante de 10 pés (3 m). Costuma vir no pacote de assaltante.",
    1026: "Abrigo de lona simples e portátil, para duas pessoas.",
    1027: "Traz pederneira, aço e material inflamável. Acender uma tocha, ou outra coisa com bastante combustível exposto, leva uma ação. Acender qualquer outro fogo leva 1 minuto.",
    1028: "Queima por 1 hora: luz plena num raio de 20 pés (6 m) e penumbra por mais 20 pés (6 m). Se você acertar um ataque corpo a corpo com ela acesa, causa 1 de dano de fogo.",
    1029: "Roupa religiosa. Costuma vir no pacote de sacerdote.",
    1069: "Instrumentos para navegar no mar. Com proficiência, você traça a rota de um navio, segue cartas náuticas e soma o bônus de proficiência aos testes de atributo para não se perder no mar.",
    1097: "É exigida para montar qualquer animal aquático ou voador.",
    1098: "Firma o cavaleiro durante a batalha: dá vantagem nos testes para continuar montado.",
    1106: RIO, 1108: RIO,
}
TEXTOS |= dict.fromkeys((934, 969, 1010), SAGRADO) | dict.fromkeys(range(936, 941), ARCANO)
TEXTOS |= dict.fromkeys(range(965, 969), DRUIDICO) | dict.fromkeys(range(1040, 1057), ARTESAO)
TEXTOS |= dict.fromkeys((1057, 1058), JOGO) | dict.fromkeys(range(1059, 1069), MUSICA)
TEXTOS |= dict.fromkeys(range(1080, 1092), BARDA)
CHAVES = {874: ["clava"], 1031: ["cantil"], 1002: ["pitão de escalada"], 1108: ["bote"], 1037: ["pacote de explorador"], 1035: ["pacote de explorador de masmorras"],
          881: ["cajado", "bastão"], 908: ["balestra pesada"], 1027: ["isqueiro", "pederneira"], 899: ["florete"],
          888: ["machado de guerra"], 972: ["gancho de escalada"], 920: ["armadura de malha"], 1015: ["balança"]}


pagina = next(e for e in json.loads((AQUI.parent / "pacotes/05_origem_equipamento.json").read_text("utf-8"))
              if e["nome"].startswith("Pacotes de equipamento"))
PACOTES = dict(re.findall(r"\((\w+)'s\), \d+ po:\*\* (.+)", pagina["texto"]))


def br(n):
    n = float(n)
    return f"{n:,.0f}".replace(",", ".") if n == int(n) else f"{n:.2f}".rstrip("0").replace(".", ",")


def peso(lb):
    return f"{br(lb)} lb ({br(round(float(lb) * .45, 2 if float(lb) < 1 else 1))} kg)"


def metros(pes):
    return br(pes * .3)


def traduzir(e):
    cab, _, corpo = e["texto"].partition("\n\n")
    i, linhas = e["id"], []
    for linha in cab.split("\n"):
        rotulo, valor = re.fullmatch(r"\*\*(.+?):\*\* (.*)", linha).groups()
        if rotulo == "Categoria":
            valor = CATEGORIAS.get(valor) or ("Arma simples" if i <= 887 else "Arma marcial")
        elif rotulo == "Custo":
            n, moeda = valor.split()
            valor = f"{br(n)} {dict(cp='pc', sp='pp', ep='pe', gp='po', pp='pl')[moeda]}"
            if n == "0":
                valor += " (sem preço próprio)"
            if i == 1023:
                valor = "1 po por 10 cravos"
            if i == 952:
                valor = "1 po por saco com 20 (5 pc cada)"
            if i == 1088:
                valor = "120 po (4 × 30 po; a base de dados do SRD traz 12 po, por engano)"
        elif rotulo == "Peso":
            valor = peso(valor.split()[0])
            if i == 1097:
                valor = f"{peso(40)}; a base de dados do SRD traz 50 lb, por engano"
        elif rotulo == "Dano":
            dado, tipo = valor.split()
            valor = f"{dado} de {DANOS[tipo]}"
        elif rotulo == "Propriedades":
            valor = ", ".join(PROPS[p] for p in valor.split(", ") if p != "Monk")
            if not valor:
                continue
        linhas.append(f"**{rotulo}:** {valor}")
    if i in DISTANCIA:
        n, l = DISTANCIA[i]
        linhas.append(f"**Distância:** {n}/{l} pés ({metros(n)}/{metros(l)} m)")
    if bool(corpo) != (i in TEXTOS):
        raise SystemExit(f"{i} {e['nome']}: descrição sobrando ou faltando")
    texto = "\n".join(linhas) + (f"\n\n{TEXTOS[i]}" if corpo else "")
    if e["nome"].endswith("'s Pack"):
        texto += f"\n\n**Conteúdo:** {PACOTES[e['nome'][:-7]]}"
    ingles = re.sub(r"^(.+), (.+)$", r"\2 \1", e["nome"]) if "(" not in e["nome"] else re.sub(r" \(.*", "", e["nome"])
    return {"id": i, "nome": f"{NOMES[str(i)]} ({e['nome']})", "tipo": "Equipamento", "texto": texto,
            "chaves": list(dict.fromkeys([ingles.lower(), *CHAVES.get(i, [])]))}


lote = json.loads((AQUI / "lotes/equipamento.json").read_text("utf-8"))
(AQUI / "prontos/equipamento.json").write_text(json.dumps([traduzir(e) for e in lote], ensure_ascii=False, indent=1) + "\n", "utf-8")
