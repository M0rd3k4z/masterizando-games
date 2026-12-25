#!/bin/bash
# Instala o Masterizando-Games.flatpak numa casa de mentira, usa e remove, com dados inventados.
#
# Uso: empacotar/flatpak/conferir.sh APLICATIVO.flatpak APLICATIVO.AppImage PASTA_DE_FOTOS [APPIMAGE_ANTIGO]
# Não mexe nos aplicativos nem nos dados de quem roda: a instalação e a biblioteca ficam numa pasta temporária em build/.
# Precisa da base org.freedesktop.Platform//26.08 e de um Python com PySide6 e pytest ($PYTHON, padrão python3).
set -eu
ID=io.github.m0rd3k4z.MasterizandoGames
RAIZ=$(cd "$(dirname "$0")/../.." && pwd)
PACOTE=$(readlink -f "$1"); APPIMAGE=$(readlink -f "$2"); mkdir -p "$3"; FOTOS=$(readlink -f "$3")
ANTIGO=${4:+$(readlink -f "$4")}
PY=${PYTHON:-python3}
# Fora do /tmp, que o Flatpak troca por um só dele. O caminho tem de ser curto: o endereço da janela única vai até 107 letras.
OBRA=${PASTA_DE_TESTES:-$RAIZ/build}; mkdir -p "$OBRA"
CASA=$(mktemp -d "$OBRA/c.XXXX"); export HOME=$CASA
unset XDG_DATA_HOME XDG_CONFIG_HOME XDG_CACHE_HOME XDG_STATE_HOME BACKLOG_DATA_DIR APPIMAGE_EXTRACT_AND_RUN FLATPAK_USER_DIR
DADOS=$CASA/.local/share/backlog-local; REG=$DADOS/backlog.log
mkdir -p "$CASA/tmp"
limpar() { kill $(jobs -p) 2>/dev/null || true; wait 2>/dev/null || true; rm -rf "$CASA"; }
trap limpar EXIT

passo() { echo "== $1"; }
falhou() { echo "FALHOU: $1" >&2; [ -f "$REG" ] && tail -20 "$REG" >&2; exit 1; }
isolado() { flatpak run --user "$@"; }
foto() { echo "--env=BACKLOG_SCREENSHOT=$FOTOS/$1.png --env=BACKLOG_SCREENSHOT_DELAY=${2:-2500} --env=QT_QPA_PLATFORM=${3:-offscreen} --filesystem=$FOTOS"; }
comum() { env TMPDIR="$CASA/tmp" QT_QPA_PLATFORM=offscreen BACKLOG_SCREENSHOT="$FOTOS/$1.png" BACKLOG_SCREENSHOT_DELAY=$2 "${3:-$APPIMAGE}" --appimage-extract-and-run; }
quantas() { cat "$REG" 2>/dev/null | grep -c "$1" || true; }
esperar() { for _ in $(seq 150); do [ "$(quantas "$1")" -ge "$2" ] && return; sleep .2; done; falhou "não apareceu no registro: $1"; }
limpo() { if grep -E " (WARNING|ERROR) " "$REG" | grep -v "does not support raise"; then falhou "avisos no registro"; fi; }

passo "instalar"
flatpak install --user -y --noninteractive "$PACOTE" >/dev/null
flatpak info --user $ID | grep -E "ID:|Version|Vers|Runtime:|Ambiente" || true

