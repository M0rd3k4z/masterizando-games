"""Abrir o app quando já existe um aberto."""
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
        nome = str(tmp_path / f"soquete-{len(processos)}")
        codigo = ("import sys, time, socket\n"
                  "s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]); s.listen(); print('pronto', flush=True)\n"
                  "c, _ = s.accept(); c.recv(99); c.sendall(sys.argv[2].encode()); time.sleep(20)")
        p = subprocess.Popen([sys.executable, "-c", codigo, nome, resposta], stdout=subprocess.PIPE)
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


def test_ninguem_aberto(tmp_path):
    assert nativo._hand_over(str(tmp_path / "ninguem"), 200) == ""


def test_mensagem_serve_para_travado_e_para_versao_anterior():
    assert "não respondeu" in nativo.ALREADY_OPEN
    assert "travada" in nativo.ALREADY_OPEN and "versão anterior" in nativo.ALREADY_OPEN
