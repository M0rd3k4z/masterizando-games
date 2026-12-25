#!/bin/bash
# Roda a bateria de testes com o Python, o Qt e a base do Flatpak, dentro da área isolada e sem rede.
#
# Uso: empacotar/flatpak/testar.sh PASTA_MONTADA PASTA_DAS_RODAS
#   PASTA_MONTADA    a "b" da pasta de trabalho do montar.sh
#   PASTA_DAS_RODAS  tem a do PySide6: a peça QtTest só serve para os testes e não vai no pacote
# Precisa de um Python com o pytest ($PYTHON, padrão python3).
set -eu
RAIZ=$(cd "$(dirname "$0")/../.." && pwd)
MONTADA=$(readlink -f "$1"); RODAS=$(readlink -f "$2")
# Fora do /tmp: o do Flatpak só existe na memória, e ali o aplicativo não aceita guardar dados. Caminho curto, como no conferir.sh.
OBRA=${PASTA_DE_TESTES:-$RAIZ/build}; mkdir -p "$OBRA"
T=$(mktemp -d "$OBRA/t.XXXX"); trap 'rm -rf "$T"' EXIT
cp -r "$MONTADA/files/app" "$T/app"
cp -r "$RAIZ/testes" "$RAIZ/pytest.ini" "$T/app/"
rm -f "$T/app/testes/test_montagem.py" "$T/app/testes/test_ferramentas.py"        # a montagem não vai no pacote
mkdir "$T/extra" "$T/t"
"${PYTHON:-python3}" - "$RODAS"/PySide6_Essentials-*.whl "$T/extra" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as roda:
    for nome in ("PySide6/QtTest.abi3.so", "PySide6/Qt/lib/libQt6Test.so.6"):
        roda.extract(nome, sys.argv[2])
PY
echo "import PySide6; PySide6.__path__.append('$T/extra/PySide6')" > "$T/extra/sitecustomize.py"
for lib in "$T"/extra/PySide6/Qt/lib/*; do ln -s "$lib" "$T/extra/"; done
mkdir "$T/pytest"
"${PYTHON:-python3}" - "$T/pytest" <<'PY'
import importlib, pathlib, shutil, sys
for nome in ("pytest", "_pytest", "pluggy", "iniconfig", "packaging", "pygments"):
    shutil.copytree(pathlib.Path(importlib.import_module(nome).__file__).parent, f"{sys.argv[1]}/{nome}")
shutil.copy(importlib.import_module("py").__file__, sys.argv[1])        # py.py, que vem com o pytest
PY
for parte in 1 2 3; do
    flatpak build --filesystem="$T" --env=PYTHONPATH="$T/extra:$T/pytest" --env=PYTHONDONTWRITEBYTECODE=1 --env=TMPDIR="$T/t" \
        --env=LD_LIBRARY_PATH="/app/lib:$T/extra:/app/python/lib/python3.13/site-packages/PySide6/Qt/lib" --env=BACKLOG_PARTE=$parte/3 "$MONTADA" \
        sh -c "cd '$T/app' && exec /app/python/bin/python3 -m pytest -q --tb=short" > "$T/$parte.txt" 2>&1 &
    P[$parte]=$!
done
RUIM=0
for parte in 1 2 3; do
    wait "${P[$parte]}" || RUIM=1
    grep -vE "^[.sx]+ +\[ *[0-9]+%\]$" "$T/$parte.txt" | tail -60
done
exit $RUIM
