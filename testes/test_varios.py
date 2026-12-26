"""Mudar vários jogos de uma vez: todos ou nenhum, e um só Desfazer."""
import pytest

import store
from apoio import consulta, jogo, so_no_computador


def tudo(s):
    return [consulta(s, f"SELECT * FROM {t} ORDER BY 1") for t in ("games", "up_next", "activity", "achievements")]


@pytest.fixture
def quatro(s):
    ids = [jogo(s, "A", "backlog", console="PC", genre="RPG", subgenre="Tático"),
           jogo(s, "B", "backlog", console="PS5"),
           jogo(s, "C", "wishlist", genre="Luta"),
           jogo(s, "D", "played", finished_on="05/01/2024", hundred="1")]
    for g in ids[:3]:
        s.queue_add(g)
    return ids


def test_muda_so_o_que_foi_pedido_e_desfaz_tudo_igual(s, quatro):
    antes = tudo(s)
    r = s.update_many(quatro, {"status": "played", "console": "ps5", "genre": "", "subgenre": ""})
    assert r["changed"] == 4 and r["created"] == []
    assert consulta(s, "SELECT status, console, genre, finished_on FROM games ORDER BY id") == [
        ("played", "PS5", "RPG", None), ("played", "PS5", None, None), ("played", "PS5", "Luta", None),
        ("played", "PS5", None, "2024-01-05")]
    assert s.queue() == []
    assert s.undo_many(r["undo"]) == 4
    assert tudo(s) == antes                      # inclusive a ordem dos próximos e a data da última alteração


def test_data_de_hoje_so_quando_pedida_e_so_nas_vazias(s, quatro):
    s.update_many(quatro, {"status": "dropped"}, dates=True)
    assert consulta(s, "SELECT finished_on FROM games ORDER BY id") == [(store.today_iso(),)] * 3 + [("2024-01-05",)]


def test_genero_novo_tira_o_subgenero_que_nao_combina(s, quatro):
    r = s.update_many(quatro[:2], {"genre": "Corrida", "subgenre": "Kart inventado"})
    assert consulta(s, "SELECT genre, subgenre FROM games ORDER BY id LIMIT 2") == [("Corrida", "Kart inventado")] * 2
    assert "Kart inventado" in [c["value"] for c in r["created"]]
    s.update_many(quatro[:2], {"genre": "Luta"})
    assert consulta(s, "SELECT genre, subgenre FROM games ORDER BY id LIMIT 2") == [("Luta", None)] * 2


@pytest.mark.parametrize("ids, campos, motivo", [
    ([], {"status": "played"}, "pelo menos um"), ([1], {}, "o que mudar"), ([1], {"name": "X", "score": 3}, "o que mudar"),
    ([1], {"subgenre": "Tático"}, "gênero antes"), ([1, 2], {"status": "inventada"}, "Situação inválida"),
    ([1, 2, 999], {"console": "PC"}, None)])
def test_erro_nao_muda_nenhum(s, quatro, ids, campos, motivo):
    antes = tudo(s)
    with pytest.raises(ValueError, match=motivo):
        s.update_many(ids, campos)
    assert tudo(s) == antes


def test_jogo_que_ja_estava_assim_nao_e_tocado(s, quatro):
    antes = consulta(s, "SELECT * FROM games WHERE id = ?", quatro[1])
    r = s.update_many(quatro[:2], {"console": "PS5"})
    assert r["changed"] == 1 and consulta(s, "SELECT * FROM games WHERE id = ?", quatro[1]) == antes


def test_desfazer_respeita_o_que_mudou_depois(s, quatro):
    r = s.update_many(quatro[:3], {"status": "playing", "console": "Switch"})
    s.quick_status(quatro[0], "played")
    s.update_game(quatro[1], {"console": "PC", "review": "escrita depois"})
    s.delete_game(quatro[2])
    assert s.undo_many(r["undo"]) == 1
    assert consulta(s, "SELECT status, console, review FROM games ORDER BY id LIMIT 2") == [
        ("played", "Switch", None), ("backlog", "PC", "escrita depois")]


@pytest.mark.telas
@pytest.mark.parametrize("vista", ["grid", "table"])
@so_no_computador
def test_pela_tela(janela, sem_avisos, vista):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(janela)
    j.ponte.setUi("view", vista)
    j.pedir("ir", {"page": "library", "params": {}})
    j.pedir("args", {"status": "backlog"})
    j.esperar(300)
    antes = tudo(j.svc)

    def marcados():
        return next(i for i in j.itens() if i.metaObject().className().startswith("Biblioteca_QML")).property("quantosEscolhidos")

    QTest.keyClick(j.janela, Qt.Key.Key_Down)
    QTest.keyClick(j.janela, Qt.Key.Key_Space)         # o espaço já começa a escolher
    j.esperar(100)
    assert marcados() == 1
    j.clicar("Escolher todos (4)")
    assert marcados() == 4
    j.pedir("args", {"status": "backlog", "genre": "RPG"})
    j.esperar(200)
    assert marcados() == 1                             # um filtro nunca deixa jogo escolhido fora da vista
    j.pedir("args", {"status": "backlog"})
    j.esperar(200)
    j.clicar("Escolher todos (4)")
    j.clicar("Mudar…")
    janela_de_mudar = next(i for i in j.itens() if i.metaObject().className().startswith("Situacoes_QML") and i.isVisible())
    janela_de_mudar.escolhida.emit("dropped")
    j.esperar(100)
    j.clicar("Mudar 4 jogos")
    j.esperar(300)
    assert consulta(j.svc, "SELECT COUNT(*), SUM(finished_on IS NULL) FROM games WHERE status = 'dropped'") == [(8, 4)]
    assert marcados() == 0                             # saíram desta aba
    j.clicar("Desfazer")
    assert tudo(j.svc) == antes
    QTest.keyClick(j.janela, Qt.Key.Key_Escape)
    j.esperar(100)
    assert j.aberta("Biblioteca") and not any(
        i.isVisible() and str(i.property("text") or "").startswith("Escolher todos") for i in j.itens())
