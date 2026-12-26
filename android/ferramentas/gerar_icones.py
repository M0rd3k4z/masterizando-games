#!/usr/bin/env python3
"""Escreve Icones.kt com os ícones de recursos/icons.svg que as telas do Android usam. Uso: gerar_icones.py [--conferir]"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TELAS = RAIZ / "android/app/src/main/kotlin/mg"
DESTINO = TELAS / "Icones.kt"


def n(x):
    return f"{float(x):g}"


def caminho(e):
    g, tag = e.get, e.tag.split("}")[-1]
    if tag == "path":
        # um "m" minúsculo no começo é relativo a nada; junto de outro desenho, passaria a contar do fim dele
        n1 = r"([-+]?(?:\d+\.?\d*|\.\d+))"
        m = re.match(rf"m\s*{n1}[\s,]*{n1}(.*)", g("d"), re.S)
        if not m:
            return g("d")
        resto = m.group(3).strip()
        return f"M{m.group(1)} {m.group(2)}" + ("l" if resto and resto[0] in "-.0123456789" else "") + resto
    if tag == "circle":
        x, y, r = float(g("cx")), float(g("cy")), float(g("r"))
        return f"M{n(x - r)} {n(y)}a{n(r)} {n(r)} 0 1 0 {n(2 * r)} 0a{n(r)} {n(r)} 0 1 0 {n(-2 * r)} 0Z"
    if tag == "ellipse":
        x, y, a, b = (float(g(k)) for k in ("cx", "cy", "rx", "ry"))
        return f"M{n(x - a)} {n(y)}a{n(a)} {n(b)} 0 1 0 {n(2 * a)} 0a{n(a)} {n(b)} 0 1 0 {n(-2 * a)} 0Z"
    if tag == "line":
        return f"M{g('x1')} {g('y1')}L{g('x2')} {g('y2')}"
    if tag in ("polyline", "polygon"):
        return "M" + "L".join(re.sub(r"[ ,]+", " ", g("points").strip()).split(" ")[i] + " " + re.sub(r"[ ,]+", " ", g("points").strip()).split(" ")[i + 1]
                              for i in range(0, len(re.split(r"[ ,]+", g("points").strip())), 2)) + ("Z" if tag == "polygon" else "")
    if tag == "rect":
        x, y, w, h = (float(g(k, 0)) for k in ("x", "y", "width", "height"))
        r = min(float(g("rx", g("ry", 0))), w / 2, h / 2)
        return (f"M{n(x + r)} {n(y)}h{n(w - 2 * r)}a{n(r)} {n(r)} 0 0 1 {n(r)} {n(r)}v{n(h - 2 * r)}a{n(r)} {n(r)} 0 0 1 {n(-r)} {n(r)}h{n(2 * r - w)}"
                f"a{n(r)} {n(r)} 0 0 1 {n(-r)} {n(-r)}v{n(2 * r - h)}a{n(r)} {n(r)} 0 0 1 {n(r)} {n(-r)}Z") if r else f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h{n(-w)}Z"
    raise SystemExit(f"não sei desenhar {tag}")


def gerar():
    simbolos = {s.get("id")[2:]: s for s in ET.parse(RAIZ / "recursos/icons.svg").getroot().iter() if s.tag.endswith("symbol")}
    codigo = "\n".join(f.read_text("utf-8") for f in sorted(TELAS.glob("*.kt")) if f != DESTINO)
    usados = sorted(k for k in simbolos if f'"{k}"' in codigo)
    linhas = "".join(f'    "{k}" to "{"".join(caminho(e) for e in simbolos[k])}",\n' for k in usados)
    return ("// Gerado por android/ferramentas/gerar_icones.py a partir de recursos/icons.svg (Lucide, licença ISC). Não edite à mão.\npackage mg\n\n"
            f"internal val DESENHOS: Map<String, String> = mapOf(\n{linhas})\n")


if __name__ == "__main__":
    novo = gerar()
    if "--conferir" in sys.argv:
        sys.exit(DESTINO.read_text("utf-8") != novo and "Icones.kt está desatualizado. Rode: python android/ferramentas/gerar_icones.py")
    DESTINO.write_text(novo, "utf-8")
    print(novo.count('" to "'), "ícones")
