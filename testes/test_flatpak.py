"""O que muda quando o Masterizando Games roda dentro do Flatpak. Aqui o Flatpak é de mentira; o de verdade é testado em empacotar/flatpak."""
import configparser
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import desktop

RAIZ = Path(desktop.__file__).parent
PASTA = RAIZ / "empacotar" / "flatpak"
ID = "io.github.m0rd3k4z.MasterizandoGames"
pytestmark = pytest.mark.skipif(desktop.WINDOWS, reason="o Flatpak é do Linux")
com_o_projeto = pytest.mark.skipif(not PASTA.exists(), reason="a montagem não vai dentro do pacote")


@pytest.fixture
def finge(monkeypatch):
    monkeypatch.setattr(desktop, "FLATPAK", ID)


def test_usa_a_mesma_pasta_de_dados_do_appimage(finge, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / ".var/app/x/data"))         # a que o Flatpak dá
    monkeypatch.delenv("HOST_XDG_DATA_HOME", raising=False)
    assert desktop.default_data_dir() == tmp_path / ".local/share/backlog-local"
    monkeypatch.setenv("HOST_XDG_DATA_HOME", "/outra")
    assert desktop.default_data_dir() == Path("/outra/backlog-local")


def test_nao_mexe_no_menu(finge, monkeypatch, tmp_path):
    """Mesmo aberto a partir de um AppImage (que deixa APPIMAGE no ambiente), quem cuida do menu é o Flatpak."""
    (tmp_path / "Masterizando-Games.AppImage").write_bytes(b"x")
    monkeypatch.setenv("APPIMAGE", str(tmp_path / "Masterizando-Games.AppImage"))
    assert not desktop.can_integrate()


SEM_PERMISSAO = "1 0 0:1 / / rw - tmpfs tmpfs rw\n2 1 0:2 / /home/ana/.var/app/x rw - btrfs /dev/a rw\n"
COM_PERMISSAO = SEM_PERMISSAO + "3 1 0:2 / /home/ana/.local/share/backlog-local rw,relatime master:1 - btrfs /dev/a rw\n"


def test_percebe_quando_os_dados_sumiriam(finge, tmp_path):
    montagens = tmp_path / "m"
    for texto, some in ((SEM_PERMISSAO, True), (COM_PERMISSAO, False), (COM_PERMISSAO.replace("/backlog-local", "/backlog"), True)):
        montagens.write_text(texto)
        assert desktop.data_would_vanish(Path("/home/ana/.local/share/backlog-local"), montagens) == some, texto


def test_fora_do_flatpak_nada_disso_vale(tmp_path):
    (tmp_path / "m").write_text(SEM_PERMISSAO)
    assert desktop.FLATPAK or not desktop.data_would_vanish(Path("/home/ana"), tmp_path / "m")


@com_o_projeto
def test_montagem_combina_com_o_aplicativo():
    roteiro = (PASTA / "montar.sh").read_text("utf-8")
    assert f"ID={ID}\n" in roteiro and f"xdg-data/{desktop.APP_ID}:create" in roteiro
    permissoes = set(re.findall(r"--(?:share|socket|device|filesystem|talk-name|allow)=\S+", roteiro))
    assert permissoes == {"--share=ipc", "--socket=wayland", "--socket=fallback-x11", "--device=dri", "--filesystem=home",
                          "--filesystem=/run/media", "--filesystem=/media", "--filesystem=/mnt",
                          f"--filesystem=xdg-data/{desktop.APP_ID}:create"}          # regra 6: nada de --share=network
    atalho = configparser.ConfigParser(interpolation=None)
    atalho.optionxform = str
    atalho.read(PASTA / f"{ID}.desktop", "utf-8")
    entrada = atalho["Desktop Entry"]
    assert (entrada["Name"], entrada["Icon"], entrada["StartupWMClass"]) == (desktop.APP_NAME, ID, desktop.WM_CLASS)
    ficha = ET.parse(PASTA / f"{ID}.metainfo.xml").getroot()
    assert (ficha.findtext("id"), ficha.findtext("name")) == (ID, desktop.APP_NAME)
