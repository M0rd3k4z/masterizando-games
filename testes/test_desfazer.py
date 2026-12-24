"""Desfazer uma mudança rápida de situação: volta só o que ela mudou."""
import pytest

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
