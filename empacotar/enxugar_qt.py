"""Tira do PySide6 tudo que o Masterizando Games não usa (deixa o AppImage bem menor).

Uso: python enxugar_qt.py PASTA_DO_PYSIDE6
Mantém só os módulos usados, os plugins de janela (X11 e Wayland), imagens, temas do
sistema (janelas de abrir arquivo do GTK e do portal) e os módulos QML das telas.
As bibliotecas do Qt que ficam são calculadas pelo ldd a partir do que foi mantido.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
qt = root / "Qt"

BINDINGS = {"QtCore", "QtGui", "QtWidgets", "QtQml", "QtQuick", "QtSvg", "QtNetwork", "QtOpenGL"}
PLUGINS = {
    "platforms": {"libqxcb.so", "libqwayland-generic.so", "libqwayland-egl.so", "libqoffscreen.so", "libqminimal.so"},
    "platformthemes": {"libqgtk3.so", "libqxdgdesktopportal.so"},
    "platforminputcontexts": None,          # todos (acentos, ibus, compose)
    "imageformats": {"libqgif.so", "libqjpeg.so", "libqwebp.so", "libqsvg.so", "libqico.so"},
    "iconengines": None,
    "xcbglintegrations": None,
    "wayland-decoration-client": None,
    "wayland-graphics-integration-client": None,
    "wayland-shell-integration": None,
}
QML = ["QtQml", "QtQuick/Controls/Basic", "QtQuick/Controls/impl", "QtQuick/Templates", "QtQuick/Layouts",
       "QtQuick/Window", "QtQml/Models", "QtQml/WorkerScript"]
QML_TOP_FILES_QTQUICK = True   # qmldir e plugin do próprio QtQuick e do QtQuick/Controls
TRANSLATIONS = re.compile(r"^qt(base)?_pt_BR\.qm$")

# 1. ligações do Python
for item in root.iterdir():
    name = item.name
    if item.is_file() and name.endswith(".pyi"):
        item.unlink()
    elif item.is_file() and name.endswith(".abi3.so") and name.split(".")[0] not in BINDINGS:
        item.unlink()
for extra in ("examples", "include", "typesystems", "glue", "scripts", "support/generate_pyi.py", "doc"):
    path = root / extra
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()
for tool in root.glob("*"):
    # designer, uic, rcc, lupdate e outros programas de desenvolvimento
    if tool.is_file() and ".so" not in tool.name and not tool.name.endswith((".py", ".json", ".typed")):
        tool.unlink()

# 2. plugins
for folder in (qt / "plugins").iterdir():
    keep = PLUGINS.get(folder.name, "nada")
    if keep == "nada":
        shutil.rmtree(folder)
    elif keep is not None:
        for f in folder.iterdir():
            if f.name not in keep:
                f.unlink()

# 3. módulos QML
qml = qt / "qml"
kept = set()
for rel in QML:
    kept.add((qml / rel).resolve())
def keep_path(p: Path) -> bool:
    p = p.resolve()
    for k in kept:
        if p == k or k in p.parents or p in k.parents:
            return True
    return False
for path in sorted(qml.rglob("*"), key=lambda p: -len(p.parts)):
    if path.is_dir():
        if not keep_path(path):
            shutil.rmtree(path, ignore_errors=True)
    elif path.parent == qml and path.suffix == ".qmltypes":
        continue
    elif not keep_path(path.parent if path.is_file() else path):
        path.unlink(missing_ok=True)
# Estilos que não são usados (só o Basic é usado)
controls = qml / "QtQuick" / "Controls"
for style in controls.iterdir() if controls.is_dir() else []:
    if style.is_dir() and style.name not in ("Basic", "impl"):
        shutil.rmtree(style)

# 4. traduções: só português do Brasil (janelas de arquivo e botões do Qt)
for f in (qt / "translations").rglob("*"):
    if f.is_file() and not TRANSLATIONS.match(f.name):
        f.unlink()
for d in sorted((qt / "translations").rglob("*"), key=lambda p: -len(p.parts)):
    if d.is_dir() and not any(d.iterdir()):
        d.rmdir()
for extra in ("libexec", "metatypes", "modules", "resources/qtwebengine_resources.pak"):
    path = qt / extra
    if path.is_dir() and extra in ("metatypes", "modules"):
        shutil.rmtree(path)
    elif path.is_dir() and extra == "libexec":
        shutil.rmtree(path)

# 5. bibliotecas do Qt: só as que o que ficou precisa (fechamento pelo ldd)
libdir = qt / "lib"
env = dict(os.environ, LD_LIBRARY_PATH=str(libdir))
def deps(so: Path):
    out = subprocess.run(["ldd", str(so)], capture_output=True, text=True, env=env).stdout
    found = set()
    for line in out.splitlines():
        m = re.search(r"=>\s+(\S+)", line)
        if m and m.group(1).startswith(str(libdir)):
            found.add(Path(m.group(1)).name)
    return found
seeds = [p for p in root.glob("*.so")] + [p for p in (qt / "plugins").rglob("*.so")] + [p for p in qml.rglob("*.so")]
needed, todo = set(), []
for s in seeds:
    for d in deps(s):
        if d not in needed:
            needed.add(d); todo.append(libdir / d)
while todo:
    lib = todo.pop()
    for d in deps(lib):
        if d not in needed:
            needed.add(d); todo.append(libdir / d)
for lib in libdir.iterdir():
    base = lib.name
    if lib.is_file() and base.endswith(".so.6") or ".so" in base:
        if base not in needed and not base.startswith("libxcb-cursor"):
            lib.unlink()
removed_dirs = [d for d in libdir.iterdir() if d.is_dir()]
for d in removed_dirs:
    shutil.rmtree(d)   # frameworks/cmake e afins
print("bibliotecas mantidas:", len(needed))
print("\n".join(sorted(needed)))
