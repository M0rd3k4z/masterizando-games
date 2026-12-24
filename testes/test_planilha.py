"""Exportar e importar a planilha."""
import datetime

import openpyxl
import pytest

import backup
from apoio import consulta, jogo, nomes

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


def gemeos(s, *consoles, situacao="played"):
    fim = {"finished_on": "10/02/2026"} if situacao == "played" else {}
    return [jogo(s, "Duplo", situacao, console=c, review=f"no {c}", **fim) for c in consoles]


def test_mesmo_nome_em_dois_consoles(novo, planilha):
    """Cada um com a sua rejogada, o seu lugar nos favoritos e nos Próximos."""
    origem, destino = novo("origem"), novo("destino")
    ps5, switch = gemeos(origem, "PS5", "Switch")
    origem.add_favorite(switch)
    origem.add_replay(ps5, {"started_on": "01/04/2026", "finished_on": "05/04/2026"})
    _pc, xbox = gemeos(origem, "PC", "Xbox One", situacao="backlog")
    origem.queue_add(xbox)
    previa = importar(destino, planilha(origem))
    assert previa["warnings"] == []
    for s in (origem, destino):
        assert consulta(s, "SELECT console, status, review FROM games ORDER BY console") == [
            ("PC", "backlog", "no PC"), ("PS5", "played", "no PS5"), ("Switch", "played", "no Switch"),
            ("Xbox One", "backlog", "no Xbox One")]
        for tabela, console in (("top10", "Switch"), ("replays", "PS5"), ("up_next", "Xbox One")):
            assert consulta(s, f"SELECT g.console FROM {tabela} t JOIN games g ON g.id = t.game_id") == [(console,)]


@pytest.mark.parametrize("manda", [False, True])
@pytest.mark.parametrize("na_planilha", [("PS5", "Switch"), ("Switch", "PS5")])
def test_o_console_que_falta_entra_sem_mexer_no_outro(novo, planilha, na_planilha, manda):
    origem, minha = novo("origem"), novo("minha")
    gemeos(origem, *na_planilha)
    minha_ps5, = gemeos(minha, "PS5")
    importar(minha, planilha(origem), manda)
    assert consulta(minha, "SELECT id, console, review FROM games ORDER BY console") == [
        (minha_ps5, "PS5", "no PS5"), (minha_ps5 + 1, "Switch", "no Switch")]


def test_linha_repetida_de_verdade_continua_sendo_engano(s, tmp_path):
    livro = openpyxl.Workbook()
    livro.active.append(["Jogo", "Console", "Finalizado", "Nota"])
    livro.active.append(["Aurora", "PS5", "10/02/2026", 7])
    livro.active.append(["aurora", "PS5", "10/02/2026", 3])
    livro.save(tmp_path / "manual.xlsx")
    previa = importar(s, tmp_path / "manual.xlsx")
    assert consulta(s, "SELECT name, score FROM games") == [("Aurora", 7)]
    assert "mais de uma vez" in previa["warnings"][0]


def test_unico_na_planilha_atualiza_o_jogo_que_ja_existe(novo, planilha):
    """Comportamento de sempre: com um só jogo de cada lado, é o mesmo jogo, mesmo sem o console."""
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026", score="8")
    jogo(minha, "Aurora", console="PS5")
    importar(minha, planilha(origem))
    assert consulta(minha, "SELECT status, console, score FROM games") == [("played", "PS5", 8)]


def test_texto_que_comeca_com_igual(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    a = jogo(origem, "=1+1 Jogo", "played", finished_on="10/02/2026", console="=Console", genre="=Gênero",
             review="=opinião")
    origem.add_favorite(a)
    origem.add_achievement("=conquista", "01/01/2026")
    origem.save_profile("Pessoa Inventada", "=recado")
    importar(destino, planilha(origem))
    assert retrato(destino) == retrato(origem)
    assert nomes(destino) == ["=1+1 Jogo"] and destino.profile()["note"] == "=recado"


def test_caractere_invisivel_nao_impede_exportar(novo, planilha):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "Aurora", "played", review="texto\x0b colado\x00")
    origem.add_achievement("mar\x08co", "01/01/2026")
    origem.save_profile("Pessoa Inventada", "reca\x08do")
    importar(destino, planilha(origem))
    assert consulta(destino, "SELECT name, review FROM games") == [("Aurora", "texto colado")]
    assert consulta(destino, "SELECT title FROM achievements") == [("marco",)]


@pytest.mark.parametrize("condicao, fez", [
    ("História, faltou pouco para 100%", 0), ("Não platinei", 0), ("Quase 100%", 0), ("História sem platina", 0),
    ("Quero platinar", 0), ("Platina? Não", 0), ("Platina: falta um troféu", 0), ("História", 0), ("História 1100%", 0),
    ("100% das conquistas", 1), ("Platina", 1), ("PLATINADO", 1), ("História + 100 %", 1),
    ("Não usei guia, platinei", 1), ("História e platina", 1)])
def test_so_vira_100_quando_o_texto_afirma(novo, planilha, condicao, fez):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026", completion=condicao)
    importar(destino, planilha(origem))
    assert consulta(destino, "SELECT hundred, completion FROM games") == [(fez, condicao)]
    assert len(consulta(destino, "SELECT 1 FROM achievements")) == fez


def test_zerado_pela_importacao_sai_dos_proximos(novo, planilha):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora", "played", finished_on="10/02/2026")
    minha.queue_add(jogo(minha, "Aurora"))
    minha.queue_add(jogo(minha, "Bruma"))
    importar(minha, planilha(origem))
    assert [(j["name"], j["queuePos"]) for j in minha.queue()] == [("Bruma", 1)]


@pytest.mark.parametrize("escrito, horas", [
    (12, 12), (12.5, 12.5), (300, 300), ("12", 12), ("12h30", 12.5), (0.5, 12), (1.5208333333, 36.5),
    (datetime.time(12, 30), 12.5), (datetime.timedelta(hours=69), 69)])
def test_numero_na_coluna_tempo_sao_horas(s, tmp_path, escrito, horas):
    livro = openpyxl.Workbook()
    livro.active.append(["Jogo", "Console", "Finalizado", "Tempo"])
    livro.active.append(["Aurora", "PS5", "10/02/2026", escrito])
    livro.save(tmp_path / "manual.xlsx")
    importar(s, tmp_path / "manual.xlsx")
    assert consulta(s, "SELECT playtime_seconds FROM games") == [(round(horas * 3600),)]
