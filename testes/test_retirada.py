"""Medalhas, conquistas e perfil saíram das telas. O que a pessoa já tinha registrado continua guardado."""
import re

import pytest

import store
from apoio import dados_antigos, jogo, png
from janela import Janela

GUARDADOS = {"profile_name": "Pessoa Inventada", "note": "Recado inventado", "banner_mode": "image"}


def test_dados_antigos_sobrevivem_ao_uso_e_as_imagens_nao_sao_apagadas(s):
    foto, faixa = s.save_cover_bytes(png(4)), s.save_cover_bytes(png(5))
    a = jogo(s, "Aurora", "played", capa=1)
    dados_antigos(s, jogo_id=a, **GUARDADOS, profile_avatar=foto, profile_banner=faixa)
    s.home(), s.diary(), s.stats(), s.year_summary()
    s.delete_game(a)
    with s.db() as db:
        assert {foto, faixa} <= store.covers_in_use(db)
        assert [r["title"] for r in store.list_achievements(db, "manual")] == ["Marco inventado"]
    assert {nome: s.setting(nome) for nome in GUARDADOS} == GUARDADOS
    assert (s.covers_dir / foto).exists() and (s.covers_dir / faixa).exists()


def test_quem_escondeu_as_medalhas_continua_com_as_outras_escolhas(s):
    with s.db() as db:
        store.set_setting(db, "ui_home_hidden", "medals,activity")     # como a 1.0 guardava
        db.commit()
    assert s.ui()["hidden"] == ["activity"]


@pytest.mark.telas
def test_nenhuma_tela_fala_de_medalha_conquista_ou_perfil(tmp_path):
    j = Janela(tmp_path, True)
    try:
        j.svc.set_ui("hidden", [])                                     # todas as seções do Início ligadas
        paginas = [("home", {}), ("diary", {}), ("retro", {})]
        paginas += [("stats", {"aba": a}) for a in ("geral", "generos", "consoles", "fila")]
        paginas += [("settings", {"aba": a, "abrir": "avancado"}) for a in ("dados", "personalizar", "app")]
        for pagina, params in paginas:
            j.pedir("ir", {"page": pagina, "params": params})
            j.esperar(200)
            textos = [str(i.property("text")) for i in j.itens() if i.property("text")]
            assert len(textos) > 10, pagina
            achados = [t for t in textos if re.search(r"medalha|conquista|perfil|Pessoa Inventada|Recado inventado", t, re.I)]
            assert not achados, (pagina, params, achados)
    finally:
        j.fechar()
