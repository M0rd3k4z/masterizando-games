"""Desfazer: volta só o que a ação mudou."""
import pytest

import backup
import store
from apoio import consulta, jogo


def tudo(s):
    return [consulta(s, f"SELECT * FROM {t} ORDER BY 1") for t in ("games", "up_next", "activity", "achievements")]


@pytest.mark.parametrize("de, para", [("backlog", "playing"), ("playing", "played"), ("wishlist", "backlog"),
                                      ("played", "backlog"), ("playing", "dropped")])
def test_logo_em_seguida_volta_tudo_como_estava(s, de, para):
    outro = jogo(s, "Outro", "backlog")
    alvo = jogo(s, "Aurora", de, hundred="1", playtime="3h")
    for g in (alvo, outro):
        if g == outro or de in ("backlog", "wishlist"):
            s.queue_add(g)
    antes = tudo(s)
    _resultado, ficha = s.quick_status(alvo, para)
    assert tudo(s) != antes
    s.undo_quick_status(ficha)
    assert tudo(s) == antes


def test_data_corrigida_depois_e_mantida(s):
    alvo = jogo(s, "Aurora", "playing")
    _resultado, ficha = s.quick_status(alvo, "played")
    s.update_game(alvo, {"finished_on": "05/01/2026"})
    s.undo_quick_status(ficha)
    assert consulta(s, "SELECT status, finished_on FROM games") == [("playing", "2026-01-05")]


def test_mudancas_nos_proximos_feitas_depois_ficam(s):
    a, b, c = (jogo(s, n) for n in "ABC")
    s.queue_add(a)
    s.queue_add(b)
    _resultado, ficha = s.quick_status(a, "playing")
    s.queue_add(c)
    s.undo_quick_status(ficha)
    assert [j["name"] for j in s.queue()] == ["A", "B", "C"]


def test_desfazer_antigo_nao_atropela_uma_mudanca_nova(s):
    alvo = jogo(s, "Aurora")
    _resultado, ficha = s.quick_status(alvo, "playing")
    s.quick_status(alvo, "played")
    with pytest.raises(ValueError, match="já mudou de novo"):
        s.undo_quick_status(ficha)
    assert consulta(s, "SELECT status FROM games") == [("played",)]


# ------------------------------------------------- renomear em todos os jogos
def listas(s):
    with s.db() as db:
        return consulta(s, "SELECT id, console, genre, subgenre FROM games"), store.load_taxonomy(db)


@pytest.mark.parametrize("tipo, antigo, novo_nome, genero", [
    ("genre", "Luta", "RPG", ""), ("console", "PS4", "PS5", ""), ("subgenre", "JRPG", "Tático", "RPG"),
    ("genre", "RPG", "Coisa Nova", "")])
def test_desfazer_renomear_separa_de_novo(s, tipo, antigo, novo_nome, genero):
    jogo(s, "A", genre="RPG", subgenre="JRPG", console="PS5")
    jogo(s, "B", genre="Luta", console="PS4")
    jogo(s, "C", genre="RPG", subgenre="Tático", console="PS4")
    antes = listas(s)
    r = s.rename_value(tipo, antigo, novo_nome, genero)
    assert r["changed"] and listas(s) != antes
    copia, = s.backups_dir.glob("backlog-antes-de-renomear-*.db")
    assert backup.check_db(copia) == 3
    assert s.undo_rename(r["undo"]) == r["changed"]
    assert listas(s) == antes


def test_desfazer_renomear_respeita_o_que_mudou_depois(s):
    a, b = jogo(s, "A", genre="Luta"), jogo(s, "B", genre="Luta")
    r = s.rename_value("genre", "Luta", "RPG")
    s.update_game(a, {"genre": "Corrida"})
    s.undo_rename(r["undo"])
    assert consulta(s, "SELECT genre FROM games ORDER BY id") == [("Corrida",), ("Luta",)]


def test_sem_a_copia_nao_renomeia(s, monkeypatch):
    jogo(s, "A", genre="Luta")

    def falhar(*_):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(store, "backup_to", falhar)
    with pytest.raises(OSError):
        s.rename_value("genre", "Luta", "RPG")
    assert consulta(s, "SELECT genre FROM games") == [("Luta",)]
