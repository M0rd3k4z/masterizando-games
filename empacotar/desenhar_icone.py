"""Desenha o ícone do Masterizando Games: um M retrô e um G futurista (só para quem mexe no projeto).

Uso: python empacotar/desenhar_icone.py
O desenho é feito numa grade de 32 x 32 e gravado em recursos/icon.svg, recursos/icon-256.png e, com vários
tamanhos dentro, em empacotar/windows/icone.ico. O Android recorta o ícone de cada aparelho num formato: para ele vão
separados o fundo e as letras, em android/app/src/main/res/drawable-xxxhdpi/.
"""
import struct
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "recursos"
GRADE, PONTO = 32, 16                                    # 32 x 32 pontos de 16: o desenho tem 512 de lado
CEU = ["#24123c", "#43194f", "#6a2058", "#97305a", "#c94a56", "#ee7350"]
TRAMA = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
M = ["###.....###", "####...####", "#####.#####", "###########", "###.###.###", "###..#..###", *["###.....###"] * 9]
G = [(314, 128), (472, 128), (472, 184), (344, 184), (344, 312), (416, 312), (416, 280), (376, 280), (376, 228), (472, 228),
     (472, 332), (436, 368), (288, 368), (288, 154)]
CANTOS = (5, 3, 2, 1, 1)                                 # pontos que faltam em cada linha dos cantos


def retro():
    """Os pontos do lado retrô: fim de tarde, sombra e M creme."""
    pontos = {}
    for y in range(GRADE):
        altura = y / GRADE * (len(CEU) - 1)
        cor = int(altura)
        for x in range(GRADE):
            seguinte = (altura - cor) * 16 > TRAMA[y % 4 * 4 + x % 4] + .5
            pontos[x, y] = CEU[cor + seguinte]
    for desvio, cor in ((1, "#1a1024"), (0, "#ffeed6")):
        for linha, desenho in enumerate(M):
            for x, ponto in enumerate(desenho):
                if ponto == "#":
                    pontos[2 + desvio + x, 8 + desvio + linha] = cor
    for y, faltam in enumerate(CANTOS):
        for x in range(faltam):
            for canto in ((x, y), (31 - x, y), (x, 31 - y), (31 - x, 31 - y)):
                pontos.pop(canto, None)
    return pontos


def divisa(y):
    """Onde a linha inclinada que separa os dois lados passa, em cada altura."""
    return 214 + 74 * y / 512


def so_a_direita(forma, folga):
    """Corta a forma na divisa. Nem todo programa de imagem entende recorte em SVG, então o corte já vai feito."""
    saida = []
    for (xa, ya), (xb, yb) in zip(forma[-1:] + forma[:-1], forma, strict=True):
        a, b = xa - divisa(ya) - folga, xb - divisa(yb) - folga
        if (a >= 0) != (b >= 0):
            parte = a / (a - b)
            saida.append((xa + (xb - xa) * parte, ya + (yb - ya) * parte))
        if b >= 0:
            saida.append((xb, yb))
    return saida


def poligono(forma, cor):
    return f'<polygon points="{" ".join(f"{x:.4g},{y:.4g}" for x, y in forma)}" fill="{cor}"/>'


def svg():
    quadros = []
    pontos = {(x, y): cor for (x, y), cor in retro().items() if x * PONTO < divisa((y + 1) * PONTO)}
    for y in range(GRADE):
        x = 0
        while x < GRADE:                                 # pontos vizinhos da mesma cor viram um retângulo só
            cor, inicio = pontos.get((x, y)), x
            while x < GRADE and pontos.get((x, y)) == cor:
                x += 1
            if cor:
                quadros.append(f'<rect x="{inicio * PONTO}" y="{y * PONTO}" width="{(x - inicio) * PONTO}" '
                               f'height="{PONTO}" fill="{cor}"/>')
    borda = 9.25
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">',
        '<g shape-rendering="crispEdges">', *quadros, "</g>",
        poligono([(divisa(0), 0), (512, 0), (512, 394), (394, 512), (divisa(512), 512)], "#fcee0a"),
        poligono([(divisa(9) + borda, 9), (503, 9), (503, 390.3), (390.3, 503), (divisa(503) + borda, 503)], "#0b0a0d"),
        poligono(so_a_direita([(x + 12, y + 8) for x, y in G], borda), "#ff2e4e"),
        poligono(so_a_direita(G, 0), "#fcee0a"),
        "</svg>", ""])


