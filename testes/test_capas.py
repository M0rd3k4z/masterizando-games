"""Importação de capas em lote (`bulk_covers`): o nome do arquivo é o nome do jogo."""
from pathlib import Path

import pytest

from apoio import consulta, jogo, nomes, png


@pytest.fixture
def imagem(tmp_path):
    def criar(nome, dados=None):
        caminho = tmp_path / nome
        caminho.write_bytes(png(len(nome)) if dados is None else dados)
        return caminho
    return criar


def capa(s, nome):
    arquivo = consulta(s, "SELECT cover FROM games WHERE name = ?", nome)[0][0]
    return (s.covers_dir / arquivo).read_bytes() if arquivo else None


def tipos(mensagens):
    return [m["kind"] for m in mensagens]


def test_aplica_pelo_nome_sem_ligar_para_acento_e_pontuacao(s, imagem):
    jogo(s, "Maré: Edição Única")
    arquivo = imagem("mare edicao unica.png")
    assert tipos(s.bulk_covers([arquivo])) == ["ok"]
    assert capa(s, "Maré: Edição Única") == arquivo.read_bytes()


def test_nome_novo_vira_jogo_na_fila(s, imagem):
    s.bulk_covers([imagem("Jogo Novo.png")])
    assert consulta(s, "SELECT name, status FROM games") == [("Jogo Novo", "backlog")]
    assert capa(s, "Jogo Novo")


def test_so_troca_capa_existente_quando_pedido(s, imagem):
    jogo(s, "Aurora", capa=200)
    antiga, nova = capa(s, "Aurora"), imagem("Aurora.png")
    assert tipos(s.bulk_covers([nova])) == ["info"]
    assert capa(s, "Aurora") == antiga
    s.bulk_covers([nova], replace=True)
    assert capa(s, "Aurora") == nova.read_bytes()
    assert len(list(s.covers_dir.iterdir())) == 1                # a antiga não fica ocupando espaço


def test_repetidas_no_mesmo_lote_nao_duplicam(s, imagem):
    s.bulk_covers([imagem("Aurora.png"), imagem("aurora!.png")])
    assert len(nomes(s)) == 1


def test_arquivo_que_nao_e_imagem_nao_cria_jogo(s, imagem):
    assert tipos(s.bulk_covers([imagem("Falsa.png", b"isto e texto")])) == ["error"]
    assert nomes(s) == [] and not list(s.covers_dir.iterdir())


def test_trocar_a_capa_de_um_nao_apaga_a_do_outro(s, imagem):
    um, _dois = jogo(s, "Duplo", console="PS5"), jogo(s, "Duplo", console="Switch")
    s.bulk_covers([imagem("Duplo.png")])
    s.set_cover(um, s.save_cover_bytes(png(9)))
    assert all((s.covers_dir / c).is_file() for c, in consulta(s, "SELECT cover FROM games"))


def test_nomes_sem_letras_latinas_nao_se_misturam(s, imagem):
    jogo(s, "ゼルダ")
    jogo(s, "ポケモン")
    s.bulk_covers([imagem("ゼルダ.png")])
    assert capa(s, "ゼルダ") and capa(s, "ポケモン") is None


def test_imagem_grande_demais_diz_o_motivo(s, imagem):
    aviso, = s.bulk_covers([imagem("Grande.png", png(1) + b"0" * (21 * 1024 * 1024))])
    assert aviso["text"] == "Passam do limite de 20 MB: Grande.png."
    assert nomes(s) == []


@pytest.mark.parametrize("ja_existem", [True, False], ids=["jogos do app", "jogos novos"])
def test_disco_cheio_no_meio_diz_o_que_entrou_e_o_que_faltou(s, imagem, monkeypatch, ja_existem):
    lote = [imagem(f"Jogo {n}.png", png(n)) for n in range(4)]
    if ja_existem:
        for n in range(4):
            jogo(s, f"Jogo {n}", capa=100 + n)
    gravar = Path.write_bytes

    def encher(caminho, dados):
        if caminho.parent == s.covers_dir and dados == png(2):
            gravar(caminho, dados[:20])
            raise OSError(28, "No space left on device")
        return gravar(caminho, dados)
    monkeypatch.setattr(Path, "write_bytes", encher)
    mensagens = s.bulk_covers(lote, replace=True)
    assert tipos(mensagens) == ["ok", "error"]
    assert "2 " in mensagens[0]["text"] and "Jogo 0, Jogo 1" in mensagens[0]["text"]
    assert mensagens[1]["text"] == ("Parei no meio: acabou o espaço no disco. Faltaram 2 imagem(ns): "
                                    "Jogo 2.png, Jogo 3.png.")
    assert capa(s, "Jogo 1") == png(1)
    assert len(list(s.covers_dir.iterdir())) == (4 if ja_existem else 2)      # sem imagem cortada nem sobrando
    if ja_existem:
        assert capa(s, "Jogo 2") == png(102)


@pytest.mark.parametrize("formato", ["png", "jpg", "webp", "gif"])
def test_a_capa_aparece_em_todos_os_formatos(s, formato):
    """Guardar não basta: cada formato é lido por uma peça do Qt, que já faltou no pacote do Android."""
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QApplication

    import amostras
    import ponte
    app = QApplication.instance() or QApplication(["testes"])  # noqa: F841
    dados, cor = {"png": (png(200), (200, 40, 90)), "jpg": (amostras.JPG, amostras.COR_JPG), "webp": (amostras.WEBP, amostras.COR_WEBP),
                  "gif": (amostras.GIF, None)}[formato]
    nome = s.save_cover_bytes(dados)
    assert nome.endswith("." + formato)
    imagem = ponte.CoverProvider(s.covers_dir).requestImage(f"0/0/{nome}", QSize(), QSize(80, 120))
    assert not imagem.isNull() and (imagem.width(), imagem.height()) == (80, 120)
    if cor:
        visto = imagem.pixelColor(40, 60)
        assert all(abs(a - b) <= 8 for a, b in zip((visto.red(), visto.green(), visto.blue()), cor, strict=True)), visto.getRgb()


def test_no_celular_a_capa_pequena_nao_e_esticada_pelo_aplicativo(s):
    """Esticar no processador parava a tela a cada capa que entrava na Biblioteca. Quem estica é a placa de vídeo."""
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QApplication

    import amostras
    import ponte
    app = QApplication.instance() or QApplication(["testes"])  # noqa: F841
    nome = s.save_cover_bytes(amostras.JPG)                                        # 40 x 60
    celular = ponte.CoverProvider(s.covers_dir, enlarge=False)
    pedir = lambda quem, corte, *lado: quem.requestImage(f"{corte}/0/{nome}", QSize(), QSize(*lado))  # noqa: E731
    assert pedir(celular, 0, 1000, 1500).size() == QSize(40, 60)
    assert pedir(celular, 0, 1000, 1000).size() == QSize(40, 40)                   # o recorte continua o mesmo
    assert pedir(celular, 0, 20, 30).size() == QSize(20, 30)                       # reduzir continua valendo
    assert pedir(ponte.CoverProvider(s.covers_dir), 0, 80, 120).size() == QSize(80, 120)
    cortada = pedir(celular, .3, 1000, 1500)
    assert cortada.pixelColor(39, 59).alpha() == 0 and cortada.pixelColor(39, 40).alpha() == cortada.pixelColor(0, 59).alpha() == 255
