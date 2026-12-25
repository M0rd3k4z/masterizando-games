"""Abrir o app quando já existe um aberto."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

import conftest
import desktop
import nativo

pytestmark = pytest.mark.telas


@pytest.fixture
def aberto():
    """Um app de mentira, noutro processo, que aceita a conversa e responde o que for pedido (ou nada)."""
    processos = []

    def abrir(resposta):
        nome = f"zt-{os.getpid()}-{time.monotonic_ns() % 10**8}"        # curto: o endereço inteiro tem limite
        codigo = ("import sys, time\n"
                  "from PySide6.QtCore import QCoreApplication\n"
                  "from PySide6.QtNetwork import QLocalServer\n"
                  "app = QCoreApplication([]); s = QLocalServer(); assert s.listen(sys.argv[1]); print('pronto', flush=True)\n"
                  "s.waitForNewConnection(20000); c = s.nextPendingConnection(); c.waitForReadyRead(5000); c.readAll()\n"
                  "c.write(sys.argv[2].encode()); c.flush(); c.waitForBytesWritten(1000); time.sleep(20)")
        p = subprocess.Popen([sys.executable, "-c", codigo, nome, resposta], stdout=subprocess.PIPE,
                             env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
        processos.append(p)
        p.stdout.readline()
        return nome
    yield abrir
    for p in processos:
        p.kill()
        p.wait()


@pytest.mark.parametrize("resposta, esperado", [(f"{nativo.APP_KEY} 7.0\n", "7.0"), ("", nativo.NO_ANSWER),
                                                ("oi", nativo.NO_ANSWER)])
def test_conversa_com_o_app_aberto(aberto, resposta, esperado):
    assert nativo._hand_over(aberto(resposta), 1000) == esperado


def test_ninguem_aberto():
    assert nativo._hand_over(f"zerei-ninguem-{os.getpid()}", 200) == ""


def test_mensagem_serve_para_travado_e_para_versao_anterior():
    assert "não respondeu" in nativo.ALREADY_OPEN
    assert "travada" in nativo.ALREADY_OPEN and "versão anterior" in nativo.ALREADY_OPEN


# --------------------------------------------------------- dois aplicativos nos mesmos dados
@pytest.fixture
def outro():
    """Roda um trecho noutro processo, espera ele dizer "pronto" e devolve o processo."""
    processos = []

    def rodar(codigo, *args):
        p = subprocess.Popen([sys.executable, "-c", codigo + "\nprint('pronto', flush=True); import time; time.sleep(60)", *map(str, args)],
                             stdout=subprocess.PIPE, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
        processos.append(p)
        assert p.stdout.readline().strip() == b"pronto"
        return p
    yield rodar
    for p in processos:
        p.kill()
        p.wait()


SEGURAR = "import sys, desktop; t = desktop.DataLock(sys.argv[1]); assert t.acquire()"
SEGURAR_COMO_A_1_2 = "import sys; from PySide6.QtCore import QLockFile; t = QLockFile(sys.argv[1]); t.setStaleLockTime(0); assert t.tryLock(100)"


@pytest.mark.parametrize("codigo", [SEGURAR, SEGURAR_COMO_A_1_2], ids=["esta versão", "até a 1.2"])
def test_trava_vale_entre_processos_e_some_com_quem_caiu(outro, tmp_path, codigo):
    arquivo = tmp_path / ".janela.lock"
    dono = outro(codigo, arquivo)
    trava = desktop.DataLock(arquivo)
    assert not trava.acquire()
    dono.kill()
    dono.wait()
    assert arquivo.exists() and trava.acquire()          # a sobra de quem caiu não atrapalha
    assert not desktop.DataLock(arquivo).acquire()
    trava.release()
    assert not arquivo.exists() and desktop.DataLock(arquivo).acquire()


def test_trava_nao_fica_num_arquivo_ja_apagado(tmp_path, monkeypatch):
    """Quem fecha apaga o arquivo; quem abre no mesmo instante não pode ficar com a trava de um arquivo que sumiu."""
    arquivo = tmp_path / ".janela.lock"
    trava, conferir = desktop.DataLock(arquivo), desktop.DataLock._same_file
    respostas = []

    def sumiu_na_primeira(self, aberto):
        if not respostas and not desktop.WINDOWS:
            arquivo.unlink()
        respostas.append(conferir(self, aberto))
        return respostas[-1]
    monkeypatch.setattr(desktop.DataLock, "_same_file", sumiu_na_primeira)
    assert trava.acquire() and respostas[-1] and arquivo.exists()
    assert len(respostas) == (1 if desktop.WINDOWS else 2)


@pytest.fixture
def abrir_app():
    """O aplicativo inteiro, com uma pasta temporária só dele, como acontece no Flatpak."""
    processos = []

    def abrir(pasta, temporaria):
        temporaria.mkdir(exist_ok=True)
        env = {**os.environ, "BACKLOG_DATA_DIR": str(pasta), "TMPDIR": str(temporaria), "PYTHONPATH": os.pathsep.join(sys.path)}
        processos.append(subprocess.Popen([sys.executable, str(Path(nativo.__file__))], env=env))
        return processos[-1]
    yield abrir
    for p in processos:
        p.kill()
        p.wait()


def esperar_no_registro(pasta, texto, segundos=25):
    for _ in range(segundos * 10):
        registro = (pasta / "backlog.log").read_text("utf-8") if (pasta / "backlog.log").exists() else ""
        if texto in registro:
            return registro
        time.sleep(.1)
    raise AssertionError(f"não apareceu: {texto}\n{registro}")


@pytest.mark.skipif(desktop.WINDOWS, reason="no Windows não há pastas temporárias isoladas")
def test_dois_aplicativos_que_nao_se_enxergam_nao_abrem_juntos(abrir_app, tmp_path):
    dados = Path(tempfile.mkdtemp(dir=conftest.CASA)) / "d"           # caminho curto, como o de verdade
    um = abrir_app(dados, tmp_path / "t1")
    esperar_no_registro(dados, " aberto (dados em")
    assert abrir_app(dados, tmp_path / "t2").wait(timeout=25) == 0
    registro = esperar_no_registro(dados, "janela trazida para a frente")
    assert registro.count(" aberto (dados em") == 1 and um.poll() is None
    um.terminate()
    assert um.wait(timeout=15) == 0
    assert not list(dados.glob(".janela*"))


def test_dados_em_uso_por_um_aplicativo_travado_nao_abrem(outro, tmp_path):
    """Antes, depois de alguns segundos ele abria assim mesmo."""
    dados = tmp_path / "d"
    dados.mkdir()
    outro(SEGURAR, dados / ".janela.lock")
    codigo = ("import sys, nativo; from PySide6 import QtWidgets\n"
              "class Caixa: information = staticmethod(lambda _j, _t, texto: print(texto))\n"
              "QtWidgets.QMessageBox = Caixa\n"
              "sys.exit(nativo.main())")
    env = {**os.environ, "BACKLOG_DATA_DIR": str(dados), "PYTHONPATH": os.pathsep.join(sys.path), "PYTHONIOENCODING": "utf-8"}
    fim = subprocess.run([sys.executable, "-c", codigo], env=env, capture_output=True, encoding="utf-8", timeout=40)
    assert fim.returncode == 0 and fim.stdout.strip() == nativo.ALREADY_OPEN, fim
    registro = (dados / "backlog.log").read_text("utf-8")
    assert "Os dados estão em uso por outro aplicativo" in registro and " aberto (dados em" not in registro
    assert not (dados / "capas").exists()


def test_endereco_comprido_demais_fica_so_na_pasta_temporaria(tmp_path):
    assert len(desktop.socket_names("/curta")) == (1 if desktop.WINDOWS else 2)
    assert len(desktop.socket_names("/" + "ã" * 60)) == 1
