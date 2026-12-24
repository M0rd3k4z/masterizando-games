"""Cliques e avisos, cada teste com a sua própria janela."""
import pytest

from apoio import bug, consulta

pytestmark = pytest.mark.telas


def test_tema_claro_tabela_e_janelinhas(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("tema", {"tema": "light"})
    j.pedir("ui", {"nome": "view", "valor": "table"})
    for pagina in ("library", "home", "stats", "retro", "settings"):
        j.pedir("ir", {"page": pagina, "params": {}})
        j.esperar()
    for acao, valor in (("sugerir", None), ("atalhos", None), ("zerar", {"id": j.jogos["playing"]})):
        j.pedir(acao, valor)
        j.esperar()


def test_clique_no_botao_retrospectiva(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "stats", "params": {}})
    j.esperar(200)
    j.clicar("Retrospectiva")
    assert j.aberta("Retrospectiva")


# ------------------------------------------------------- defeitos conhecidos
@bug(3)
def test_falha_da_copia_automatica_aparece_na_tela(janela, tmp_path, monkeypatch):
    pasta = tmp_path / "hd"
    pasta.mkdir()
    janela.svc.set_auto_backup(str(pasta), True)
    avisos = []
    janela.ponte.notice.connect(lambda *a: avisos.append(a))

    def falhar(*_a, **_k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(janela.svc, "make_backup", falhar)
    janela.ponte.run_background_tasks()
    janela.esperar(500)
    assert avisos


@bug(13)
def test_desfazer_nao_apaga_o_que_foi_escrito_depois(janela):
    alvo = janela.jogos["playing"]
    janela.ponte.quickStatus(alvo, "dropped")
    janela.ponte.updateGame(alvo, {"drop_reason": "motivo escrito em seguida"})
    janela.esperar()
    janela.clicar("Desfazer")
    assert consulta(janela.svc, "SELECT status, drop_reason FROM games WHERE id = ?", alvo) == [
        ("playing", "motivo escrito em seguida")]
