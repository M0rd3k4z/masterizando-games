"""O que é só do Android: arquivos entregues pelo sistema, cronômetro que continua sozinho e telas de celular."""
import hashlib
import json

import pytest

import aparelho
import desktop
from apoio import consulta, jogo, nomes, png, so_no_computador
from regras import cronometro


# ---------- Cronômetro: o Android fecha o aplicativo enquanto a pessoa joga ----------
@pytest.fixture
def relogio(monkeypatch):
    class Relogio:
        ligado, parede = 1000.0, 1_800_000_000.0

        def andar(self, segundos):
            self.ligado += segundos
            self.parede += segundos
    r = Relogio()
    monkeypatch.setattr(cronometro.Cronometro, "_clock", staticmethod(lambda: r.ligado))
    monkeypatch.setattr(cronometro.Cronometro, "_wall", staticmethod(lambda: r.parede))
    monkeypatch.setattr(cronometro.Cronometro, "_keeps_running", True)
    return r


def test_fechado_pelo_sistema_o_cronometro_continua(novo, relogio):
    s = novo()
    alvo = jogo(s, "Alvo", "playing")
    s.start_stopwatch(alvo)
    relogio.andar(30)
    s.save_stopwatch()
    relogio.andar(3600)                    # aplicativo fechado, tela apagada
    s = novo()
    assert s.stopwatch()["running"] and not s.stopwatch()["recovered"]
    assert s.stopwatch_seconds() == 3630
    s.pause_stopwatch()
    relogio.andar(500)
    s = novo()                             # pausado continua parado, e pergunta o que fazer
    assert not s.stopwatch()["running"] and s.stopwatch()["recovered"]
    assert s.stopwatch_seconds() == 3630


def test_fechado_logo_depois_de_ligar_tambem_continua(novo, relogio):
    s = novo()
    s.start_stopwatch(jogo(s, "Alvo", "playing"))
    relogio.andar(40)
    assert novo().stopwatch_seconds() == 40


@pytest.mark.parametrize("ligado, parede", [(5.0, 1_800_000_600.0),              # reiniciou: o relógio voltou a zero
                                            (99_000.0, 1_800_000_600.0),         # reiniciou há muito tempo
                                            (1600.0, 1_800_090_000.0)])          # a hora do aparelho mudou
def test_depois_de_reiniciar_o_tempo_volta_pausado(novo, relogio, ligado, parede):
    s = novo()
    s.start_stopwatch(jogo(s, "Alvo", "playing"))
    relogio.andar(45)
    s.save_stopwatch()
    relogio.ligado, relogio.parede = ligado, parede
    s = novo()
    assert not s.stopwatch()["running"] and s.stopwatch()["recovered"] and s.stopwatch_seconds() == 45


def test_copia_restaurada_nunca_volta_contando(novo, relogio, tmp_path):
    s = novo()
    s.start_stopwatch(jogo(s, "Alvo", "playing"))
    relogio.andar(45)
    s.save_stopwatch()
    s.make_backup(tmp_path / "copia.zip")
    outro = novo("outro")
    outro.restore(tmp_path / "copia.zip")
    assert outro.stopwatch()["recovered"] and not outro.stopwatch()["running"]


@so_no_computador
def test_no_computador_continua_voltando_pausado(novo):
    s = novo()
    s.start_stopwatch(jogo(s, "Alvo", "playing"))
    s._watch["since"] -= 50
    s.save_stopwatch()
    assert set(json.loads(s.setting("stopwatch"))) == {"game_id", "day", "seconds"}      # nada novo gravado no computador
    s = novo()
    assert s.stopwatch()["recovered"] and not s.stopwatch()["running"]


# ---------- Arquivos ----------
def test_arquivo_vem_com_o_nome_e_vai_conferido(tmp_path):
    origem = tmp_path / "Hollow Knight ç.png"
    origem.write_bytes(png(3) * 90000)
    copia = aparelho.bring(str(origem), tmp_path / "provisoria")
    assert copia.name == origem.name and copia.read_bytes() == origem.read_bytes()
    destino = tmp_path / "destino.zip"
    destino.write_bytes(b"x" * 9_000_000)                      # maior que o novo: não pode sobrar nada do antigo
    assert aparelho.take(copia, str(destino)) == "destino.zip"
    assert hashlib.sha256(destino.read_bytes()).digest() == hashlib.sha256(origem.read_bytes()).digest()


