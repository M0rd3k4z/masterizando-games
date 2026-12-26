#!/bin/bash
# Confere o AppImage pronto: roda a bateria de testes com o Python e o Qt que vão dentro dele e abre o aplicativo sem rede.
#
# Uso: empacotar/testar-appimage.sh ARQUIVO.AppImage PASTA_DAS_RODAS
#   PASTA_DAS_RODAS  tem a do PySide6: a peça QtTest só serve para os testes e não vai no pacote
# Precisa de um Python com o pytest ($PYTHON, padrão python3). Usa só dados inventados, numa pasta provisória.
set -eu
RAIZ=$(cd "$(dirname "$0")/.." && pwd)
IMAGEM=$(readlink -f "$1"); RODAS=$(readlink -f "$2")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT          # caminho curto: o Qt cria um soquete aqui dentro
cd "$T"
"$IMAGEM" --appimage-extract >/dev/null
DENTRO=$T/squashfs-root/usr
cp -r "$DENTRO/app" app
cp -r "$RAIZ/testes" "$RAIZ/pytest.ini" app/
rm -f app/testes/test_montagem.py app/testes/test_ferramentas.py        # a montagem não vai no pacote
mkdir extra t pytest
"${PYTHON:-python3}" - "$RODAS"/PySide6_Essentials-*.whl extra pytest <<'PY'
import importlib, pathlib, shutil, sys, zipfile
roda, extra, destino = sys.argv[1:]
with zipfile.ZipFile(roda) as z:
    for nome in ("PySide6/QtTest.abi3.so", "PySide6/Qt/lib/libQt6Test.so.6"):
        z.extract(nome, extra)
for nome in ("pytest", "_pytest", "pluggy", "iniconfig", "packaging", "pygments"):
    shutil.copytree(pathlib.Path(importlib.import_module(nome).__file__).parent, f"{destino}/{nome}")
shutil.copy(importlib.import_module("py").__file__, destino)        # py.py, que vem com o pytest
PY
echo "import PySide6; PySide6.__path__.append('$T/extra/PySide6')" > extra/sitecustomize.py
ln -s PySide6/Qt/lib/libQt6Test.so.6 extra/
QT=$(find "$DENTRO/python" -type d -path "*/PySide6/Qt/lib")
PARTES=$(nproc); [ "$PARTES" -le 8 ] || PARTES=8          # uma parte para cada núcleo, até oito
export PYTHONPATH="$T/extra:$T/pytest" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$T/t" LD_LIBRARY_PATH="$T/extra:$QT"
for parte in $(seq $PARTES); do
    (cd app && BACKLOG_PARTE=$parte/$PARTES "$DENTRO/python/bin/python3" -m pytest -q --tb=short) > "$parte.txt" 2>&1 &
    P[$parte]=$!
done
RUIM=0
for parte in $(seq $PARTES); do
    wait "${P[$parte]}" || RUIM=1
    grep -vE "^[.sx]+ +\[ *[0-9]+%\]$" "$parte.txt" | tail -60
done
unset PYTHONPATH LD_LIBRARY_PATH

echo "Abrindo o aplicativo, numa casa vazia e sem rede"
mkdir casa
SEM_REDE=(unshare -rn); "${SEM_REDE[@]}" true 2>/dev/null || { SEM_REDE=(); echo "aviso: este computador não deixou isolar a rede"; }
env -i PATH="$PATH" HOME="$T/casa" TMPDIR="$T/t" BACKLOG_DATA_DIR="$T/dados" QT_QPA_PLATFORM="${TELA:-offscreen}" DISPLAY="${DISPLAY:-}" \
    BACKLOG_SCREENSHOT="$T/foto.png" BACKLOG_SCREENSHOT_DELAY=3000 timeout 60 ${SEM_REDE[@]+"${SEM_REDE[@]}"} "$IMAGEM" --appimage-extract-and-run || RUIM=1
cat dados/backlog.log
grep -q "aberto (dados em" dados/backlog.log && [ -s foto.png ] || { echo "ERRO: não abriu"; RUIM=1; }
! grep -qE " (WARNING|ERROR) " dados/backlog.log || { echo "ERRO: abriu com avisos"; RUIM=1; }
exit $RUIM
