"""Desenha o ícone do Masterizando Games: a onda do Início com dois picos, que formam um M, e hoje em coral (só para quem mexe no projeto).

Uso: python empacotar/desenhar_icone.py
Grava recursos/icon.svg, recursos/icon-256.png e, com vários tamanhos dentro, empacotar/windows/icone.ico. Nos tamanhos pequenos a
onda tem menos linhas, e mais grossas. O Android recorta o ícone de cada aparelho num formato: para ele vão separados o fundo e a
onda, em android/app/src/main/res/drawable-xxxhdpi/.
"""
import math
import struct
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "recursos"
PRETO, CREME, CORAL, BORDA = "#000000", "#f4efe4", "#ff7a66", "#3b372f"
ESQUERDA, DIREITA, BASE, TOPO = 84, 424, 362, 112        # onde a onda fica, num desenho de 512 de lado
# para cada nível de detalhe: linhas, grossura da linha de fora e das de dentro, raio do ponto e a folga preta em volta dele
DETALHES = {"grande": (9, 9.5, 5, 19, 9), "pequeno": (4, 14.3, 11, 26, 12), "minusculo": (2, 33.8, 26, 42, 16)}


def altura(t):
    """A onda vai de 0 a 1 na largura (t) e na altura: dois picos iguais, que começam e terminam no zero."""
    picos = sum(math.exp(-abs((t - centro) / .135) ** 2.1) for centro in (.27, .73))
    return min(1, picos) * max(0, math.sin(math.pi * t)) ** .25


def onda(detalhe="grande"):
    """As linhas, da mais baixa para a mais alta, e o ponto de hoje no fim da onda."""
    quantas, fora, dentro, raio, folga = DETALHES[detalhe]
    partes = []
    for n in range(quantas - 1, -1, -1):
        parte = (1 - n / quantas) ** 1.15
        pontos = " ".join(f"{ESQUERDA + (DIREITA - ESQUERDA) * i / 120:.1f},{BASE - (BASE - TOPO) * parte * altura(i / 120):.1f}" for i in range(121))
        forca = 1 if n == 0 else .75 - .5 * n / quantas if detalhe == "grande" else .55
        partes.append(f'<polyline points="{pontos}" fill="none" stroke="{CREME}" stroke-opacity="{forca:.2f}" '
                      f'stroke-width="{dentro if n else fora}" stroke-linecap="round" stroke-linejoin="round"/>')
    return partes + [f'<circle cx="{DIREITA - 4}" cy="{BASE}" r="{r}" fill="{cor}"/>' for r, cor in ((raio + folga, PRETO), (raio, CORAL))]


def svg(detalhe="grande"):
    aumento, borda = (1.1, 6) if detalhe == "grande" else (1.2, 12)
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">',
        f'<rect x="{borda / 2:g}" y="{borda / 2:g}" width="{512 - borda}" height="{512 - borda}" rx="112" fill="{PRETO}" stroke="{BORDA}" stroke-width="{borda}"/>',
        f'<g transform="translate(256 256) scale({aumento}) translate(-256 -256)">', *onda(detalhe), "</g>", "</svg>", ""])


def camada(peca):
    """Uma camada do ícone do Android. O aparelho mostra só o miolo de 512; os 128 de cada lado são a sobra que ele pode cortar."""
    partes = [f'<rect x="-128" y="-128" width="768" height="768" fill="{PRETO}"/>'] if peca == "fundo" else onda()
    return "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-128 -128 768 768">', *partes, "</svg>"])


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


def imagem(desenho, lado):
    """O desenho em SVG virado imagem. É feito grande e reduzido, para as linhas finas saírem lisas."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    grande = QImage(1728, 1728, QImage.Format.Format_ARGB32_Premultiplied)
    grande.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(grande)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(desenho.encode()).render(pintor)
    pintor.end()
    return grande.scaled(lado, lado, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


if __name__ == "__main__":
    (PASTA / "icon.svg").write_text(svg(), encoding="utf-8")
    imagem(svg(), 256).save(str(PASTA / "icon-256.png"), "PNG", 0)
    (Path(__file__).resolve().parent / "windows" / "icone.ico").write_bytes(
        ico([imagem(svg("minusculo" if lado <= 20 else "pequeno" if lado <= 48 else "grande"), lado) for lado in (16, 20, 24, 32, 40, 48, 64, 256)]))
    for peca in ("fundo", "onda"):
        imagem(camada(peca), 432).save(str(PASTA.parent / "android/app/src/main/res/drawable-xxxhdpi" / f"icone_{peca}.png"), "PNG", 0)
    print("icon.svg", (PASTA / "icon.svg").stat().st_size, "icon-256.png", (PASTA / "icon-256.png").stat().st_size)