def test_arquivo_que_nao_abre_explica(tmp_path):
    with pytest.raises(ValueError, match="Não consegui ler"):
        aparelho.bring(str(tmp_path / "nada.zip"), tmp_path / "p")
    (tmp_path / "a").write_bytes(b"1")
    with pytest.raises(ValueError, match="Não consegui gravar"):
        aparelho.take(tmp_path / "a", str(tmp_path / "pasta que não existe" / "b"))


@pytest.mark.parametrize("endereco, nome", [("content://com.android.providers.media.documents/document/image%3A33", "33"),
                                            ("/x/primary%3ADownload%2FZelda.png", "Zelda.png"), ("/x/Jogo 1.png", "Jogo 1.png")])
def test_nome_tirado_do_endereco(endereco, nome):
    assert aparelho._name(endereco) == nome


@pytest.fixture
def android(janela, monkeypatch, tmp_path):
    """A ponte como no Android: a janela do sistema devolve endereços, que aqui são arquivos desta pasta."""
    j, escolhas = janela, []
    monkeypatch.setattr(desktop, "ANDROID", True)
    monkeypatch.setattr(j.ponte, "_ask_android",
                        lambda titulo, filtros, nome, varios: j.ponte._android_files(escolhas.pop(0), nome))
    j.escolher = lambda *arquivos: escolhas.append([str(a) for a in arquivos])
    return j


def provisorios(j):
    return [p for p in j.svc.tmp_dir.rglob("*") if p.is_file()]


def test_copia_de_seguranca_vai_e_volta(android, tmp_path):
    j, destino = android, tmp_path / "Minha copia.zip"
    antes = nomes(j.svc)
    j.escolher(destino)
    assert j.ponte.makeBackup()["games"] == len(antes)
    assert j.svc.setting("last_zip_backup") and provisorios(j) == []
    j.svc.wipe("LIMPAR")
    assert nomes(j.svc) == []
    j.escolher(destino)
    assert not j.ponte.restoreBackup(j.ponte.chooseBackup()).get("error")
    assert nomes(j.svc) == antes


def test_desistir_nao_faz_nada(android):
    android.escolher()
    assert android.ponte.makeBackup() == {"cancelled": True}
    android.escolher()
    assert android.ponte.chooseBackup() == ""


def test_copia_que_nao_chegou_ao_destino_nao_conta(android, tmp_path):
    j = android
    j.escolher(tmp_path / "não existe" / "copia.zip")
    assert "Não consegui gravar" in j.ponte.makeBackup()["error"]
    assert not j.svc.setting("last_zip_backup") and provisorios(j) == []


def test_capa_planilha_e_capas_em_lote(android, tmp_path):
    j = android
    capa = tmp_path / "Jogo da Capa.png"
    capa.write_bytes(png(9))
    j.escolher(capa)
    assert j.ponte.setCover(j.jogos["playing"], "arquivo")["url"]
    j.escolher(capa)
    j.ponte.bulkCovers(False)
    assert "Jogo da Capa" in nomes(j.svc)
    planilha = tmp_path / "saida.xlsx"
    j.escolher(planilha)
    assert j.ponte.exportSheet() == {"path": "saida.xlsx"} and planilha.stat().st_size > 1000
    j.escolher(planilha)
    assert "error" not in j.ponte.importPreview(False)


# ---------- Telas no tamanho de celular ----------
TELAS = [("home", {}), ("library", {}), ("game", {"id": "playing"}), ("game", {"id": "played", "editar": True}), ("game", {"id": "backlog"}),
         ("add", {}), ("diary", {}), ("stats", {}), ("retro", {}), ("favorites", {}), ("settings", {"aba": "dados"}),
         ("settings", {"aba": "personalizar"}), ("settings", {"aba": "app"})]


@pytest.fixture
def celular(monkeypatch, tmp_path):
    from janela import Janela
    monkeypatch.setattr(desktop, "MOBILE", True)
    j = Janela(tmp_path / "dados", True)
    yield j
    j.fechar()


