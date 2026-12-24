"""Exportar e importar a planilha."""
import openpyxl
import pytest

import backup
from apoio import bug, consulta, jogo, nomes

CAMPOS = ("name, status, console, genre, subgenre, started_on, finished_on, playtime_seconds, score, difficulty, "
          "completion, drop_reason, review, hundred, hundred_on, estimate_seconds, interest")


@pytest.fixture
def planilha(tmp_path):
    def exportar(s, nome="p.xlsx"):
        s.export_sheet(tmp_path / nome)
        return tmp_path / nome
    return exportar


def importar(s, arquivo, manda=False):
    previa = s.import_preview(arquivo, overwrite=manda)
    s.import_confirm(previa["token"], overwrite=manda)
    return previa


def biblioteca(s):
    a = jogo(s, "Aurora", "played", console="PS5", genre="RPG", subgenre="JRPG", started_on="01/02/2026",
             finished_on="10/02/2026", playtime="12:34:56", score="9", difficulty="C", completion="História",
             hundred="1", review="Uma linha só")
    jogo(s, "Bruma", "playing", console="Switch", started_on="01/03/2026", playtime="2h")
    jogo(s, "Castelo", "dropped", console="PS5", finished_on="03/03/2026", drop_reason="Repetitivo")
    d = jogo(s, "Deriva", "backlog", estimate="20h", interest="high")
    jogo(s, "Eco", "wishlist")
    s.queue_add(d)
    s.add_favorite(a)
    s.add_replay(a, {"started_on": "01/04/2026", "finished_on": "05/04/2026", "playtime": "8h", "note": "de novo"})
    s.add_achievement("Marco inventado", "01/01/2026")
    s.set_goal("30", 2026)


def retrato(s):
    return {"jogos": consulta(s, f"SELECT {CAMPOS} FROM games ORDER BY name"),
            "favoritos": [f["name"] for f in s.favorites()["slots"] if f.get("id")],
            "fila": [j["name"] for j in s.queue()],
            "rejogadas": consulta(s, "SELECT started_on, finished_on, playtime_seconds, note FROM replays"),
            "conquistas": consulta(s, "SELECT title, achieved_on FROM achievements WHERE kind = 'manual'"),
            "meta": s.goal(2026)}


