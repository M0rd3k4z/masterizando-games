"""Começar do zero: só apaga com a palavra escrita, e só depois de guardar uma cópia que traz tudo de volta."""
import shutil

import pytest

import backup
import molduras
import store
import desktop
from apoio import capas_que_faltam, consulta, jogo, nomes
from test_copia import biblioteca_completa, retrato, sem_espaco

DADOS = ("games", "top10", "achievements", "genre_review", "trash", "up_next", "replays", "sessions", "activity")


def arquivos(s):
    return sorted(p.name for p in s.covers_dir.iterdir())


def cheia(s):
    biblioteca_completa(s)
    s.add_time(jogo(s, "Jogando", "playing"), {"h": "1", "m": "2", "s": "3"})
    s.set_journey("01/01/2020")
    s.save_lists("Console Inventado", "Gênero Inventado", [])
    return s


def test_deixa_tudo_como_recem_instalado(novo):
    minha, nova = cheia(novo("minha")), novo("nova")
    assert minha.settings_info()["canWipe"] and not nova.settings_info()["canWipe"]
    resultado = minha.wipe("LIMPAR")
    assert resultado["games"] == 4
    assert {t: consulta(minha, f"SELECT COUNT(*) FROM {t}") for t in DADOS} == {t: [(0,)] for t in DADOS}
    assert arquivos(minha) == []
    for campo in ("consoles", "genres", "types", "goal", "journeyStart", "total", "canWipe"):
        assert minha.settings_info()[campo] == nova.settings_info()[campo], campo
    jogo(minha, "Primeiro de novo")
    assert nomes(minha) == ["Primeiro de novo"]


def test_a_cara_e_a_copia_automatica_continuam(s, tmp_path):
    cheia(s)
    s.set_ui("cara", "futurista")
    s.set_ui("coverSize", "g")
    s.set_auto_backup(folder=tmp_path, enabled=True)
    s.wipe("LIMPAR")
    assert (s.ui()["cara"], s.ui()["coverSize"]) == ("futurista", "g")
    assert s.settings_info()["autoOn"] and s.settings_info()["autoDir"] == str(tmp_path)


@pytest.mark.parametrize("palavra", ["", None, "sim", "LIMPA", "LIMPAR TUDO"])
def test_sem_a_palavra_certa_nada_acontece(s, palavra):
    antes = retrato(cheia(s))
    with pytest.raises(ValueError, match="escreva LIMPAR"):
        s.wipe(palavra)
    assert retrato(s) == antes and not s.wiped_copy()


def test_aceita_a_palavra_em_minusculas(s):
    cheia(s)
    s.wipe(" limpar ")
    assert nomes(s) == []


def test_trazer_de_volta_devolve_tudo(s):
    antes, imagens = retrato(cheia(s)), arquivos(s)
    s.wipe("LIMPAR")
    jogo(s, "Do recomeço")
    s.undo_restore(s.wiped_copy()["name"])
    assert retrato(s) == antes and arquivos(s) == imagens and capas_que_faltam(s) == 0
    assert list(s.backups_dir.glob("backlog-antes-de-restaurar-*.zip"))      # o recomeço também ficou guardado


def test_cronometro_ligado_vai_para_a_copia_e_zera(s):
    alvo = jogo(s, "Jogando", "playing")
    agora = [100.0]
    s._clock = lambda: agora[0]
    s.start_stopwatch(alvo)
    agora[0] += 90
    s.wipe("LIMPAR")
    assert not s.stopwatch()["active"] and s.setting("stopwatch") is None
    s.undo_restore(s.wiped_copy()["name"])
    assert s.stopwatch()["recovered"] and s.stopwatch_seconds() == 90


def test_vazio_nao_gera_copia_a_toa(s):
    with pytest.raises(ValueError, match="já está vazio"):
        s.wipe("LIMPAR")
    assert not s.wiped_copy()


@pytest.mark.parametrize("onde", ["make_zip", "verify_zip", "restore"])
def test_falha_no_meio_nao_apaga_nada(s, monkeypatch, onde):
    antes, imagens = retrato(cheia(s)), arquivos(s)
    monkeypatch.setattr(backup, onde, sem_espaco)
    with pytest.raises(ValueError, match="Nada foi apagado"):
        s.wipe("LIMPAR")
    assert retrato(s) == antes and arquivos(s) == imagens and not s.wiped_copy()
    assert not list(s.tmp_dir.iterdir())


def test_so_apaga_capa_que_esta_na_copia(s):
    cheia(s)
    solta = s.covers_dir / "solta.png"
    shutil.copy(next(s.covers_dir.iterdir()), solta)
    s.wipe("LIMPAR")
    assert arquivos(s) == ["solta.png"]


def test_guarda_as_ultimas_limpezas(s):
    for n in range(7):
        (s.backups_dir / f"backlog-antes-de-limpar-2026-01-0{n + 1}_000000.zip").write_bytes(b"x")
    store.prune_safety_copies(s.backups_dir)
    assert len(list(s.backups_dir.glob("backlog-antes-de-limpar-*"))) == 5


# ---------------------------------------------------------------- na tela
def peca(j, nome):
    return next(i for i in j.itens() if i.objectName() == nome)


def abrir(j):
    j.pedir("tamanho", {"w": 1320, "h": 880})
    j.pedir("ir", {"page": "settings", "params": {"aba": "dados"}})
    j.esperar(200)
    molduras.abrir(j, next(p for p in molduras.janelinhas(j) if molduras.classe(p).startswith("LimparTudo_")))
    j.esperar(200)


@pytest.mark.telas
def test_o_botao_so_libera_com_a_palavra_e_da_para_desfazer(janela, sem_avisos):
    j = sem_avisos(janela)
    antes = nomes(j.svc)
    abrir(j)
    botao, campo = peca(j, "confirmarLimpar"), peca(j, "palavraLimpar")
    assert campo.hasActiveFocus() or desktop.MOBILE        # no celular o teclado só abre quando a pessoa toca no campo
    for texto in ("", "LIMPA"):
        campo.setProperty("text", texto)
        assert not botao.isEnabled()
        j.clicar_em(botao)
        assert nomes(j.svc) == antes
    campo.setProperty("text", "limpar")
    j.clicar_em(botao)
    j.esperar(300)
    assert nomes(j.svc) == [] and j.aberta("Inicio")
    aviso = j.pedir("avisos")
    assert "o Masterizando Games está vazio" in aviso
    j.ponte.runAction("undoRestore:" + j.svc.wiped_copy()["name"])
    j.esperar(300)
    assert nomes(j.svc) == antes


@pytest.mark.telas
def test_reabrir_a_janelinha_comeca_com_o_campo_vazio(janela, sem_avisos):
    j = sem_avisos(janela)
    abrir(j)
    peca(j, "palavraLimpar").setProperty("text", "LIMPAR")
    popup = next(p for p in molduras.janelinhas(j) if molduras.classe(p).startswith("LimparTudo_"))
    molduras.fechar(j, popup)
    j.esperar(200)
    molduras.abrir(j, popup)
    assert peca(j, "palavraLimpar").property("text") == ""