def passam_da_borda(j):
    """Textos e botões que terminam fora da tela, sem contar o que corre de lado com o dedo."""
    from PySide6.QtCore import QPointF
    largura, fora = j.janela.width(), []
    for item in j.itens():
        if not item.isVisible() or item.width() <= 0 or not (item.property("text") or item.property("icone")):
            continue
        pai, corre = item.parentItem(), False
        while pai is not None and not corre:
            corre = pai.inherits("QQuickFlickable") and pai.property("contentWidth") > pai.width() + 1
            pai = pai.parentItem()
        x = item.mapToScene(QPointF(0, 0)).x()
        if not corre and (x < -1 or x + item.width() > largura + 1):
            fora.append((str(item.property("text"))[:40] or item.property("icone"), round(x), round(x + item.width())))
    return fora


@pytest.mark.parametrize("cara", ["retro", "futurista"])
@pytest.mark.parametrize("largura", [360, 412])
def test_nada_passa_da_borda_no_celular(celular, sem_avisos, cara, largura):
    j = sem_avisos(celular)
    j.ponte.setUi("cara", cara)
    j.ponte.setGoal("12")
    j.janela.setWidth(largura)
    j.janela.setHeight(800)
    ruins = {}
    for tela, params in TELAS:
        j.pedir("ir", {"page": tela, "params": {k: j.jogos.get(v, v) if k == "id" else v for k, v in params.items()}})
        j.esperar(200)
        j.janela.grabWindow()              # termina de arrumar a tela, mesmo com o computador ocupado
        if fora := passam_da_borda(j):
            ruins[tela, str(params)] = fora
    assert ruins == {}


@pytest.mark.parametrize("cara", ["retro", "futurista"])
def test_nenhuma_janela_passa_da_borda_no_celular(celular, cara):
    """Abre cada janela de cada tela, como estiver, num celular estreito."""
    import shiboken6
    from PySide6.QtCore import QMetaObject, QObject, Qt
    from PySide6.QtTest import QTest
    j = celular
    j.ponte.setUi("cara", cara)
    j.janela.setWidth(360)
    j.janela.setHeight(760)
    alvo, ruins, abertas = j.jogos["playing"], {}, set()

    def janelas():
        """As janelas que a tela de agora tem, abertas ou não. Procura de novo a cada vez: a tela pode ter sido refeita."""
        tipos = ("Janela", "Confirmar", "Meta", "MudarVarios", "EscolherJogo", "LimparTudo", "AcoesRapidas")
        for o in j.janela.findChildren(QObject):
            if shiboken6.isValid(o) and (tipo := o.metaObject().className().split("_QML")[0]) in tipos and o.property("titulo") != "Atalhos de teclado":
                yield f"{tipo} {o.property('titulo')}", o

    def medir(nome):
        j.esperar(120)
        j.janela.grabWindow()
        abertas.add(nome.split(" ")[0])
        if fora := passam_da_borda(j):
            ruins[nome] = fora
    for tela, params in [("home", {}), ("library", {}), ("game", {"id": alvo}), ("game", {"id": j.jogos["played"], "editar": True}), ("add", {}),
                         ("favorites", {}), ("settings", {"aba": "dados"}), ("settings", {"aba": "personalizar"})]:
        j.pedir("ir", {"page": tela, "params": params})
        j.esperar(150)
        for nome in [n for n, _o in janelas()]:
            if (janela := dict(janelas()).get(nome)) is None:       # era da tela anterior, que acabou de sair
                continue
            QMetaObject.invokeMethod(janela, "open")
            medir(f"{nome} {tela}")
            if (janela := dict(janelas()).get(nome)) is not None:
                QMetaObject.invokeMethod(janela, "close")
            j.esperar(30)
    j.ponte.startStopwatch(alvo)
    j.svc._watch["seconds"] = 36000
    for acao in ("zerar", "sugerir", "anotarTempo", "pararCronometro"):
        j.pedir(acao, {"id": j.jogos["backlog"] if acao == "zerar" else alvo})
        medir(acao)
        QTest.keyClick(j.janela, Qt.Key.Key_Escape)
        j.esperar(60)
    assert ruins == {}
    assert len(abertas) >= 9, abertas


