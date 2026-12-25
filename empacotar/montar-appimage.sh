#!/bin/sh
# Monta o Masterizando-Games-x86_64.AppImage (Linux, 64 bits): Python + Qt (PySide6) embutidos, sem navegador.
#
# Uso: empacotar/montar-appimage.sh PYTHON.tar.gz APPIMAGETOOL RUNTIME RODAS LIBXCB_CURSOR [SAIDA]
#   PYTHON.tar.gz  cpython-3.13.*-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
#                  (https://github.com/astral-sh/python-build-standalone/releases)
#   APPIMAGETOOL   appimagetool-x86_64.AppImage (https://github.com/AppImage/appimagetool/releases)
#   RUNTIME        runtime-x86_64 (https://github.com/AppImage/type2-runtime/releases)
#   RODAS          pasta com shiboken6-6.8.2.1-*.whl e PySide6_Essentials-6.8.2.1-*.whl (pypi.org)
#   LIBXCB_CURSOR  arquivo libxcb-cursor.so.0 (pacote libxcb-cursor0; o Qt precisa e nem toda distro tem).
#                  Use a versão 0.1.1 (Ubuntu 22.04 "jammy"): as mais novas exigem glibc 2.38 e o app
#                  deixaria de abrir em sistemas um pouco mais antigos.
# As bibliotecas xcb-util (icccm, image, keysyms, render-util, util) são copiadas de XCB_UTIL_DIR
# (padrão: /usr/lib/x86_64-linux-gnu), porque o Qt precisa delas e instalações enxutas não têm.
# Todos esses arquivos, já conferidos, são baixados por empacotar/baixar_ferramentas.py para build/ferramentas
# (as bibliotecas xcb ficam em build/ferramentas/xcb).
set -eu

parar() { echo "ERRO: $1" >&2; exit 1; }

# Sem estas ferramentas, a montagem até terminaria, mas sem conferir as bibliotecas.
for ferramenta in objdump python3 tar; do
    command -v "$ferramenta" >/dev/null 2>&1 || parar "falta o programa $ferramenta (o objdump vem no pacote binutils)"
