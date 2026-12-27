"""O aplicativo mudou de nome, mas continua achando os dados e o atalho de quem já o usava."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import desktop

RAIZ = Path(desktop.__file__).parent
so_linux = pytest.mark.skipif(desktop.WINDOWS, reason="ali é a instalação que cuida do atalho e da pasta")


@so_linux
def test_a_pasta_dos_dados_continua_a_mesma(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert desktop.default_data_dir() == tmp_path / "backlog-local"


@so_linux
def test_atalho_antigo_ganha_o_nome_novo(monkeypatch, tmp_path):
    novo = tmp_path / "Masterizando-Games-x86_64.AppImage"
    novo.write_bytes(b"x")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("APPIMAGE", str(novo))
    monkeypatch.setattr(desktop, "_refresh_menus", lambda _pasta: None)
    atalho = tmp_path / "applications" / "backlog-local.desktop"
    atalho.parent.mkdir()
    atalho.write_text("[Desktop Entry]\nName=Backlog Local\nGenericName=Diário de jogos\n"
                      'Exec="/antigo/BacklogLocal-x86_64.AppImage"\nX-BacklogLocal=1\n', "utf-8")
    icone, novo_icone = desktop.icon_file(), RAIZ / "recursos" / "icon-256.png"
    icone.parent.mkdir(parents=True)
    icone.write_bytes(b"icone de antes")
    desktop.refresh_menu_entry(novo_icone)
    assert icone.read_bytes() == novo_icone.read_bytes()
    assert atalho.read_text("utf-8") == ("[Desktop Entry]\nName=Masterizando Games\nGenericName=Diário de jogos\n"
                                         f'Exec="{novo}"\nX-BacklogLocal=1\n')


@so_linux
def test_sem_atalho_no_menu_nada_e_criado(monkeypatch, tmp_path):
    aplicativo = tmp_path / "Masterizando-Games-x86_64.AppImage"
    aplicativo.write_bytes(b"x")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "dados"))
    monkeypatch.setenv("APPIMAGE", str(aplicativo))
    desktop.refresh_menu_entry(RAIZ / "recursos" / "icon-256.png")
    assert list(tmp_path.iterdir()) == [aplicativo]


@pytest.mark.skipif(not (RAIZ / "empacotar").exists(), reason="o desenhista não vai dentro do AppImage")
def test_icone_e_o_do_desenho():
    from PySide6.QtGui import QColor, QImage
    sys.path.insert(0, str(RAIZ / "empacotar"))
    try:
        import desenhar_icone
    finally:
        sys.path.pop(0)
    assert (RAIZ / "recursos" / "icon.svg").read_text("utf-8") == desenhar_icone.svg()
    imagem = QImage(str(RAIZ / "recursos" / "icon-256.png"))
    assert (imagem.width(), imagem.height()) == (256, 256)
    assert imagem.pixelColor(218, 186) == QColor("#ff7a66") and imagem.pixelColor(128, 30) == QColor("#000000")      # hoje e o fundo
    assert all(imagem.pixelColor(x, 59).lightness() > 200 for x in (85, 168))                                    # os dois picos do M
    assert [imagem.pixelColor(*p).alpha() for p in ((0, 0), (0, 255), (255, 255))] == [0, 0, 0]


def test_nenhuma_tela_mostra_o_nome_antigo():
    for arquivo in [*(RAIZ / "qml").glob("*.qml"), *RAIZ.glob("*.py"), *(RAIZ / "regras").glob("*.py")]:
        linhas = [n for n in arquivo.read_text("utf-8").splitlines() if "Backlog Local" in n and not n.lstrip().startswith("#")]
        # "Zerei" também é o verbo dos botões ("Zerei este jogo"): esse fica
        linhas += [n for n in arquivo.read_text("utf-8").splitlines() if re.search(r"Zerei(?!!?\"| este jogo)|[Zz]erei[-.]", n)]
        assert not linhas, f"{arquivo.name}: {linhas}"


@pytest.mark.skipif(not (RAIZ / "README.md").exists(), reason="o LEIA-ME não vai dentro do AppImage")
def test_imagens_do_leia_me_existem():
    imagens = re.findall(r'src="([^"]+)"', (RAIZ / "README.md").read_text("utf-8"))
    assert len(imagens) >= 7 and all((RAIZ / i).is_file() for i in imagens)


@pytest.mark.skipif(not (RAIZ / "README.md").exists(), reason="o LEIA-ME não vai dentro do AppImage")
def test_leia_me_so_cita_o_que_existe():
    texto = (RAIZ / "README.md").read_text("utf-8")
    for citado in re.findall(r"`((?:empacotar|\.github|qml|regras|fontes|recursos|vendor)/[^` ]*)`", texto):
        assert (RAIZ / citado).exists(), citado
    pacotes = {".github/workflows/windows.yml": "Masterizando-Games-Instalador.exe", ".github/workflows/appimage.yml": "Masterizando-Games-x86_64.AppImage",
               ".github/workflows/android.yml": "Masterizando-Games-Android.apk"}
    for montagem, arquivo in pacotes.items():
        assert (RAIZ / montagem).exists() and f"/releases/latest/download/{arquivo})" in texto
    titulos = {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in re.findall(r"^#+ (.+)$", texto, re.M)}
    assert set(re.findall(r'(?:\]\(|href=")#([^)"]+)', texto)) <= titulos       # os atalhos da página levam a algum lugar


@pytest.mark.telas
@pytest.mark.parametrize("largura, contando", [(1160, False), (900, False), (1380, True), (1080, True), (899, False), (1010, True)])
def test_nome_no_topo_cabe_inteiro(janela, sem_avisos, largura, contando):
    j = sem_avisos(janela)
    if contando:
        j.ponte.startStopwatch(j.jogos["playing"])
    j.pedir("tamanho", {"w": largura, "h": 700})
    j.esperar(200)
    nome = next(i for i in j.itens() if i.objectName() == "nomeDoApp")
    cabe = largura >= (1080 if contando else 900)                      # menor que isso, só as iniciais
    assert nome.property("text") == ("Masterizando\nGames" if cabe else "MG") and nome.isVisible() and nome.width() >= nome.implicitWidth() - 1


@pytest.mark.telas
def test_barra_do_topo_cabe_em_qualquer_largura(janela, sem_avisos):
    j = sem_avisos(janela)
    ruins = []
    for contando in (False, True):
        if contando:
            j.ponte.startStopwatch(j.jogos["playing"])
            j.svc._watch["seconds"] = 360000                           # 100 horas: o relógio mais largo
        for largura in (800, 860, 1000, 1100, 1260, 1450, 1460, 1660):       # onde a barra troca de arrumação
            j.pedir("tamanho", {"w": largura, "h": 700})
            j.esperar(80)
            topo = next(i for i in j.itens() if i.objectName() == "topo")
            fim = max(i.x() + i.width() for i in topo.childItems() if i.isVisible())
            if fim > topo.width() + 1:
                ruins.append((contando, largura, round(fim - topo.width())))
    j.ponte.discardStopwatch()
    assert ruins == []


MEDIR = """
import os, sys
import conftest
os.environ["QT_SCALE_FACTOR"] = "1.25"
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
import ponte
from janela import Janela
original = ponte.CoverProvider.requestImage
def anotar(self, ident, size, pedido):
    raio, desfoque = ident.split("/")[:2]
    print("PEDIDO", desfoque, round(float(raio) * pedido.width()), pedido.height(), flush=True)
    return original(self, ident, size, pedido)
