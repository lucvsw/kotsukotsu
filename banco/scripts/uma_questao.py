"""Adapta ao app o texto que foi escrito para o caderno de prova.

No caderno, um texto-base serve a várias questões ("O texto a seguir refere-se às duas próximas questões",
"Texto para os itens de 1 a 10", "julgue os itens a seguir"). No app, cada tela é uma questão só. O app_data.py
passa o texto-base e o enunciado por adapta(): apaga os avisos que apontam para outras questões e põe no singular
o comando do Cebraspe. O banco não muda (o extrator usa esses avisos para saber a que questões o texto pertence).
"""
import re

_I = re.I
APAGAR = [
    # instrução geral do caderno Cebraspe, antes do primeiro comando
    re.compile(r'De acordo com o comando a que cada um dos itens a seguir se refira,.*?(?:prova objetiva|folha de respostas)\.\s*', _I | re.S),
    # "Atenção: O texto a seguir refere-se às duas próximas questões." / "A charge a seguir refere-se às questões 3 e 4."
    re.compile(r'(?:Aten[çc][ãa]o\s*:\s*)?(?:(?:[oa]s?)\s+)?(?:texto|textos|charge|tira|tirinha|dados|fragmento|trecho|gr[áa]fico|tabela|quadro|figura|informa[çc][õo]es)'
               r'(?:\s+(?:a seguir|abaixo|acima))?\s+(?:se\s+)?refere[m]?(?:-se)?\s+(?:a|à|às|aos?)\s+(?:\S+\s+){0,2}?quest(?:ão|ões)'
               r'(?:\s+(?:de\s+)?\d+(?:\s*(?:a|e|,)\s*\d+)*)?\s*[.:]?\s*', _I),
    # "Texto para os itens de 1 a 10" / "Texto para as questões de 3 a 5"
    re.compile(r'Texto para (?:os itens|as quest[õo]es|a quest[ãa]o)(?: de)? \d+(?:\s*(?:a|e|,)\s*\d+)*\s*[.:]?\s*', _I),
    # "A partir do fragmento a seguir, responda às questões 1 a 3."
    re.compile(r'(?:A partir|Com base)\s+d[oa]s?\s+(?:texto|fragmento|trecho)s?\s+(?:a seguir|abaixo|acima),?\s+respond[ae]\s+(?:à|a)s?\s+quest[õo]es(?:\s+(?:de\s+)?\d+(?:\s*(?:a|e|,)\s*\d+)*)?\s*[.:]?\s*', _I),
    # inglês: "READ TEXT I AND ANSWER NEXT SEVEN QUESTIONS." / "Text for items from 45 to 50"
    re.compile(r'READ TEXT \w+ AND ANSWER (?:THE )?NEXT \w+ QUESTIONS\.?\s*', _I),
    re.compile(r'Text for (?:the )?(?:items|questions)[^.\n]*?\d+\s*(?:to|and)\s*\d+\.?\s*', _I),
]
TROCAR = [
    # "Leia o texto a seguir para responder às questões de 1 a 5." -> "Leia o texto a seguir."
    (re.compile(r'(Leia (?:com aten[çc][ãa]o )?o texto (?:a seguir|abaixo))(?:,)?\s+(?:para responder|e responda)[^.\n]*?quest[^.\n]*\.', _I), r'\1.'),
    (re.compile(r'\bjulgue os itens de \d+ a \d+', _I), 'julgue o item a seguir'),
    (re.compile(r'\bjulgue os (seguintes|pr[óo]ximos) itens', _I), lambda m: f"julgue o {'seguinte' if m.group(1).lower().startswith('s') else 'próximo'} item"),
    (re.compile(r'\bjulgue os itens (a seguir|seguintes|subsequentes|que se seguem|abaixo)', _I),
     lambda m: 'julgue o item ' + {'a seguir': 'a seguir', 'seguintes': 'seguinte', 'subsequentes': 'subsequente',
                                   'que se seguem': 'que se segue', 'abaixo': 'abaixo'}[m.group(1).lower()]),
    (re.compile(r'\bCada um dos itens (a seguir|seguintes|subsequentes) apresenta', _I), 'O item a seguir apresenta'),
    (re.compile(r'\bCada um dos itens (a seguir|seguintes|subsequentes) cont[ée]m', _I), 'O item a seguir contém'),
    (re.compile(r'\bnos itens (a seguir|seguintes|subsequentes)\b', _I), 'no item a seguir'),
]
# concordância do que vem logo depois do comando no singular: "julgue o item seguinte, relativos a" -> "relativo a"
CONC = re.compile(r'(julgue o (?:pr[óo]ximo |seguinte )?item[^,.\n]{0,25},\s*)(relativos|referentes|concernentes|pertinentes|atinentes|alusivos)\b', _I)
SING = {'relativos': 'relativo', 'referentes': 'referente', 'concernentes': 'concernente', 'pertinentes': 'pertinente',
        'atinentes': 'atinente', 'alusivos': 'alusivo'}


def adapta(t):
    if not t:
        return t
    o = t
    for r in APAGAR:
        t = r.sub('', t)
    for r, s in TROCAR:
        t = r.sub(s, t)
    t = CONC.sub(lambda m: m.group(1) + SING[m.group(2).lower()], t)
    t = re.sub(r'<([ubi])>\s*</\1>', '', t)
    t = re.sub(r'(\n\n)+', '\n\n', t).strip()
    if t != o.strip() and t[:1].islower() and not o.strip()[:1].islower():
        t = t[0].upper() + t[1:]  # o que sobrou depois do aviso apagado começa o texto
    return t if t else o
