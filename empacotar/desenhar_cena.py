"""Desenha as imagens das duas caras do Masterizando Games em recursos/caras (só para quem mexe no projeto).

Uso: python empacotar/desenhar_cena.py
Tudo é feito ponto a ponto, sem nenhuma imagem de fora. No retrô cada ponto vira 4 x 4 na tela.
"""
from pathlib import Path

from PySide6.QtGui import QColor, QImage

PASTA = Path(__file__).resolve().parent.parent / "recursos" / "caras"
TRAMA = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
LARGURA, ALTURA, LAJE = 960, 104, 86


class Sorte:
    """Números sorteados sempre na mesma ordem, para a cidade sair igual toda vez."""
    def __init__(self, semente):
        self.n = semente

    def __call__(self):
        self.n = self.n * 16807 % 2147483647
        return self.n / 2147483647

    def entre(self, a, b):
        return a + int(self() * (b - a + 1))


def folha(largura, altura):
    imagem = QImage(largura, altura, QImage.Format.Format_ARGB32)
    imagem.fill(0)
    return imagem


def caixa(im, x, y, w, h, cor):
    cor = QColor(cor)
    for py in range(max(0, y), min(im.height(), y + h)):
        for px in range(max(0, x), min(im.width(), x + w)):
            im.setPixelColor(px, py, cor)


def carimbo(im, x0, y0, linhas, cores):
    for y, linha in enumerate(linhas):
        for x, letra in enumerate(linha):
            if letra in cores:
                im.setPixelColor(x0 + x, y0 + y, QColor(cores[letra]))


HORAS = {
    "tarde": {"ceu": ["#1a1030", "#2a1440", "#43194f", "#6a2058", "#97305a", "#c94a56", "#ee7350", "#ffa85c"],
              "estrelas": 90, "longe": ("#7d2a57", "#a33c5b"), "meio": ("#4a1d4d", "#6a2b5c"), "perto": ("#2b1438", "#46214f"),
              "janelas": .3, "nuvens": ("#97305a", "#ee7350"), "laje": ("#1f1230", "#6a2b5c", "#38204a", "#2a1840")},
    "noite": {"ceu": ["#0d0a1c", "#120d26", "#1a1133", "#24163f", "#2f1b4a", "#3d2154", "#50275c", "#653061"],
              "estrelas": 260, "longe": ("#2d1a45", "#3d2456"), "meio": ("#211436", "#322048"), "perto": ("#160d26", "#271738"),
              "janelas": .46, "nuvens": ("#2f1b4a", "#3d2154"), "laje": ("#150c22", "#3d2456", "#241536", "#1b1029")},
}