def test_ida_e_volta(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    biblioteca(origem)
    previa = importar(destino, planilha(origem))
    assert len(previa["new"]) == 5 and previa["warnings"] == []
    assert retrato(destino) == retrato(origem)


def test_importar_a_propria_planilha_nao_muda_nada(s, planilha):
    biblioteca(s)
    antes = retrato(s)
    previa = importar(s, planilha(s), manda=True)
    assert (previa["new"], previa["updated"], previa["unchanged"]) == ([], [], 5)
    assert retrato(s) == antes


def test_previa_nao_grava(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    biblioteca(origem)
    destino.import_preview(planilha(origem))
    assert nomes(destino) == []


def test_so_preenche_o_vazio_a_menos_que_a_planilha_mande(novo, planilha):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026", score="3", console="PS5")
    jogo(minha, "Aurora", "played", finished_on="10/02/2026", score="9")
    arquivo = planilha(origem)
    importar(minha, arquivo)
    assert consulta(minha, "SELECT score, console FROM games") == [(9, "PS5")]
    importar(minha, arquivo, manda=True)
    assert consulta(minha, "SELECT score, console FROM games") == [(3, "PS5")]


def test_guarda_copia_antes_de_importar(novo, planilha):
    origem, minha = novo("origem"), novo("minha")
    biblioteca(origem)
    jogo(minha, "Antigo")
    importar(minha, planilha(origem))
    copia, = minha.backups_dir.glob("backlog-antes-da-importacao-*.db")
    assert backup.check_db(copia) == 1


@pytest.mark.parametrize("dados", [b"", b"texto", b"PK\x03\x04 quebrado"], ids=["vazio", "texto", "quebrado"])
def test_arquivo_ruim_da_mensagem_e_nao_mexe(s, tmp_path, dados):
    jogo(s, "Antigo")
    (tmp_path / "x.xlsx").write_bytes(dados)
    with pytest.raises(ValueError, match="planilha"):
        s.import_preview(tmp_path / "x.xlsx")
    assert nomes(s) == ["Antigo"]


# ------------------------------------------------------- defeitos conhecidos
def test_zerado_sem_data_continua_zerado(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "Sem Data", "played")
    importar(destino, planilha(origem))
    assert consulta(destino, "SELECT status FROM games") == [("played",)]


def test_planilha_antiga_sem_a_coluna_situacao(s, tmp_path):
    livro = openpyxl.Workbook()
    livro.active.append(["Jogo", "Console", "Iniciado", "Finalizado"])
    livro.active.append(["Terminado", "PS5", "01/02/2026", "10/02/2026"])
    livro.active.append(["Em Andamento", "PS5", "01/02/2026", "-"])
    livro.save(tmp_path / "antiga.xlsx")
    importar(s, tmp_path / "antiga.xlsx")
    assert consulta(s, "SELECT name, status FROM games ORDER BY id") == [
        ("Terminado", "played"), ("Em Andamento", "playing")]


def test_textos_longos_mantem_os_paragrafos(novo, planilha):
    texto = "Primeiro.\n\n- um\n- dois  com espaço"
    origem, destino = novo("origem"), novo("destino")
    a = jogo(origem, "Aurora", "played", finished_on="10/02/2026", review=texto)
    jogo(origem, "Castelo", "dropped", finished_on="10/02/2026", drop_reason=texto)
    origem.add_replay(a, {"started_on": "01/04/2026", "finished_on": "05/04/2026", "note": texto})
    arquivo = planilha(origem)
    for s in (destino, origem):                    # numa biblioteca vazia e por cima da própria
        importar(s, arquivo, manda=True)
        assert consulta(s, "SELECT review FROM games WHERE name = 'Aurora'") == [(texto,)]
        assert consulta(s, "SELECT drop_reason FROM games WHERE name = 'Castelo'") == [(texto,)]
        assert consulta(s, "SELECT note FROM replays") == [(texto,)]


@bug(9)
def test_mesmo_nome_em_dois_consoles(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    for console in ("PS5", "Switch"):
        jogo(origem, "Duplo", "played", console=console, finished_on="10/02/2026")
    importar(destino, planilha(origem))
    assert consulta(destino, "SELECT console FROM games ORDER BY console") == [("PS5",), ("Switch",)]


@bug(10)
def test_nome_que_comeca_com_igual(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "=1+1 Jogo", "played", finished_on="10/02/2026")
    importar(destino, planilha(origem))
    assert nomes(destino) == ["=1+1 Jogo"]


@bug(10)
def test_caractere_invisivel_nao_impede_exportar(s, planilha):
    jogo(s, "Aurora", "played", review="texto\x0bcolado")
    try:
        planilha(s)
    except openpyxl.utils.exceptions.IllegalCharacterError as erro:
        raise AssertionError("a exportação falhou") from erro


@bug(11)
@pytest.mark.parametrize("condicao", ["História, faltou pouco para 100%", "Não platinei"])
def test_negacao_nao_vira_100(novo, planilha, condicao):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026", completion=condicao)
    importar(destino, planilha(origem))
    assert consulta(destino, "SELECT hundred FROM games") == [(0,)]


@bug(19)
def test_zerado_pela_importacao_sai_dos_proximos(novo, planilha):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026")
    minha.queue_add(jogo(minha, "Aurora"))
    importar(minha, planilha(origem))
    assert minha.queue() == []


@bug(20)
def test_tempo_12_significa_12_horas(s, tmp_path):
    livro = openpyxl.Workbook()
    livro.active.append(["Jogo", "Console", "Finalizado", "Tempo"])
    livro.active.append(["Aurora", "PS5", "10/02/2026", 12])
    livro.save(tmp_path / "manual.xlsx")
    importar(s, tmp_path / "manual.xlsx")
    assert consulta(s, "SELECT playtime_seconds FROM games") == [(12 * 3600,)]
