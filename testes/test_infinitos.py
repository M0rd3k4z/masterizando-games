"""Jogos infinitos (futebol, basquete...): ficam à parte, e nenhum número dos outros jogos muda por causa deles."""
import io
from datetime import date, timedelta

import openpyxl
import pytest

import catalog
import spreadsheet
import store
from apoio import consulta, jogo
from janela import Janela

HOJE = date.today()
ANO = str(HOJE.year)


def biblioteca(s):
    """Jogos com fim, de sobra para as frases, as médias e os recordes terem o que dizer."""
    for n in range(8):
        dia = date(HOJE.year - 1, n + 1, 10 + n)
        jogo(s, f"Zerado {n}", "played", console="PS5", genre=("RPG", "Ação")[n % 2], score=str(5 + n % 5), playtime=f"{5 + n}h",
             started_on=(dia - timedelta(n)).strftime("%d/%m/%Y"), finished_on=dia.strftime("%d/%m/%Y"), difficulty="C")
    jogo(s, "Andando", "playing", playtime="4h", started_on=HOJE.strftime("%d/%m/%Y"))
    jogo(s, "Largado", "dropped", playtime="30min", finished_on=f"05/06/{HOJE.year - 1}")
    for n in range(3):
        jogo(s, f"Na fila {n}", "backlog", estimate="12h")


def infinito(s, nome="Futebol Inventado", horas=300, **campos):
    alvo = jogo(s, nome, "endless", genre="Esporte", score="11", playtime=f"{horas}h", started_on=f"01/03/{HOJE.year - 1}", **campos)
    s.add_time(alvo, {"h": "9", "m": "0", "s": "0", "day": HOJE.strftime("%d/%m/%Y")})
    return alvo


def sem_ids(x):
    """O que as telas mostram, sem a parte que é só dos infinitos."""
    if isinstance(x, dict):
        return {k: sem_ids(v) for k, v in x.items() if k not in ("infinitos", "endless")}
    return [sem_ids(v) for v in x] if isinstance(x, list) else x


@pytest.mark.parametrize("ano", ["", ANO, str(HOJE.year - 1)])
def test_nenhum_numero_dos_outros_jogos_muda(s, ano):
    biblioteca(s)
    def tudo():
        return sem_ids({"stats": s.stats(ano), "inicio": s.home(), "retro": s.retrospective(ano or ANO), "ano": s.year_summary(ano),
                        "onda": s.ritmo(ano or ANO), "todos": s.library({}), "do ano": s.library({"ano": ano or ANO}),
                        "jogo": [s.game(i)["story"] for i, in consulta(s, "SELECT id FROM games WHERE status != 'endless'")]})
    antes = tudo()
    infinito(s)
    infinito(s, "Basquete Inventado", 90)
    assert tudo() == antes


def test_os_infinitos_tem_os_seus_numeros(s):
    biblioteca(s)
    alvo = infinito(s)
    jogo(s, "Basquete Inventado", "endless")
    x = s.stats(ANO)["story"]["infinitos"]
    assert x["titulo"].startswith(f"Em {ANO}, você passou ") and x["titulo"].endswith(" nos jogos infinitos.")
    assert x["tempo"]["titulo"] == "Futebol Inventado é o infinito que mais toma o seu tempo."
    primeira, segunda = x["tempo"]["linhas"]
    assert (primeira["nome"], primeira["destaque"], primeira["total"]) == ("Futebol Inventado", True, "309h ao todo")
    assert (segunda["nome"], segunda["tempo"], segunda["destaque"]) == ("Basquete Inventado", "0h", False)
    assert x["jogatinas"]["titulo"] == "Foi uma jogatina até agora."
    assert x["jogatinas"]["fatos"][1]["valor"] == "9h" and "Futebol Inventado" in x["jogatinas"]["fatos"][1]["extra"]
    todos = s.stats()["story"]["infinitos"]
    assert todos["titulo"] == "Você passou 309 horas nos jogos infinitos."
    passado = s.stats(str(HOJE.year - 1))["story"]["infinitos"]
    assert passado["tempo"]["titulo"] == "Futebol Inventado foi o seu jogo infinito."
    assert passado["meses"]["linhas"][0]["jogos"] == "" and len(passado["meses"]["linhas"]) == 12      # só se jogou de março em diante
    assert "Você joga desde 01/03/" in s.game(alvo)["story"] and "A última jogatina foi hoje." in s.game(alvo)["story"]