def fundo(hora, so_predios=False):
    """O céu com a cidade; com so_predios, a mesma cidade sem o céu, para passar na frente do sol."""
    c, sorte = HORAS[hora], Sorte(7)
    im = folha(LARGURA, ALTURA)
    ceu = [QColor(x) for x in c["ceu"]]
    for y in range(LAJE):
        v = min(6.99, y / LAJE * 7.4)
        i = int(v)
        for x in range(LARGURA):
            sobe = (v - i - .55) * 2.2 * 16 > TRAMA[y % 4 * 4 + x % 4]
            im.setPixelColor(x, y, ceu[i + 1 if sobe else i])
    for i in range(c["estrelas"]):
        caixa(im, sorte.entre(0, LARGURA - 1), sorte.entre(0, 44), 1, 1, "#ffeed6" if i % 4 == 0 else "#a878a8")
    for _ in range(9):
        x, y, w = sorte.entre(0, LARGURA - 60), sorte.entre(14, 52), sorte.entre(24, 54)
        caixa(im, x, y, w, 2, c["nuvens"][y > 38])
        caixa(im, x + sorte.entre(-8, 14), y + 2, w - sorte.entre(-6, 14), 2, c["nuvens"][y > 38])

    if so_predios:
        im = folha(LARGURA, ALTURA)

    def predios(base, cores, chance, baixo, alto):
        x = -4
        while x < LARGURA:
            w, h = sorte.entre(12, 26), sorte.entre(baixo, alto)
            y = base - h
            caixa(im, x, y, w, h + 30, cores[0])
            caixa(im, x, y, 1, h, cores[1])
            caixa(im, x, y, w, 1, cores[1])
            if sorte() > .5:
                caixa(im, x + sorte.entre(3, w - 4), y - sorte.entre(4, 9), 1, 9, cores[0])
            if sorte() > .6:
                caixa(im, x + 3, y - 3, sorte.entre(4, 7), 3, cores[0])
            if chance:
                for a in range(y + 4, base + 14, 4):
                    for b in range(x + 3, x + w - 3, 4):
                        if sorte() < chance:
                            caixa(im, b, a, 2, 2, ["#ffc857", "#ff8f5a", "#6ff0b5"][sorte.entre(0, 9) // 4])
            x += w + sorte.entre(-1, 3)
    predios(LAJE - 4, c["longe"], 0, 18, 40)
    predios(LAJE, c["meio"], c["janelas"] * .7, 12, 36)
    predios(LAJE + 4, c["perto"], c["janelas"], 4, 26)
    laje, luz, borda, risco = c["laje"]
    caixa(im, 0, LAJE, LARGURA, ALTURA - LAJE, laje)
    caixa(im, 0, LAJE, LARGURA, 1, luz)
    caixa(im, 0, LAJE + 1, LARGURA, 2, borda)
    caixa(im, 0, LAJE + 11, LARGURA, 1, risco)
    for x in range(0, LARGURA, 22):
        caixa(im, x, LAJE + 3, 1, 8, risco)
        caixa(im, x + 11, LAJE + 12, 1, 8, risco)
    return im


def sol(lua=False):
    im = folha(43, 43)
    for y in range(-21, 22):
        for x in range(-21, 22):
            if x * x + y * y <= 441:
                if lua:
                    cratera = any((x - a) ** 2 + (y - b) ** 2 <= r for a, b, r in ((-7, -5, 16), (6, 4, 26), (-3, 11, 7), (9, -9, 6)))
                    cor = "#c9b8d8" if cratera else "#ece2f0"
                else:
                    cor = "#ffb765" if y > 4 and (x + y) % 2 else "#ffd98f"
                im.setPixelColor(21 + x, 21 + y, QColor(cor))
    return im


JOGADOR = [
    "..........oooooooo............", "........oohhhhhhhhoo..........", ".......ohhhhhhhhhhhho.........",
    "......ohhhhHHHHhhhhhho........", "......ohhhHhhhhhhhhhho........", "......ohccchhhhhsshhho........",
    ".....occcccohhssssssho........", ".....ocCCccohsssswkso.........", ".....ocCCccossssswkso.........",
    ".....occcccossssssssoo........", "......occcoosssssssso.........", ".......ooo.osssssddo..........",
    "...........oodddddo...........", ".........oogggggggo...........", "........ogGgggggggggo.........",
    ".......ogGgggggggggggo........", ".......ogGggggogggggggoooo....", ".......ogGgggggoogggggggssob..",
    "..rrr..ogGggggggggoogggsssobbo", ".rRRrrrogGgggggggggggoooobbbbo", "rRRrrrrrogggggggggggooo..obbo.",
    "rRrrrrrrroggggggggojjjjjoo.o..", "rRrrrrrrrrojjjjjjjjjjjjjjjoo..", "rrrrrrrrrrojjjjjjjjjjjjjjjjjo.",
    "rrrrrrrrrrrojjjjjjjjooojjjjjo.", "rrrrrrrrrrrroooooooor..ojjjjo.", ".rrrrrrrrrrrrrrrrrrrr..ojjjo..",
    ".qrrrrrrrrrrrrrrrrrrq..ojjjoo.", "..qqrrrrrrrrrrrrrrqq..owwwwwwo", "....qqqqqqqqqqqqqq....oooooooo"]
CORES_JOGADOR = {"o": "#1a1024", "h": "#5b2a3c", "H": "#8a4350", "c": "#ffc857", "C": "#fff0b8", "s": "#f0b088", "d": "#c97f68",
                 "w": "#ffeed6", "k": "#1a1024", "g": "#3fb98a", "G": "#6ff0b5", "b": "#ffeed6", "j": "#5a5a9a", "r": "#d94a48",
                 "R": "#ff8066", "q": "#8e2b42"}
GATO = {
    "acordado": ["k.....k......", "kk...kk......", "kkkkkkk......", "kykkkyk......", "kkkpkkk......", ".kkkkk....kk.",
                 "kkkkkkk....kk", "kkkkkkkk....k", "kkkkkkkkk..kk", "kkkkkkkkkkkk."],
    "dormindo": [".............", ".............", ".............", ".............", ".............", "k..k.........",
                 "kkkk.kkkkk...", "kGGkkkkkkkkk.", "kkkkkkkkkkkkk", ".kkkkkkkkkkkk"],
}


def tv():
    """TV antiga com a tela vazada: a capa do jogo aparece por trás do vidro (43 x 35 pontos a partir de 5, 19)."""
    im = folha(60, 64)
    y0 = 13
    for i in range(13):
        caixa(im, 28 - i, y0 - i, 1, 1, "#120a1a")
        caixa(im, 31 + i, y0 - i, 1, 1, "#120a1a")
    caixa(im, 8, y0 + 46, 6, 4, "#120a1a")
    caixa(im, 46, y0 + 46, 6, 4, "#120a1a")
    caixa(im, 0, y0, 60, 47, "#120a1a")
    caixa(im, 1, y0 + 1, 58, 45, "#6b4a63")
    caixa(im, 1, y0 + 1, 58, 2, "#957088")
    caixa(im, 1, y0 + 43, 58, 3, "#4a2f49")
    caixa(im, 4, y0 + 5, 45, 37, "#120a1a")
    for y in range(35):
        for x in range(43):
            canto = x in (0, 42) and y in (0, 34)
            im.setPixelColor(5 + x, y0 + 6 + y, QColor("#120a1a") if canto else QColor(0, 0, 0, 0))
    caixa(im, 7, y0 + 8, 7, 1, "#ffeed6")
    caixa(im, 7, y0 + 9, 1, 4, "#ffeed6")
    for y, cor in ((7, "#ffc857"), (15, "#c98bb0")):
        caixa(im, 52, y0 + y, 5, 5, "#2b1438")
        caixa(im, 53, y0 + y + 1, 2, 2, cor)
    for i in range(5):
        caixa(im, 52, y0 + 25 + i * 2, 5, 1, "#2b1438")
    caixa(im, 53, y0 + 38, 2, 2, "#6ff0b5")
    return im


def console():
    im = folha(17, 5)
    caixa(im, 0, 0, 17, 5, "#120a1a")
    caixa(im, 1, 0, 15, 3, "#d9c3cf")
    caixa(im, 1, 3, 15, 1, "#957088")
    caixa(im, 3, 1, 4, 1, "#6b4a63")
    caixa(im, 13, 1, 1, 1, "#ff6b4a")
    return im


def brilho():
    """A luz da TV no chão."""
    im = folha(126, 16)
    for y in range(16):
        for x in range(126):
            d = abs(x - 63) / 62 + y / 18
            if d < 1 and d * 16 < 16 - TRAMA[y % 4 * 4 + x % 4]:
                im.setPixelColor(x, y, QColor("#8f3a4a"))
    return im


def cidade():
    """Prédios do futurista, com o céu transparente."""
    im, sorte = folha(1600, 420), Sorte(11)
    for base, cor, chance in ((60, "#2c111c", .10), (150, "#1f0d15", .15), (250, "#140a10", .11)):
        x = -20
        while x < 1600:
            w, y = 50 + int(sorte() * 90), base + int(sorte() * 150) - 50
            caixa(im, x, y, w, 420, cor)
            for a in range(y + 12, 420, 13):
                for b in range(x + 8, x + w - 8, 11):
                    if sorte() < chance:
                        caixa(im, b, a, 6, 3, ("#7a7312", "#7d2036", "#1f6f6b")[sorte.entre(0, 2)])
            x += w + int(sorte() * 14)
    return im


def linhas():
    im = folha(4, 4)
    caixa(im, 0, 3, 4, 1, "#000000")
    return im


if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    imagens = {"retro-tarde": fundo("tarde"), "retro-tarde-predios": fundo("tarde", True),
               "retro-noite": fundo("noite"), "retro-sol": sol(), "retro-lua": sol(True),
               "retro-tv": tv(), "retro-console": console(), "retro-brilho": brilho(), "futurista-cidade": cidade(),
               "futurista-linhas": linhas()}
    jogador = folha(30, len(JOGADOR))
    carimbo(jogador, 0, 0, JOGADOR, CORES_JOGADOR)
    imagens["retro-jogador"] = jogador
    for nome, linhas_do_gato in GATO.items():
        gato = folha(13, 10)
        carimbo(gato, 0, 0, linhas_do_gato, {"k": "#120a1a", "y": "#ffc857", "p": "#ff8f9a", "G": "#3d2456"})
        imagens[f"retro-gato-{nome}"] = gato
    for nome, imagem in imagens.items():
        imagem.save(str(PASTA / f"{nome}.png"), "PNG", 0)
        print(nome, imagem.width(), imagem.height(), (PASTA / f"{nome}.png").stat().st_size)
