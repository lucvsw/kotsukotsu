import json
exec(open(__file__.replace('paletas.py','cores.py')).read().split('pal={')[0])
def darken_until(h, bg, target):
    L,C,H = lch(h)
    while cr(h,bg) < target and L > 0.05: L -= 0.005; h = fromlch(L,C,H)
    return h
def soft(acc, paper):  # recipiente claro do destaque, mesmo matiz
    L,C,H = lch(acc); Lp = lch(paper)[0]; return fromlch(min(0.95, Lp-0.01), max(0.02, C*0.30), H)
P = [
 ("Flexoki · azul","Ink-on-paper de Steph Ango, feito em Oklab para leitura e escrita", dict(paper="#FFFCF0", surface="#FFFFFF", line="#E6E4D9", edge="#CECDC3", muted="#6F6E69", ink="#100F0F", accent="#205EA6")),
 ("Flexoki · ciano","A mesma base de papel, com o ciano 600 como tinta", dict(paper="#FFFCF0", surface="#FFFFFF", line="#E6E4D9", edge="#CECDC3", muted="#6F6E69", ink="#100F0F", accent="#24837B")),
 ("Financial Times · claret","O rosa-salmão do jornal (paper #FFF1E5) com o claret da marca", dict(paper="#FFF1E5", surface="#FFF8F1", line="#F2DFCE", edge="#CCC1B7", muted="#66605C", ink="#33302E", accent="#990F3D")),
 ("Financial Times · oxford","O mesmo papel do FT com o azul oxford", dict(paper="#FFF1E5", surface="#FFF8F1", line="#F2DFCE", edge="#CCC1B7", muted="#66605C", ink="#33302E", accent="#0F5499")),
 ("Solarized Light","Ethan Schoonover, construído em CIELAB com diferenças simétricas de luminosidade", dict(paper="#FDF6E3", surface="#FFFBF0", line="#EEE8D5", edge="#93A1A1", muted="#586E75", ink="#073642", accent="#268BD2")),
 ("Gruvbox Light","Tons retrô de terra, quentes e com bastante contraste", dict(paper="#FBF1C7", surface="#FDF7DD", line="#EBDBB2", edge="#BDAE93", muted="#7C6F64", ink="#3C3836", accent="#076678")),
 ("Rosé Pine Dawn","Rosé suave e pinho, um dos temas claros mais queridos", dict(paper="#FAF4ED", surface="#FFFAF3", line="#F2E9E1", edge="#DFDAD9", muted="#797593", ink="#575279", accent="#286983")),
 ("Kindle sépia","O modo sépia do Kindle: papel #FBF0D9 e texto marrom #5F4B32", dict(paper="#FBF0D9", surface="#FFF8EA", line="#EADCC0", edge="#CDBB98", muted="#7A6650", ink="#5F4B32", accent="#8A4B2A")),
 ("Washi e índigo","Cores tradicionais japonesas: kinari (papel cru), sumi (tinta) e ai (índigo)", dict(paper="#F7F3EA", surface="#FBFAF5", line="#E7E0D2", edge="#C9C1B1", muted="#6B665E", ink="#2B2B2B", accent="#165E83")),
 ("Washi e shu","O mesmo papel, com o vermelhão shu dos selos japoneses", dict(paper="#F7F3EA", surface="#FBFAF5", line="#E7E0D2", edge="#C9C1B1", muted="#6B665E", ink="#2B2B2B", accent="#B5451B")),
 ("Verde biblioteca","Papel marfim e o verde das luminárias de biblioteca", dict(paper="#F3F1E7", surface="#FAF9F3", line="#E2DFD1", edge="#C5C1B0", muted="#64625A", ink="#24261F", accent="#2F5D50")),
 ("Caderno pautado","Papel creme de caderno e caneta azul", dict(paper="#F4EEDC", surface="#FBF7EC", line="#E4DCC5", edge="#C9BE9F", muted="#6A6352", ink="#22252B", accent="#1F3A8A")),
 ("Notion quente","Branco com cinza quente: o padrão neutro de apps de escrita", dict(paper="#F7F6F3", surface="#FFFFFF", line="#E9E8E4", edge="#D3D1CB", muted="#787774", ink="#37352F", accent="#2E6BC6")),
 ("Catppuccin Latte","Uma opção fria: cinza-azulado claro com malva", dict(paper="#EFF1F5", surface="#FFFFFF", line="#DCE0E8", edge="#BCC0CC", muted="#6C6F85", ink="#4C4F69", accent="#8839EF")),
 ("Jornal econômico","Papel quase branco, preto de jornal e o vermelho editorial", dict(paper="#F6F4EF", surface="#FFFFFF", line="#E4E0D6", edge="#C9C3B6", muted="#5E5A52", ink="#121212", accent="#B0141E")),
]
out=[]
for nome, desc, t in P:
    t=dict(t); ajustes=[]
    for k,alvo in (("muted",4.5),("ink",7)):
        if cr(t[k],t["paper"])<alvo: t[k]=darken_until(t[k],t["paper"],alvo); ajustes.append(k)
    btn = t["accent"]
    if cr("#ffffff",btn)<4.5: btn=darken_until(btn,"#ffffff",4.5); ajustes.append("botão")
    t["btn"]=btn; t["soft"]=soft(t["accent"],t["paper"])
    t["acctext"]= t["accent"] if cr(t["accent"],t["paper"])>=4.5 else darken_until(t["accent"],t["paper"],4.5)
    m=dict(ink=round(cr(t["ink"],t["paper"]),1), muted=round(cr(t["muted"],t["paper"]),1), acc=round(cr(t["acctext"],t["paper"]),1), btn=round(cr("#ffffff",btn),1))
    out.append(dict(nome=nome,desc=desc,t=t,m=m,aj=ajustes))
    print(f'{nome:26s} ink {m["ink"]:5} muted {m["muted"]:4} acc {m["acc"]:4} btn {m["btn"]:4}  ajustes={ajustes}')
json.dump(out,open('paletas.json','w'),ensure_ascii=False)
