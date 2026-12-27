"""O que muda no Windows. Os testes com `finge` rodam em qualquer sistema; os outros, só no Windows de verdade."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import desktop
import erros
import regras.cronometro
import servico

RAIZ = Path(desktop.__file__).parent
so_windows = pytest.mark.skipif(not desktop.WINDOWS, reason="só no Windows")


@pytest.fixture
def finge(monkeypatch):
    monkeypatch.setattr(desktop, "WINDOWS", True)


def test_dados_ficam_na_pasta_do_windows(finge, monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert desktop.default_data_dir() == tmp_path / "BacklogLocal"


@pytest.mark.parametrize("programa, argumentos", [("MasterizandoGames.exe", ["--x"]), ("python.exe", ["-I", "C:/a b/app/nativo.py", "--x"])])
def test_reabrir_aceita_pasta_com_espaco_e_acento(finge, monkeypatch, tmp_path, programa, argumentos):
    """O execv do Windows partiria "João Silva" em dois."""
    exe = str(tmp_path / "João Silva" / programa)
    pedidos = []
    monkeypatch.setattr(sys, "executable", exe)
    monkeypatch.setattr(sys, "argv", ["C:/a b/app/nativo.py", "--x"])
    monkeypatch.setattr(sys, "orig_argv", [exe, "-I", "C:/a b/app/nativo.py", "--x"])
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **_: pedidos.append(cmd))
    monkeypatch.setattr(desktop.os, "_exit", lambda codigo: pedidos.append(codigo))
    desktop.reopen()
    assert pedidos == [[exe, *argumentos], 0]


def test_arquivo_preso_por_outro_programa_e_explicado():
    preso = OSError(13, "em uso")
    preso.winerror = 32
    assert erros.explicar(preso) == "o arquivo está aberto em outro programa"


@pytest.mark.telas
@pytest.mark.parametrize("pronto", [False, True])
def test_ajustes_so_fala_do_menu_quando_a_instalacao_nao_cuida_dele(janela, sem_avisos, pronto):
    j = sem_avisos(janela)
    de_verdade = j.svc.settings_info
    assert de_verdade()["menuReady"] == desktop.WINDOWS
    j.svc.settings_info = lambda: de_verdade() | {"menuReady": pronto}
    j.pedir("ir", {"page": "settings", "params": {"aba": "app"}})
    j.esperar(300)
    titulos = {i.property("titulo") for i in j.itens() if i.isVisible() and i.metaObject().className().startswith("Painel_QML")}
    assert "Sobre" in titulos and ("Menu de aplicativos" in titulos) != pronto, titulos


def test_cronometro_usa_o_relogio_que_para_com_o_computador_suspenso():
    assert servico.Servico._clock is desktop.awake_clock and regras.cronometro.Cronometro._clock is desktop.awake_clock
    antes, comum = desktop.awake_clock(), time.monotonic()
    time.sleep(.3)
    assert abs((desktop.awake_clock() - antes) - (time.monotonic() - comum)) < .1


@so_windows
def test_relogio_do_windows_nao_conta_o_tempo_suspenso():
    import ctypes
    com_suspenso, sem_suspenso = ctypes.c_ulonglong(), ctypes.c_ulonglong()
    ctypes.windll.kernel32.QueryInterruptTime = getattr(ctypes.WinDLL("api-ms-win-core-realtime-l1-1-1.dll"), "QueryInterruptTime")
    ctypes.windll.kernel32.QueryInterruptTime(ctypes.byref(com_suspenso))
    ctypes.windll.kernel32.QueryUnbiasedInterruptTime(ctypes.byref(sem_suspenso))
    assert sem_suspenso.value <= com_suspenso.value + 10_000_000 and abs(desktop.awake_clock() - sem_suspenso.value / 1e7) < 1


@so_windows
def test_chamadas_do_windows_funcionam():
    desktop.prepare_windows()
    desktop.let_other_window_come_forward()
    assert re.fullmatch("[0-9a-f]{12}", desktop.user_key())


@so_windows
def test_aviso_de_erro_aparece_na_tela():
    import ctypes
    import threading
    aviso = threading.Thread(target=desktop.show_error, args=("Masterizando Games - teste do aviso", "Mensagem inventada, com ç e ã."), daemon=True)
    aviso.start()
    janela = 0
    for _ in range(100):
        janela = janela or ctypes.windll.user32.FindWindowW(None, "Masterizando Games - teste do aviso")
        if janela:
            ctypes.windll.user32.PostMessageW(janela, 0x10, 0, 0)       # fechar
        aviso.join(.1)
        if not aviso.is_alive():
            break
    assert janela and not aviso.is_alive()


@pytest.mark.skipif(not (RAIZ / "empacotar").exists(), reason="o instalador não vai dentro do pacote")
def test_instalador_e_programa_combinam():
    instalador = (RAIZ / "empacotar/windows/instalador.iss").read_text("utf-8-sig")
    assert instalador.count(f'AppUserModelID: "{desktop.WINDOWS_APP_ID}"') == 2
    assert "{{B96DCED6-60EA-4302-9E63-CAEF7D382B94}" in instalador           # trocar criaria um segundo Masterizando Games no computador
    apagadas = re.findall(r'Type: filesandordirs; Name: "([^"]+)"', instalador)
    assert set(apagadas) == {r"{app}\app", r"{app}\Lib", r"{app}\DLLs"}       # nunca a pasta dos dados
    assert "[UninstallDelete]" not in instalador


def test_licencas_que_a_tela_promete_vem_no_aplicativo():
    textos = [p.read_text("utf-8") for p in (RAIZ / "recursos").glob("LICENCA-*.txt")]
    for titulo in ("GNU LESSER GENERAL PUBLIC LICENSE", "GNU GENERAL PUBLIC LICENSE", "ISC License"):
        assert any(titulo in t for t in textos), titulo
    assert len(list((RAIZ / "fontes").glob("LICENCA-*OFL.txt"))) == 1


def test_cada_grossura_da_letra_sai_diferente():
    """No Windows, a letra que guarda todas as grossuras num arquivo só saía quase toda na mais fina."""
    codigo = """if True:
        import sys
        from pathlib import Path
        from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter
        app = QGuiApplication([])
        familias = {f for a in Path(sys.argv[1]).glob("*.ttf") for f in QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(a)))}
        assert "Adwaita Sans MG" in familias, familias
        for peso in (300, 400, 500, 600):
            letra = QFont("Adwaita Sans MG"); letra.setPixelSize(40); letra.setWeight(QFont.Weight(peso))
            tela = QImage(600, 60, QImage.Format.Format_Grayscale8); tela.fill(0)
            pintor = QPainter(tela); pintor.setFont(letra); pintor.setPen(QColor("white")); pintor.drawText(5, 45, "Masterizando Games"); pintor.end()
            print(sum(bytes(tela.constBits())))
        """
    ambiente = os.environ | {"QT_QPA_PLATFORM": "windows" if desktop.WINDOWS else "offscreen"}
    saida = subprocess.run([sys.executable, "-c", codigo, str(RAIZ / "fontes" / "computador")], env=ambiente, capture_output=True, text=True, timeout=60)
    assert saida.returncode == 0, saida.stderr
    tinta = [int(n) for n in saida.stdout.split()]
    assert len(tinta) == 4 and all(b > a * 1.06 for a, b in zip(tinta, tinta[1:], strict=False)), tinta