passo "abrir com uma biblioteca feita fora do Flatpak"
(cd "$RAIZ" && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$RAIZ:$RAIZ/vendor:$RAIZ/testes "$PY" -c "
import sys, servico; from test_copia import biblioteca_completa
biblioteca_completa(servico.Servico(sys.argv[1]))" "$DADOS")
resumo() { "$PY" -c "
import hashlib, sqlite3, sys; from pathlib import Path
d = Path(sys.argv[1]); b = sqlite3.connect(d / 'backlog.db'); h = hashlib.sha256()
for t, in b.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('settings') AND name NOT LIKE 'sqlite_%' ORDER BY 1\").fetchall():
    h.update(repr(sorted(map(repr, b.execute(f'SELECT * FROM \"{t}\"')))).encode())
for c in sorted((d / 'capas').iterdir()): h.update(c.name.encode() + c.read_bytes())
print(h.hexdigest())" "$DADOS"; }
ANTES=$(resumo)
isolado $(foto sem-janela) $ID
[ -s "$FOTOS/sem-janela.png" ] && grep -q "aberto (dados em $DADOS)" "$REG" || falhou "não abriu na pasta de sempre"
if [ -n "${WAYLAND_DISPLAY:-}" ]; then isolado $(foto wayland 2500 wayland) $ID; [ -s "$FOTOS/wayland.png" ] || falhou "Wayland"; echo "   Wayland: abriu"; fi
if [ -n "${DISPLAY:-}" ]; then isolado --socket=x11 $(foto x11 2500 xcb) $ID; [ -s "$FOTOS/x11.png" ] || falhou "X11"; echo "   X11: abriu"; fi
limpo
[ "$(resumo)" = "$ANTES" ] || falhou "os dados mudaram só de abrir"

passo "sem internet"
isolado --command=/app/python/bin/python3 $ID -I -c "
import socket
assert [n for _, n in socket.if_nameindex()] == ['lo'], socket.if_nameindex()
for destino in ('1.1.1.1', '8.8.8.8'):
    try: socket.create_connection((destino, 443), 3)
    except OSError as exc: print('   bloqueada:', exc)
    else: raise SystemExit('tem internet')"

passo "cópia de segurança e capas em pastas da pessoa"
mkdir "$CASA/Imagens"; cp "$RAIZ/recursos/icon-256.png" "$CASA/Imagens/capa.png"
isolado --command=/app/python/bin/python3 $ID -I -c "
import sys; sys.path[:0] = ['/app/app', '/app/app/vendor']
import desktop, servico
s = servico.Servico(desktop.default_data_dir())
s.save_cover_bytes(open(sys.argv[1] + '/Imagens/capa.png', 'rb').read())
print('   cópia:', s.make_backup(sys.argv[1] + '/copia.zip'))
s.restore(sys.argv[1] + '/copia.zip')" "$CASA"
[ -s "$CASA/copia.zip" ] || falhou "a cópia não apareceu fora do Flatpak"

passo "o Masterizando Games comum aberto: o do Flatpak não abre junto"
rm -f "$REG"; comum um 9000 & A=$!
esperar " aberto (dados em" 1
isolado $(foto dois) $ID
[ ! -e "$FOTOS/dois.png" ] && [ "$(quantas ' aberto (dados em')" = 1 ] && [ "$(quantas 'janela trazida para a frente')" = 1 ] || falhou "abriram juntos"
wait $A

passo "o do Flatpak aberto: o Masterizando Games comum não abre junto"
rm -f "$REG"; isolado $(foto tres 12000) $ID & A=$!
esperar " aberto (dados em" 1
comum quatro 1500
[ ! -e "$FOTOS/quatro.png" ] && [ "$(quantas ' aberto (dados em')" = 1 ] && [ "$(quantas 'janela trazida para a frente')" = 1 ] || falhou "abriram juntos"
wait $A; limpo

if [ -n "$ANTIGO" ]; then
    passo "uma versão antiga aberta: o do Flatpak percebe e não abre"
    rm -f "$REG"; comum cinco 14000 "$ANTIGO" & A=$!
    esperar " aberto (dados em" 1
    isolado $(foto seis) $ID & B=$!
    esperar "em uso por outro aplicativo" 1
    flatpak kill $ID; wait $B || true; wait $A
    [ ! -e "$FOTOS/seis.png" ] && [ "$(quantas ' aberto (dados em')" = 1 ] || falhou "abriram juntos"
fi

passo "sem permissão para a pasta dos dados: não abre, para não perder nada"
rm -f "$REG"; SEM="--nofilesystem=home --nofilesystem=xdg-data/backlog-local"
isolado $SEM --command=/app/python/bin/python3 $ID -I -c "
import sys; sys.path[:0] = ['/app/app']; import desktop
assert desktop.data_would_vanish(desktop.default_data_dir())"
isolado $SEM $(foto sete) $ID & B=$!
sleep 5; kill -0 $B || falhou "devia estar mostrando o aviso"
flatpak kill $ID; wait $B || true
[ ! -e "$REG" ] && [ ! -e "$FOTOS/sete.png" ] || falhou "abriu sem permissão"

passo "remover: o programa sai e os dados ficam"
flatpak uninstall --user -y --noninteractive --delete-data $ID >/dev/null
[ -s "$DADOS/backlog.db" ] && [ "$(resumo)" != "" ] || falhou "os dados sumiram"
flatpak list --user --columns=application | grep -q $ID && falhou "não saiu"
passo "tudo certo"