ponte.CoverProvider.requestImage = anotar
j = Janela(conftest.CASA / "app", True)
j.pedir("ir", {"page": "library", "params": {}})
def prontas():
    return [i for i in j.itens() if i.metaObject().className().startswith("Capa_QML") and i.property("temImagem")]
vistas = []
while len(vistas) < 100 and not (len(vistas) > 4 and vistas[-1] and len(set(vistas[-4:])) == 1):
    j.esperar(100)                        # até as capas pararem de aparecer: num computador ocupado demora mais
    vistas.append(len(prontas()))
for i in prontas():
    print("CAPA", "0", "0", round(round(i.height()) * 1.25), flush=True)
os._exit(0)
"""


@pytest.mark.telas
def test_a_imagem_da_capa_acompanha_a_ampliacao_da_tela():
    """Com a tela em 125%, a imagem pedida é 1,25 vez maior que a capa na tela."""
    saida = subprocess.run([sys.executable, "-B", "-c", MEDIR], cwd=RAIZ, capture_output=True, text=True, timeout=60,
                           env={**os.environ, "PYTHONPATH": os.pathsep.join([*map(str, (RAIZ, RAIZ / "vendor", RAIZ / "testes")),
                                                                             os.environ.get("PYTHONPATH", "")])})
    linhas = [linha.split() for linha in saida.stdout.splitlines()]
    na_tela, pedidas = ({tuple(p[1:]) for p in linhas if p and p[0] == tipo} for tipo in ("CAPA", "PEDIDO"))
    assert na_tela, saida.stdout + saida.stderr[-1500:]
    assert na_tela <= pedidas, (na_tela, pedidas)


def test_canto_da_imagem_e_cortado_e_liso(tmp_path):
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QColor, QImage

    import ponte
    lisa = QImage(200, 100, QImage.Format.Format_RGB32)
    lisa.fill(QColor("#c03060"))
    lisa.save(str(tmp_path / "a.png"))
    feita = ponte.CoverProvider(tmp_path).requestImage("0.2/0/a.png", None, QSize(200, 100))
    assert feita.pixelColor(100, 50) == QColor("#c03060") == feita.pixelColor(1, 1)
    assert feita.pixelColor(197, 97).alpha() == 0                      # só o canto de baixo, à direita, é cortado
    borda = {feita.pixelColor(x, y).alpha() for x in range(160, 200) for y in range(60, 100)} - {0, 255}
    assert borda                                                       # meios-tons na diagonal, sem degraus
    inteira = ponte.CoverProvider(tmp_path).requestImage("0/0/a.png", None, QSize(200, 100))
    assert inteira.pixelColor(199, 99) == QColor("#c03060")


def test_foco_escolhe_a_parte_de_cima_da_capa(tmp_path):
    """Capa em pé num lugar deitado: sem pedir nada aparece o meio; com foco 0, o topo."""
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QColor, QImage

    import ponte
    faixas = QImage(100, 300, QImage.Format.Format_RGB32)
    cores = ("#c03030", "#30c030", "#3030c0")
    for y in range(300):
        for x in range(100):
            faixas.setPixelColor(x, y, QColor(cores[y // 100]))
    faixas.save(str(tmp_path / "a.png"))

    def meio(fim):
        return ponte.CoverProvider(tmp_path).requestImage("0/0/a.png" + fim, None, QSize(100, 100)).pixelColor(50, 50).name()
    assert [meio(f) for f in ("?foco=0", "", "?foco=1", "?foco=9")] == [cores[0], cores[1], cores[2], cores[2]]
    assert ponte.CoverProvider(tmp_path).requestImage("0/0/a.png?foco=x", None, QSize(100, 100)).isNull()
