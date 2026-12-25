#!/bin/sh
# Monta o Masterizando-Games.flatpak (Linux, 64 bits) com o mesmo conteúdo do AppImage: o Python, o Qt e o aplicativo já testados.
#
# Uso: empacotar/flatpak/montar.sh APLICATIVO.AppImage PASTA_DAS_PECAS SAIDA.flatpak [PASTA_DE_TRABALHO]
#   PASTA_DAS_PECAS    a que o empacotar/flatpak/pecas.py cria
#   PASTA_DE_TRABALHO  nova; se for dada, o que foi montado fica nela
# Precisa do programa flatpak e da base org.freedesktop.Platform//26.08 instalada. Não instala nem abre nada.
set -eu
ID=io.github.m0rd3k4z.MasterizandoGames
BASE=org.freedesktop.Platform
RAMO=26.08

[ $# -ge 3 ] || { echo "ERRO: faltam argumentos (veja o uso no começo deste arquivo)" >&2; exit 1; }
AQUI=$(cd "$(dirname "$0")" && pwd)
APPIMAGE=$(readlink -f "$1")
PECAS=$(readlink -f "$2")
SAIDA=$(readlink -f "$3")
if [ $# -ge 4 ]; then
    mkdir "$4"; W=$(readlink -f "$4")
else
    W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
fi

echo "1/4 Conteúdo do AppImage"
(cd "$W" && "$APPIMAGE" --appimage-extract >/dev/null)
flatpak build-init "$W/b" $ID $BASE $BASE $RAMO
F="$W/b/files"
mkdir -p "$F/bin" "$F/lib" "$F/share/licenses/$ID" "$F/share/applications" "$F/share/metainfo" \
         "$F/share/icons/hicolor/256x256/apps" "$F/share/app-info/xmls" "$F/share/app-info/icons/flatpak/128x128"
mv "$W/squashfs-root/usr/python" "$W/squashfs-root/usr/app" "$F/"

echo "2/4 Bibliotecas, atalho e ficha"
cp "$PECAS"/lib/*.so* "$F/lib/"
cp "$PECAS"/licencas/*.txt "$F/share/licenses/$ID/"
cat > "$F/bin/masterizando-games" <<'RUN'
#!/bin/sh
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-wayland;xcb}"
export QT_QUICK_CONTROLS_STYLE=Basic
# No Flatpak todo arquivo tem a mesma data: o Qt acharia que o cache das telas de uma versão antiga ainda vale.
export QML_DISABLE_DISK_CACHE=1
exec /app/python/bin/python3 -I /app/app/nativo.py "$@"
RUN
chmod 755 "$F/bin/masterizando-games"
cp "$AQUI/$ID.desktop" "$F/share/applications/"
cp "$F/app/recursos/icon-256.png" "$F/share/icons/hicolor/256x256/apps/$ID.png"
VERSAO=$(sed -n 's/^VERSION = "\([0-9.]*\)".*/\1/p' "$F/app/regras/comum.py")
sed -e "s/@VERSAO@/$VERSAO/" -e "s/@DATA@/$(date +%F)/" "$AQUI/$ID.metainfo.xml" > "$F/share/metainfo/$ID.metainfo.xml"
# A mesma ficha no formato que a loja de aplicativos lê de dentro do pacote, com o ícone menor.
QT_QPA_PLATFORM=offscreen "$F/python/bin/python3" -I - "$F/share" $ID "$BASE/x86_64/$RAMO" <<'PY'
import gzip, sys
import xml.etree.ElementTree as ET
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
share, nome, base = sys.argv[1:]
imagem = QImage(f"{share}/icons/hicolor/256x256/apps/{nome}.png")
menor = imagem.scaled(128, 128, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
assert menor.save(f"{share}/app-info/icons/flatpak/128x128/{nome}.png")
ficha = ET.parse(f"{share}/metainfo/{nome}.metainfo.xml").getroot()
ET.SubElement(ficha, "icon", type="cached", width="128", height="128").text = f"{nome}.png"
ET.SubElement(ficha, "bundle", type="flatpak", runtime=base, sdk=base).text = f"app/{nome}/x86_64/master"
lista = ET.Element("components", version="0.14", origin="flatpak")
lista.append(ficha)
with gzip.GzipFile(f"{share}/app-info/xmls/{nome}.xml.gz", "wb", mtime=0) as saida:
    saida.write(ET.tostring(lista, encoding="utf-8", xml_declaration=True))
PY

echo "3/4 Permissões"
# Sem permissão de rede: o próprio Flatpak bloqueia a internet. As pastas são para escolher e arrastar capas, e para
# guardar cópias e planilhas em qualquer lugar, inclusive num pen drive.
flatpak build-finish "$W/b" --command=masterizando-games --share=ipc --socket=wayland --socket=fallback-x11 --device=dri \
    --filesystem=xdg-data/backlog-local:create --filesystem=home \
    --filesystem=/run/media --filesystem=/media --filesystem=/mnt

echo "4/4 Gerando o arquivo"
flatpak build-export "$W/repo" "$W/b" >/dev/null
flatpak build-bundle --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo "$W/repo" "$SAIDA" $ID
ls -lh "$SAIDA"
