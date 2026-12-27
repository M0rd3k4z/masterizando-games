"""O aplicativo de verdade, sem mostrar janela, com dados inventados."""
import json
import time

from PySide6.QtCore import QMetaObject, QPoint, QPointF, Qt, Q_ARG, Q_RETURN_ARG
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import nativo
import servico
import store
from apoio import dados_antigos, jogo


class Janela:
    def __init__(self, pasta, com_jogos):
        self.app = QApplication.instance() or QApplication(["testes"])
        self.svc = servico.Servico(pasta)
        self.jogos = self._semear() if com_jogos else {}
        self.registro = pasta / "backlog.log"
        self.log = nativo.setup_logging(pasta)
        assert self.registro.exists(), "outra janela ainda está aberta: há um só registro por processo"
        self._avisos_do_qt = nativo.log_qt_messages(self.log)       # precisa continuar vivo
        self.engine, self.ponte = nativo.build_ui(self.app, self.svc)
        assert self.engine.rootObjects(), "a tela principal não abriu: " + self.registro.read_text()
        self.janela = self.engine.rootObjects()[0]
        self.esperar(400)

    def _semear(self):
        ano = time.strftime("%Y")
        ids = {}
        for situacao in ("played", "playing", "dropped", "backlog", "wishlist"):
            for n in range(4):
                fim = {"finished_on": f"0{n + 1}/01/{ano}"} if situacao in ("played", "dropped") else {}
                ids[situacao] = jogo(self.svc, f"{'Nome comprido ' * n}{situacao} {n}", situacao, capa=n if n % 2 else None,
                                     console="PS5", genre=("RPG", "Luta", "Tiro", "Corrida")[n], playtime="10h",
                                     estimate="20h", score=str(n * 3 or 11), review="Opinião inventada. " * n * 10,
                                     hundred="1" if n == 1 and situacao == "played" else "", **fim)
        self.svc.queue_add(ids["backlog"])
        self.svc.add_favorite(ids["played"])
        self.svc.add_replay(ids["played"], {"started_on": f"05/01/{ano}", "finished_on": f"06/01/{ano}", "playtime": "3h"})
        dados_antigos(self.svc, quando=f"{ano}-01-01", profile_name="Pessoa Inventada", note="Recado inventado")
        return ids

    def esperar(self, ms=120):
        fim = time.monotonic() + ms / 1000
        while time.monotonic() < fim:
            self.app.processEvents()
            time.sleep(.004)

    def dia(self, monkeypatch, texto):
        """Finge que hoje é `texto` (AAAA-MM-DD) e deixa o app perceber, como faz de tempos em tempos."""
        monkeypatch.setattr(store, "today_iso", lambda: texto)
        self.ponte._check_season()
        self.esperar(200)

    def pedir(self, acao, valor=None):
        return QMetaObject.invokeMethod(self.janela, "testar", Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                        Q_ARG("QVariant", acao), Q_ARG("QVariant", json.dumps(valor) if valor else ""))

    def itens(self, item=None):
        for filho in (item or self.janela.contentItem()).childItems():
            yield filho
            yield from self.itens(filho)

    def aberta(self, arquivo):
        return any(i.metaObject().className().startswith(arquivo + "_QML") for i in self.itens())

    def clicar(self, texto):
        self.janela.grabWindow()      # termina de arrumar a tela: num computador ocupado o botão ainda mudava de lugar
        botoes = [i for i in self.itens() if i.isVisible() and i.metaObject().className().startswith("Botao_QML")]
        # quem só tem ícone é achado pela dica
        botao = next((i for i in botoes if str(i.property("text")).startswith(texto)), None) or next(
            i for i in botoes if not i.property("text") and str(i.property("dica")).startswith(texto))
        self.clicar_em(botao)

    def clicar_em(self, botao):
        centro = botao.mapToScene(QPointF(botao.width() / 2, botao.height() / 2))
        QTest.mouseClick(self.janela, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         QPoint(int(centro.x()), int(centro.y())))
        self.esperar(200)

    def fechar(self):
        import shiboken6
        self.janela.close()
        self.ponte.window = self.janela = None
        shiboken6.delete(self.engine)
        for saida in list(self.log.handlers):
            saida.close()
            self.log.removeHandler(saida)
