"""Recorta do PDF a imagem das questões com fórmula ilegível ou figura e grava em data/img/.
Uso: python3 -I scripts/render_imagens.py [--todas]"""
import json, os, re, sqlite3, sys
import fitz
con = sqlite3.connect('data/questoes.db')
os.makedirs('data/img', exist_ok=True)
todas = '--todas' in sys.argv
q = "select id, fonte_pdf, regioes, flags, enunciado, contexto from questoes"
if not todas:
    q += " where flags like '%formula_ilegivel%' or flags like '%pode_ter_imagem%'"
docs, n = {}, 0
for qid, pdf, regs, flags, enun, ctx in con.execute(q).fetchall():
    regs = json.loads(regs or '[]')
    if not regs:
        continue
    doc = docs.get(pdf) or docs.setdefault(pdf, fitz.open(pdf))
    files = []
    for k, (pg, x0, y0, x1, y1) in enumerate(regs):
        page = doc[pg - 1]
        # sobe o recorte para incluir imagens/desenhos logo acima (figura, tirinha, gráfico)
        figs = [fitz.Rect(r) for r in [i['bbox'] for i in page.get_image_info()]] + [d['rect'] for d in page.get_drawings() if d['rect'].height > 15 and d['rect'].width > 40]
        for _ in range(3):
            for fr in figs:
                if fr.x1 > x0 + 5 and fr.x0 < x1 - 5 and fr.y1 <= y0 + 5 and fr.y1 >= y0 - 40 and fr.y0 < y0 and fr.height > 20:
                    y0 = max(page.rect.height * 0.04, fr.y0 - 4)
        # desce o recorte até figura que começa logo abaixo do texto ("na planilha a seguir");
        # só figuras altas, para não pegar fios e caixas de separação entre questões
        # (só quando o item anuncia a figura depois dele; senão a figura de baixo é dos itens seguintes)
        frente = r'\b(a seguir|abaixo|seguinte)\b'
        if (k == len(regs) - 1 and re.search(frente, enun or '', re.I)) or (k < len(regs) - 1 and re.search(frente, (ctx or '')[-200:], re.I)):
            for _ in range(3):
                for fr in figs:
                    if fr.x1 > x0 + 5 and fr.x0 < x1 - 5 and y1 - 5 <= fr.y0 <= y1 + 40 and fr.height > 30 and fr.y1 > y1:
                        y1 = min(page.rect.height * 0.96, fr.y1 + 4)
        # figura mais larga que a coluna (ex.: janela do Word que ocupa a página toda): alarga o recorte
        for fr in figs:
            if fr.x1 > x0 + 5 and fr.x0 < x1 - 5 and fr.y0 < y1 - 5 and fr.y1 > y0 + 5 and fr.height > 30:
                x0, x1 = min(x0, fr.x0 - 2), max(x1, fr.x1 + 2)
                if k == len(regs) - 1:  # figura ao lado do texto que desce além dele
                    y1 = max(y1, min(page.rect.height * 0.96, fr.y1 + 4))
        clip = fitz.Rect(x0, max(0, y0), x1, min(page.rect.height, y1)) & page.rect
        if clip.height < 8:
            continue
        fn = 'data/img/' + re.sub(r'[^A-Za-z0-9_.-]', '_', qid) + f'-{k}.png'
        page.get_pixmap(clip=clip, matrix=fitz.Matrix(2, 2)).save(fn)
        files.append(fn)
    con.execute('update questoes set imagens=? where id=?', (json.dumps(files), qid))
    n += 1
con.commit()
print(n, 'questões com imagem recortada')