def test_sem_infinitos_a_parte_deles_vem_vazia(s):
    biblioteca(s)
    assert s.stats(ANO)["story"]["infinitos"] == {} and s.home()["infinitos"] == []


def test_sem_data_de_comeco_o_tempo_antigo_nao_cai_todo_em_hoje(s):
    jogo(s, "Futebol Inventado", "endless", playtime="200h")
    x = s.stats(ANO)["story"]["infinitos"]
    assert x["titulo"] == f"Em {ANO}, você ainda não jogou nenhum dos seus infinitos."
    assert x["tempo"]["linhas"][0]["total"] == "200h ao todo"


def test_aba_propria_na_biblioteca(s):
    biblioteca(s)
    infinito(s)
    todos, deles = s.library({"ano": ANO}), s.library({"ano": ANO, "status": "endless"})
    assert "Futebol Inventado" not in [g["name"] for g in todos["games"]] and todos["counts"]["endless"] == 1
    assert [g["name"] for g in deles["games"]] == ["Futebol Inventado"] and deles["story"] == "1 infinito, 309 horas até agora."
    assert [g["name"] for g in s.library({"q": "futebol"})["games"]] == ["Futebol Inventado"]      # procurar acha em qualquer lugar
    assert s.library({"q": "futebol"})["allCount"] == 1


def test_cronometro_e_diario(s):
    alvo = jogo(s, "Futebol Inventado", "endless")
    s.start_stopwatch(alvo)
    s.discard_stopwatch()
    s.add_time(alvo, {"h": "2", "m": "0", "s": "0", "day": HOJE.strftime("%d/%m/%Y")})
    assert [(e["what"], e["name"]) for e in s.diary({})["entries"]] == [("Jogou", "Futebol Inventado")]
    carta, = s.home()["infinitos"]
    assert (carta["name"], carta["esteAno"], carta["quando"]) == ("Futebol Inventado", "2h", "jogou hoje")


def test_em_aberto_continua_de_um_ano_para_o_outro_ate_finalizar(s):
    """Nem a virada do ano, nem muito tempo sem jogar tiram o jogo do Início: quem decide é a pessoa."""
    alvo = jogo(s, "Futebol Inventado", "endless", playtime="80h", started_on=f"01/02/{HOJE.year - 1}")
    with s.db() as db:
        store.set_setting(db, "ano_aberto", str(HOJE.year - 1))
        db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (f"{HOJE.year - 1}-02-20T12:00:00+00:00", alvo))
        db.commit()
    assert [g["id"] for g in s.home()["infinitos"]] == [alvo]
    for ano in (ANO, str(HOJE.year - 1)):
        assert [x["nome"] for x in s.stats(ano)["story"]["infinitos"]["tempo"]["linhas"]] == ["Futebol Inventado"]
    assert [g["id"] for g in s.library({"status": "endless", "ano": ANO})["games"]] == [alvo]
    s.finalizar(alvo, {"finished_on": f"31/12/{HOJE.year - 1}"})
    assert s.home()["infinitos"] == []


def test_zerado_que_vira_infinito_sai_das_contas_e_da_para_desfazer(s):
    biblioteca(s)
    alvo = jogo(s, "Futebol Inventado", "played", playtime="100h", finished_on=f"10/10/{HOJE.year - 1}", score="11")
    antes = s.stats(str(HOJE.year - 1))
    _r, ficha = s.quick_status(alvo, "endless")
    assert s.stats(str(HOJE.year - 1))["counts"]["played"] == antes["counts"]["played"] - 1
    s.undo_quick_status(ficha)
    assert s.stats(str(HOJE.year - 1)) == antes


def test_a_virada_do_ano_separa_as_horas_deles_tambem(s, monkeypatch):
    alvo = infinito(s, horas=50)
    with s.db() as db:
        store.set_setting(db, "ano_aberto", str(HOJE.year - 1))
        db.execute("DELETE FROM settings WHERE key LIKE 'virada_%'")
        db.commit()
    s.passar_o_ano()
    (foto,), = consulta(s, "SELECT value FROM settings WHERE key = ?", f"virada_{ANO}")
    assert str(alvo) in foto