@pytest.mark.parametrize("tamanho, por_linha", [("g", 2), ("m", 3), ("p", 4)])
def test_capas_da_biblioteca_cabem_na_tela_do_celular(celular, sem_avisos, tamanho, por_linha):
    """A cópia do computador traz "Grandes": no celular, dava uma capa por linha, maior que a tela."""
    j = sem_avisos(celular)
    j.pedir("tamanho", {"w": 360, "h": 780})
    j.ponte.setUi("coverSize", tamanho)
    j.pedir("ir", {"page": "library"})
    j.esperar(300)
    grade = next(i for i in j.itens() if i.metaObject().className().startswith("QQuickGridView") and i.property("colunas"))
    assert grade.property("colunas") == por_linha
    assert grade.property("cellHeight") < grade.height()                 # uma linha inteira, com o nome, aparece de uma vez


def test_tocar_na_capa_nao_acende_a_moldura_do_mouse(celular, sem_avisos):
    """A moldura do tamanho da capa era desenhada a cada toque e travava a rolagem."""
    from PySide6.QtCore import QPoint, QPointF
    from PySide6.QtTest import QTest
    j = sem_avisos(celular)
    j.pedir("tamanho", {"w": 360, "h": 780})
    j.pedir("ir", {"page": "library"})
    j.esperar(300)
    capa = next(i for i in j.itens() if i.isVisible() and i.metaObject().className().startswith("Capa_QML") and i.width() > 60)
    acesas = lambda: sum(i.isVisible() for i in j.itens(capa))  # noqa: E731
    antes, meio = acesas(), capa.mapToScene(QPointF(capa.width() / 2, 20))
    QTest.mouseMove(j.janela, QPoint(int(meio.x()), int(meio.y())))
    j.esperar(100)
    assert acesas() == antes


