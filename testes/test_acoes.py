"""Cliques e avisos, cada teste com a sua própria janela."""
import json
import time

import pytest

from apoio import consulta, png, so_no_computador

pytestmark = pytest.mark.telas


def test_futurista_tabela_e_janelinhas(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("cara", {"cara": "futurista"})
    j.pedir("ui", {"nome": "view", "valor": "table"})
    for pagina in ("library", "home", "stats", "retro", "settings"):
        j.pedir("ir", {"page": pagina, "params": {}})
        j.esperar()
    for acao, valor in (("sugerir", None), ("atalhos", None), ("zerar", {"id": j.jogos["playing"]})):
        j.pedir(acao, valor)
        j.esperar()


def test_clique_no_botao_retrospectiva(janela, sem_avisos, monkeypatch):
    j = sem_avisos(janela)
    j.dia(monkeypatch, f"{time.strftime('%Y')}-12-10")
    j.pedir("ir", {"page": "stats", "params": {}})
    j.esperar(200)
    j.clicar("Retrospectiva")
    assert j.aberta("Retrospectiva")


@pytest.fixture
def com_automatica(janela, tmp_path):
    """Cópia automática ligada e vencida. Devolve a janela, a pasta e a lista de avisos mostrados."""
    pasta = tmp_path / "hd"
    pasta.mkdir()
    janela.svc.set_auto_backup(str(pasta), True)

    def rodar():
        janela.ponte.run_background_tasks()
        janela.esperar(500)
        return json.loads(janela.pedir("avisos"))
    return janela, pasta, rodar


@so_no_computador
def test_copia_automatica_com_disco_cheio_avisa_na_tela(com_automatica, monkeypatch):
    janela, _pasta, rodar = com_automatica

    def falhar(*_a, **_k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(janela.svc, "make_backup", falhar)
    aviso, = rodar()
    assert "não foi feita: acabou o espaço no disco." in aviso
    janela.clicar("Ver ajustes")
    assert janela.aberta("Ajustes")


@so_no_computador
def test_copia_automatica_sem_a_pasta_avisa_na_tela(com_automatica):
    janela, pasta, rodar = com_automatica
    pasta.rmdir()
    aviso, = rodar()
    assert "não foi feita: não encontrei a pasta" in aviso and str(pasta) in aviso


@so_no_computador
def test_copia_automatica_fora_do_prazo_nao_incomoda(com_automatica):
    janela, pasta, rodar = com_automatica
    assert len(rodar()) == 1                      # "Cópia automática da semana salva em..."
    janela.svc.auto_backup_if_due()
    for arquivo in pasta.iterdir():
        arquivo.unlink()
    pasta.rmdir()
    assert len(rodar()) == 1                      # já foi feita nesta semana: nenhum aviso novo


def test_desfazer_nao_apaga_o_que_foi_escrito_depois(janela):
    alvo = janela.jogos["playing"]
    janela.ponte.quickStatus(alvo, "dropped")
    janela.ponte.updateGame(alvo, {"drop_reason": "motivo escrito em seguida", "score": 4})
    janela.svc.set_cover(alvo, janela.svc.save_cover_bytes(png(77)))
    janela.esperar()
    janela.clicar("Desfazer")
    (situacao, motivo, nota, capa, fim), = consulta(
        janela.svc, "SELECT status, drop_reason, score, cover, finished_on FROM games WHERE id = ?", alvo)
    assert (situacao, motivo, nota, fim) == ("playing", "motivo escrito em seguida", 4, None)
    assert (janela.svc.covers_dir / capa).read_bytes() == png(77)


def test_renomear_pela_tela_avisa_que_junta_e_oferece_desfazer(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "settings", "params": {"aba": "dados", "abrir": "avancado"}})
    j.esperar(300)
    luta = {"value": "Luta", "genre": ""}
    j.pedir("prop", {"p": "renomearTipo", "v": "genre"})
    j.pedir("pagina", {"f": "carregarValores"})
    for nome, junta in (("  rpg ", True), ("Luta", False), ("Inédito", False)):
        assert json.loads(j.pedir("pagina", {"f": "jaExiste", "a": [luta, nome]}) or "null") in ((True,) if junta else (None, False))
    antes = consulta(j.svc, "SELECT genre FROM games ORDER BY id")
    j.ponte.renameValue("genre", "Luta", "RPG", "")
    j.esperar()
    assert consulta(j.svc, "SELECT genre FROM games ORDER BY id") != antes
    j.clicar("Desfazer")
    assert consulta(j.svc, "SELECT genre FROM games ORDER BY id") == antes


@pytest.mark.parametrize("largura, colunas", [(1320, 4), (980, 4), (900, 2)])
def test_quadros_e_barras_da_retrospectiva_tem_a_mesma_largura(janela, sem_avisos, largura, colunas):
    j = sem_avisos(janela)
    j.janela.setProperty("minimumWidth", 700)
    j.pedir("tamanho", {"w": largura, "h": 700})
    j.pedir("ir", {"page": "retro", "params": {}})
    j.esperar(250)
    for nome, quantos in (("numero", 4), ("mes", 12)):
        larguras = [i.width() for i in j.itens() if i.objectName() == nome]
        assert len(larguras) == quantos and min(larguras) > 20
        assert max(larguras) - min(larguras) <= 1, larguras


def test_copia_com_imagem_sumida_avisa_na_tela(janela, tmp_path):
    next(janela.svc.covers_dir.iterdir()).unlink()
    janela.ponte.dialog_override = lambda *_: str(tmp_path / "copia.zip")
    janela.ponte.makeBackup()
    janela.esperar()
    avisos = json.loads(janela.pedir("avisos"))
    assert "Cópia salva com 20 jogo(s)" in avisos[0]
    assert avisos[1] == ("Atenção: 1 imagem não foi encontrada na pasta das capas e ficou fora da cópia. "
                         "Os jogos foram todos.")