done
[ $# -ge 5 ] || parar "faltam argumentos (veja o uso no começo deste arquivo)"
for arquivo in "$1" "$2" "$3" "$4" "$5"; do
    [ -e "$arquivo" ] || parar "não encontrei $arquivo"
done

PY_TAR=$(readlink -f "$1")
TOOL=$(readlink -f "$2")
RUNTIME=$(readlink -f "$3")
WHEELS=$(readlink -f "$4")
XCB_CURSOR=$(readlink -f "$5")
SRC=$(cd "$(dirname "$0")/.." && pwd)
OUT=$(readlink -f "${6:-$SRC/Masterizando-Games-x86_64.AppImage}")
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
APPDIR="$WORK/BacklogLocal.AppDir"
mkdir -p "$APPDIR/usr"

echo "1/6 Python embutido"
tar -xzf "$PY_TAR" -C "$APPDIR/usr"
PY="$APPDIR/usr/python"
LIB="$PY/lib/python3.13"
rm -rf "$PY/include" "$PY/share" "$PY/lib/pkgconfig" "$PY"/lib/itcl* "$PY"/lib/tcl* "$PY"/lib/tk* \
       "$PY"/lib/thread* "$PY"/lib/libtcl* "$PY"/lib/libtk* "$PY"/bin/idle* "$PY"/bin/pip* "$PY"/bin/pydoc* \
       "$PY"/bin/*-config "$LIB/test" "$LIB/idlelib" "$LIB/tkinter" "$LIB/turtledemo" "$LIB/turtle.py" \
       "$LIB/ensurepip" "$LIB/pydoc_data" "$LIB"/config-3.13-* "$LIB"/site-packages/* \
       "$LIB"/lib-dynload/_tkinter* "$LIB"/lib-dynload/*_test* "$LIB"/lib-dynload/xxlimited*

echo "2/6 Qt (PySide6, sem o navegador embutido)"
SITE="$LIB/site-packages"
for wheel in "$WHEELS"/shiboken6-*.whl "$WHEELS"/PySide6_Essentials-*.whl; do
    "$PY/bin/python3" -I -m zipfile -e "$wheel" "$SITE"
done
cp "$XCB_CURSOR" "$SITE/PySide6/Qt/lib/libxcb-cursor.so.0"
python3 "$SRC/empacotar/enxugar_qt.py" "$SITE/PySide6" > "$WORK/qt-libs.txt"
XCB_UTIL_DIR="${XCB_UTIL_DIR:-/usr/lib/x86_64-linux-gnu}"
for lib in libxcb-icccm.so.4 libxcb-image.so.0 libxcb-keysyms.so.1 libxcb-render-util.so.0 libxcb-util.so.1; do
    if [ -f "$XCB_UTIL_DIR/$lib" ]; then
        cp -L "$XCB_UTIL_DIR/$lib" "$SITE/PySide6/Qt/lib/$lib"
    else
        echo "aviso: $lib não encontrada em $XCB_UTIL_DIR (o app vai depender da do sistema)"
    fi
done
# Nenhuma biblioteca embutida pode pedir uma glibc mais nova que a do próprio Qt (2.28).
for lib in "$SITE"/PySide6/Qt/lib/libxcb-*.so.*; do
    simbolos=$(objdump -T "$lib") || parar "o objdump não conseguiu ler $(basename "$lib")"
    need=$(printf '%s\n' "$simbolos" | grep -o 'GLIBC_[0-9.]*' | sort -V | tail -1)
    [ -n "$need" ] || parar "não descobri de que glibc $(basename "$lib") precisa"
    case "$need" in
        GLIBC_2.2[9-9]*|GLIBC_2.[3-9][0-9]*) parar "$(basename "$lib") exige $need (nova demais)" ;;
    esac
done
find "$SITE" -name "*.so*" -exec chmod 755 {} +

echo "3/6 Arquivos do app"
APP="$APPDIR/usr/app"
mkdir -p "$APP"
cp "$SRC"/*.py "$APP/"
cp -r "$SRC/regras" "$SRC/qml" "$SRC/fontes" "$SRC/recursos" "$SRC/vendor" "$APP/"
find "$APP" -name "__pycache__" -type d -prune -exec rm -rf {} +

echo "4/6 Pré-compilando (abre mais rápido)"
"$PY/bin/python3" -I -m compileall -q -j0 --invalidation-mode unchecked-hash "$APP" \
    || parar "um arquivo do aplicativo não compila (veja a mensagem acima)"
"$PY/bin/python3" -I -m compileall -q -j0 --invalidation-mode unchecked-hash "$LIB" \
    || echo "aviso: algum arquivo do Python ou do Qt não foi pré-compilado (veja acima); o app só abre mais devagar"

echo "5/6 Lançador, atalho e ícone"
cat > "$APPDIR/AppRun" <<'RUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
# Wayland quando houver; senão X11.
if [ -z "${QT_QPA_PLATFORM:-}" ]; then
    export QT_QPA_PLATFORM="wayland;xcb"
fi
export QT_QUICK_CONTROLS_STYLE=Basic
# O caminho do AppImage montado muda a cada abertura: guardar QML compilado em disco só juntaria lixo.
export QML_DISABLE_DISK_CACHE=1
exec "$HERE/usr/python/bin/python3" -I "$HERE/usr/app/nativo.py" "$@"
RUN
chmod 755 "$APPDIR/AppRun"
cat > "$APPDIR/backlog-local.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Masterizando Games
GenericName=Diário de jogos
Comment=Seu diário de jogos, sem internet
Exec=AppRun
Icon=backlog-local
Terminal=false
Categories=Game;
StartupWMClass=BacklogLocal
DESK
cp "$SRC/recursos/icon-256.png" "$APPDIR/backlog-local.png"
ln -s backlog-local.png "$APPDIR/.DirIcon"
du -sh "$APPDIR"

echo "6/6 Gerando o AppImage"
cd "$WORK"
"$TOOL" --appimage-extract >/dev/null
ARCH=x86_64 ./squashfs-root/AppRun --no-appstream --runtime-file "$RUNTIME" "$APPDIR" "$OUT" >/dev/null
chmod 755 "$OUT"
ls -lh "$OUT"