def test_menu_no_rodape_busca_e_voltar(celular, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(celular)
    j.janela.setWidth(412)
    j.janela.setHeight(800)
    j.esperar(200)
    pagina = lambda: next(i for i in j.itens() if i.objectName() == "rodape")      # noqa: E731
    assert pagina().isVisible()
    j.pedir("ir", {"page": "library"})
    j.esperar(200)
    j.pedir("ir", {"page": "game", "params": {"id": j.jogos["playing"]}})
    j.esperar(200)
    onde = lambda: next(n for n in ("Jogo", "Biblioteca", "Inicio") if j.aberta(n))      # noqa: E731

    def gesto():
        QTest.keyClick(j.janela, Qt.Key.Key_Back)
        j.esperar(250)
    assert onde() == "Jogo"
    j.pedir("anotarTempo", {"id": j.jogos["playing"]})
    j.esperar(200)
    gesto()                                # com uma janela aberta, a tela de trás não muda
    assert onde() == "Jogo"
    if not desktop.ANDROID:
        QTest.keyClick(j.janela, Qt.Key.Key_Escape)      # quem fecha a janela com o gesto é o Qt, e só no Android
    j.esperar(300)
    gesto()
    assert onde() == "Biblioteca"
    j.clicar_em(next(i for i in j.itens() if i.objectName() == "abrirBusca"))
    gesto()
    assert onde() == "Biblioteca" and not j.janela.property("buscaAberta")
    gesto()
    assert onde() == "Inicio" and not j.janela.property("temOndeVoltar"), "no começo, o gesto é do Android: sai do aplicativo"


def test_retrospectiva_comprida_cabe_na_placa_de_video(celular, sem_avisos, tmp_path, monkeypatch):
    """A imagem do ano é bem mais alta que larga, e a tela do celular multiplica o tamanho: passava do que a placa desenha."""
    from PySide6.QtGui import QImage
    j = sem_avisos(celular)
    j.dia(monkeypatch, "2026-12-10")
    j.janela.setWidth(412)
    j.janela.setHeight(800)
    for n in range(60):
        jogo(j.svc, f"Zerado {n}", "played", capa=n, finished_on="05/03/2026", playtime="1h", score="8")
    j.pedir("ir", {"page": "retro", "params": {"ano": "2026"}})
    j.esperar(400)
    cartao = next(i for i in j.itens() if i.objectName() == "cartao")
    monkeypatch.setattr(j.ponte, "dialog_override", lambda *_: str(tmp_path / "ano.png"))
    j.pedir("prop", {"p": "objectName", "v": "retro"})
    j.pedir("pagina", {"f": "gerarImagem", "a": [str(tmp_path / "ano.png"), 2000]})
    j.esperar(900)
    imagem = QImage(str(tmp_path / "ano.png"))
    assert cartao.height() > 1000 and 1990 <= imagem.height() <= 2001
    assert abs(imagem.width() / imagem.height() - cartao.width() / cartao.height()) < .01


def test_copia_automatica_do_computador_nao_incomoda_no_celular(celular, sem_avisos):
    """Uma cópia vinda do computador traz a pasta de lá, que não existe aqui."""
    j = sem_avisos(celular)
    j.svc.set_setting("auto_backup_dir", "/pasta/do/computador")
    j.svc.set_setting("auto_backup_on", "1")
    j.ponte.run_background_tasks()
    j.esperar(500)
    assert json.loads(j.pedir("avisos")) == []


# ---------- Teclado do celular: a palavra fica sublinhada, presa nele, até terminar ----------
def segurar(j, campo, palavra):
    """O que o teclado do celular faz enquanto a pessoa ainda está no meio da palavra."""
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtGui import QInputMethodEvent
    campo.forceActiveFocus()
    j.esperar(60)
    QCoreApplication.sendEvent(j.janela, QInputMethodEvent(palavra, []))
    j.esperar(400)


def campo_de(j, nome):
    return next(i for i in j.itens() if i.isVisible() and i.metaObject().className().startswith(("Campo_QML", "CampoLista_QML")) and nome in
                (i.property("nomeLeitor"), i.objectName(), i.property("placeholderText")))


def test_palavra_ainda_presa_no_teclado_ja_vale_ao_adicionar(celular, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(celular)
    j.pedir("ir", {"page": "add"})
    j.esperar(300)
    segurar(j, campo_de(j, "Nome do jogo"), "Metroid")
    QTest.keyClick(j.janela, Qt.Key.Key_Return)
    j.esperar(300)
    assert "Metroid" in nomes(j.svc)
    assert json.loads(j.pedir("avisos")) and not any("Informe" in a for a in json.loads(j.pedir("avisos")))


@so_no_computador                         # lá, o teclado de verdade atrapalha o de mentira; conferir.py faz a busca com ele
def test_busca_acompanha_a_palavra_sem_repetir_as_letras(celular, sem_avisos):
    j = sem_avisos(celular)
    j.janela.setWidth(412)
    j.pedir("ir", {"page": "library"})
    j.esperar(200)
    j.clicar_em(next(i for i in j.itens() if i.objectName() == "abrirBusca"))
    busca = campo_de(j, "Procurar jogo") if any(i.property("placeholderText") == "Procurar jogo" for i in j.itens()) else campo_de(j, "Procurar")
    segurar(j, busca, "wish")
    biblioteca = next(i for i in j.itens() if i.metaObject().className().startswith("Biblioteca_QML"))
    achados = biblioteca.property("dados").toVariant() if hasattr(biblioteca.property("dados"), "toVariant") else biblioteca.property("dados")
    assert len(achados["games"]) == 4 and all("wish" in g["name"] for g in achados["games"])
    assert busca.property("escrito") == "wish"


def test_limpar_tudo_aceita_a_palavra_presa_no_teclado(celular, sem_avisos):
    j = sem_avisos(celular)
    j.janela.setWidth(412)
    j.janela.setHeight(1900)
    j.pedir("ir", {"page": "settings", "params": {"aba": "dados"}})
    j.esperar(300)
    j.clicar("Limpar tudo")
    segurar(j, campo_de(j, "palavraLimpar"), "limpar")
    botao = next(i for i in j.itens() if i.objectName() == "confirmarLimpar")
    assert botao.isEnabled()
    j.clicar_em(botao)
    j.esperar(500)
    assert nomes(j.svc) == []


@so_no_computador
def test_tirar_a_busca_no_meio_da_palavra_faz_o_teclado_recomecar(celular, sem_avisos):
    """No Android 10 o teclado continuava da palavra antiga: a busca seguinte saía "Casteinventado"."""
    from PySide6.QtCore import QMetaObject
    j = sem_avisos(celular)
    j.janela.setWidth(412)
    j.pedir("ir", {"page": "library"})
    j.esperar(200)
    j.clicar_em(next(i for i in j.itens() if i.objectName() == "abrirBusca"))
    busca = campo_de(j, "Procurar jogo") if any(i.property("placeholderText") == "Procurar jogo" for i in j.itens()) else campo_de(j, "Procurar")
    segurar(j, busca, "wish")
    j.pedir("args", {})
    j.esperar(300)
    assert busca.property("escrito") == ""
    assert QMetaObject.invokeMethod(j.janela, "fecharBusca")
