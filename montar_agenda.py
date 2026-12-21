"""Gera agenda.json e a pasta midia/ (JPEG) a partir da pasta Devisign-Instagram.
Uso: python3 montar_agenda.py /caminho/para/Devisign-Instagram
"""
import json, os, re, sys, glob, shutil
from PIL import Image

SRC = sys.argv[1] if len(sys.argv) > 1 else "../Devisign-Instagram"
AQUI = os.path.dirname(os.path.abspath(__file__))
MIDIA = os.path.join(AQUI, "midia")

def bloco(txt, titulo):
    m = re.search(r"--- " + re.escape(titulo) + r"[^\n]*---\n(.*?)(?=\n--- |\n== |\Z)", txt, re.S)
    return m.group(1).strip() if m else ""

def jpg(png, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im = Image.open(png).convert("RGB")
    im.save(destino, "JPEG", quality=92, optimize=True, progressive=False)
    return os.path.relpath(destino, AQUI)

def hora(h):
    m = re.match(r"(\d{1,2})[h:](\d{2})", h)
    return f"{int(m.group(1)):02d}:{m.group(2)}"

itens = []
shutil.rmtree(MIDIA, ignore_errors=True)
for pasta in sorted(glob.glob(os.path.join(SRC, "posts", "[1-9]_*", "[0-9][0-9]_*"))):
    nome = os.path.basename(pasta)
    m = re.match(r"(\d+)_(\d{4}-\d{2}-\d{2})_", nome)
    if not m:
        continue
    num, data = m.group(1), m.group(2)
    txt = open(os.path.join(pasta, "3_LEGENDA-E-STORIES.txt"), encoding="utf-8").read()
    titulo = txt.splitlines()[0].strip()
    hp = re.search(r"Horário sugerido:\s*(\S+)", txt)
    legenda = bloco(txt, "LEGENDA")
    imgs = sorted(glob.glob(os.path.join(pasta, "1_POST", "*.png")))
    if any("PRECISA" in os.path.basename(i) for i in imgs):
        print("pulado (precisa de foto):", nome); continue
    arqs = [jpg(i, os.path.join(MIDIA, f"{num}_{data}", f"post-{k:02d}.jpg")) for k, i in enumerate(imgs, 1)]
    itens.append(dict(id=f"{num}-post", tipo="carrossel" if len(arqs) > 1 else "imagem", quando=f"{data}T{hora(hp.group(1) if hp else '12:00')}",
                      titulo=titulo, legenda=legenda, imagens=arqs, pasta=nome))
    # stories que podem ser agendados (sem figurinha interativa)
    for st in sorted(glob.glob(os.path.join(pasta, "2_STORIES", "*.png"))):
        b = os.path.basename(st)
        sm = re.match(r"story-(\d+)_(\d{1,2}h\d{2})_(.+)\.png$", b)
        if not sm or "PRECISA" in b or not (sm.group(3) == "novo" or sm.group(3).startswith("lembrete")):
            continue
        arq = jpg(st, os.path.join(MIDIA, f"{num}_{data}", f"story-{sm.group(1)}.jpg"))
        itens.append(dict(id=f"{num}-story-{sm.group(1)}", tipo="story", quando=f"{data}T{hora(sm.group(2))}",
                          titulo=f"Story {sm.group(1)} — {titulo}", imagens=[arq], pasta=nome))

itens.sort(key=lambda x: (x["quando"], x["id"]))
json.dump(dict(fuso="America/Sao_Paulo", itens=itens), open(os.path.join(AQUI, "agenda.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len([i for i in itens if i["tipo"] != "story"]), "posts e", len([i for i in itens if i["tipo"] == "story"]), "stories na agenda")
