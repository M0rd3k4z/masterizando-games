"""Tira da Adwaita Sans, que guarda todas as grossuras num arquivo só, um arquivo para cada grossura que o computador usa.

O Windows não entende bem o arquivo único: desenha quase tudo na letra mais fina. O Android continua com ele.
Só para quem mexe no projeto. Precisa do programa fonttools. Uso: python3 empacotar/gerar_letras.py
"""
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

PASTA = Path(__file__).resolve().parent.parent / "fontes"
FAMILIA = "Adwaita Sans MG"      # nome próprio, para não se misturar com uma Adwaita Sans já instalada no computador
GROSSURAS = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600}

if __name__ == "__main__":
    (PASTA / "computador").mkdir(exist_ok=True)
    for nome, peso in GROSSURAS.items():
        letra = instantiateVariableFont(TTFont(PASTA / "AdwaitaSans-Regular.ttf", recalcTimestamp=False), {"wght": peso, "opsz": 14})
        letra["OS/2"].usWeightClass = peso
        letra["OS/2"].fsSelection = letra["OS/2"].fsSelection & ~0b1100001 | (0b1000000 if nome == "Regular" else 0)
        letra["head"].macStyle = 0
        nomes = letra["name"]
        for numero in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
            nomes.removeNames(nameID=numero)
        comum = nome == "Regular"
        for numero, texto in {1: FAMILIA if comum else f"{FAMILIA} {nome}", 2: "Regular", 3: f"AdwaitaSansMG-{nome}", 4: f"{FAMILIA} {nome}",
                              6: f"AdwaitaSansMG-{nome}", 16: FAMILIA, 17: nome}.items():
            nomes.setName(texto, numero, 3, 1, 0x409)
        destino = PASTA / "computador" / f"AdwaitaSans-{nome}.ttf"
        letra.save(destino)
        print(destino.name, destino.stat().st_size)
