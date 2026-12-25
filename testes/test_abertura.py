"""Abrir o app quando já existe um aberto."""
import os
import subprocess
import sys

import pytest

import nativo

pytestmark = pytest.mark.telas


@pytest.fixture
def aberto(tmp_path):
    """Um app de mentira, noutro processo, que aceita a conversa e responde o que for pedido (ou nada)."""
    processos = []

    def abrir(resposta):
        nome = f"zerei-teste-{os.getpid()}-{tmp_path.name}-{len(processos)}"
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