def test_planilha_vai_e_volta(s, novo):
    infinito(s)
    with s.db() as db:
        dados = spreadsheet.export_workbook(db)
    assert "Infinitos" in openpyxl.load_workbook(io.BytesIO(dados)).sheetnames
    outro = novo("outra")
    with outro.db() as db:
        spreadsheet.run_import(db, spreadsheet.read_workbook(io.BytesIO(dados)))
        db.commit()
    assert consulta(outro, "SELECT name, status, playtime_seconds FROM games") == [("Futebol Inventado", "endless", 309 * 3600)]
    assert catalog.STATUSES["endless"] == "Infinito"


def test_finalizado_fica_no_ano_em_que_terminou(s):
    biblioteca(s)
    velho = jogo(s, "Futebol 26", "endless", playtime="120h", started_on=f"01/03/{HOJE.year - 1}")
    novo_ = infinito(s, "Futebol 27")
    passado = str(HOJE.year - 1)
    antes = {"zerados": s.stats(passado)["counts"]["played"], "estado": consulta(s, "SELECT * FROM games WHERE id = ?", velho)}
    r, ficha = s.finalizar(velho, {"finished_on": f"31/12/{passado}", "playtime": "120:00:00", "score": "9", "review": "Até o próximo."})
    assert r["game"]["statusLabel"] == "Infinito (finalizado)" and r["game"]["story"] == f"Você jogou de 01/03/{passado} a 31/12/{passado}."
    # some do Início e do ano novo, e continua no ano dele
    assert [g["id"] for g in s.home()["infinitos"]] == [novo_]
    nomes = lambda ano: [x["nome"] for x in s.stats(ano)["story"]["infinitos"]["tempo"]["linhas"]]      # noqa: E731
    assert nomes(ANO) == ["Futebol 27"] and "Futebol 26" in nomes(passado)
    x = s.stats(passado)["story"]["infinitos"]
    assert x["texto"].startswith("Você finalizou Futebol 26. ")
    linha = next(li for li in x["tempo"]["linhas"] if li["nome"] == "Futebol 26")
    assert (linha["tempo"], linha["total"]) == ("120h", f"finalizado em 31/12/{passado}")
    # na Biblioteca também
    abas = lambda ano: [g["name"] for g in s.library({"status": "endless", "ano": ano})["games"]]      # noqa: E731
    assert abas(ANO) == ["Futebol 27"] and abas(passado) == ["Futebol 26"] and len(abas("todos")) == 2
    # não conta como zerado, e o cronômetro explica o que fazer
    assert s.stats(passado)["counts"]["played"] == antes["zerados"]
    with pytest.raises(ValueError, match="Voltar a jogar"):
        s.start_stopwatch(velho)
    s.undo_quick_status(ficha)
    assert consulta(s, "SELECT * FROM games WHERE id = ?", velho) == antes["estado"]


def test_finalizar_pede_a_data_e_so_vale_para_infinitos(s):
    alvo, outro = jogo(s, "Futebol", "endless"), jogo(s, "Com fim", "playing")
    with pytest.raises(ValueError, match="Informe quando"):
        s.finalizar(alvo, {"finished_on": ""})
    with pytest.raises(ValueError, match="Só dá para finalizar"):
        s.finalizar(outro, {"finished_on": "hoje"})


@pytest.mark.telas
def test_finalizar_pela_tela(tmp_path, sem_avisos):
    j = Janela(tmp_path / "dados", False)
    try:
        sem_avisos(j)
        alvo = jogo(j.svc, "Futebol 26", "endless", playtime="120h")
        j.svc.add_time(alvo, {"h": "1", "m": "0", "s": "0", "day": f"20/12/{HOJE.year - 1}"})
        j.pedir("ir", {"page": "game", "params": {"id": alvo}})
        j.esperar(300)
        j.clicar("Finalizar")
        visiveis = {str(i.property("text")) for i in j.itens() if i.isVisible()}
        assert {"Você finalizou", "Parou de jogar em", f"20/12/{HOJE.year - 1}"} <= visiveis      # a data da última jogatina
        assert not {"Condição de zeramento", "Fiz 100%", "Você zerou"} & visiveis
        j.clicar("Foi no fim de")
        j.clicar("Marcar como finalizado")
        assert consulta(j.svc, "SELECT status, finished_on FROM games") == [("endless", f"{HOJE.year - 1}-12-31")]
        j.clicar("Voltar a jogar")
        assert consulta(j.svc, "SELECT status, finished_on FROM games") == [("endless", None)]
    finally:
        j.fechar()