def camada(peca):
    """Uma camada do ícone do Android. As letras ficam no meio, onde nenhum recorte alcança, e o fundo passa das bordas."""
    fora = 208                                           # quanto o fundo continua além do desenho de 512, em cada lado
    if peca == "fundo":
        pontos = range(-fora // PONTO, GRADE + fora // PONTO)
        partes = ['<g shape-rendering="crispEdges">']
        for y in pontos:
            altura = min(max(y, 0) / GRADE, .999) * (len(CEU) - 1)
            cor = int(altura)
            for x in pontos:
                if x * PONTO < divisa((y + 1) * PONTO):
                    seguinte = (altura - cor) * 16 > TRAMA[y % 4 * 4 + x % 4] + .5
                    partes.append(f'<rect x="{x * PONTO}" y="{y * PONTO}" width="{PONTO}" height="{PONTO}" fill="{CEU[cor + seguinte]}"/>')
        partes += ["</g>", *(poligono([(divisa(-fora) + b, -fora), (512 + fora, -fora), (512 + fora, 512 + fora), (divisa(512 + fora) + b, 512 + fora)], cor)
                             for b, cor in ((0, "#fcee0a"), (9.25, "#0b0a0d")))]
    else:
        partes = ['<g shape-rendering="crispEdges">']
        for desvio, cor in ((1, "#1a1024"), (0, "#ffeed6")):
            partes += [f'<rect x="{(2 + desvio + x) * PONTO}" y="{(8 + desvio + y) * PONTO}" width="{PONTO}" height="{PONTO}" fill="{cor}"/>'
                       for y, linha in enumerate(M) for x, ponto in enumerate(linha) if ponto == "#"]
        partes += ["</g>", poligono(so_a_direita([(x + 12, y + 8) for x, y in G], 9.25), "#ff2e4e"), poligono(so_a_direita(G, 0), "#fcee0a")]
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-fora} {-fora} {512 + 2 * fora} {512 + 2 * fora}">', *partes, "</svg>"])


def ico(imagens):
    """Junta imagens quadradas (QImage) num .ico. Cada uma vai como bitmap de 32 bits, que todo programa do Windows lê."""
    from PySide6.QtGui import QTransform
    partes = []
    for imagem in imagens:
        lado = imagem.width()
        imagem = imagem.convertToFormat(imagem.Format.Format_ARGB32).transformed(QTransform().scale(1, -1))     # de baixo para cima
        mascara = bytes((lado + 31) // 32 * 4 * lado)
        partes.append((lado, struct.pack("<IiiHHIIiiII", 40, lado, lado * 2, 1, 32, 0, 0, 0, 0, 0, 0)
                       + bytes(imagem.constBits()) + mascara))
    cabeca, inicio = struct.pack("<HHH", 0, 1, len(partes)), 6 + 16 * len(partes)
    for lado, dados in partes:
        cabeca += struct.pack("<BBBBHHII", lado % 256, lado % 256, 0, 0, 1, 32, len(dados), inicio)
        inicio += len(dados)
    return cabeca + b"".join(dados for _, dados in partes)


if __name__ == "__main__":
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    (PASTA / "icon.svg").write_text(svg(), encoding="utf-8")
    grande = QImage(1024, 1024, QImage.Format.Format_ARGB32_Premultiplied)
    grande.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(grande)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(PASTA / "icon.svg")).render(pintor)
    pintor.end()

    def no_tamanho(lado):
        return grande.scaled(lado, lado, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

    no_tamanho(256).save(str(PASTA / "icon-256.png"), "PNG", 0)
    (Path(__file__).resolve().parent / "windows" / "icone.ico").write_bytes(
        ico([no_tamanho(lado) for lado in (16, 20, 24, 32, 40, 48, 64, 256)]))
    for peca in ("fundo", "letras"):
        tela = QImage(1856, 1856, QImage.Format.Format_ARGB32_Premultiplied)
        tela.fill(Qt.GlobalColor.transparent)
        pintor = QPainter(tela)
        QSvgRenderer(camada(peca).encode()).render(pintor)
        pintor.end()
        tela = tela.scaled(432, 432, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        tela.save(str(PASTA.parent / "android/app/src/main/res/drawable-xxxhdpi" / f"icone_{peca}.png"), "PNG", 0)
    print("icon.svg", (PASTA / "icon.svg").stat().st_size, "icon-256.png", (PASTA / "icon-256.png").stat().st_size)
