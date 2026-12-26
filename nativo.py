"""Masterizando Games: abre a janela do app (Qt nativo, sem navegador).

Os dados ficam fora do app: no Linux, em ~/.local/share/backlog-local (a mesma pasta das versões
anteriores e do Flatpak, então nada precisa ser copiado); no Windows, em %LOCALAPPDATA%\\BacklogLocal.
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
for _path in (str(BASE_DIR), str(BASE_DIR / "vendor")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import logging  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from functools import partial  # noqa: E402
from logging.handlers import RotatingFileHandler  # noqa: E402

APP_KEY = "backlog-local"      # nome antigo de propósito: é por ele que as versões se reconhecem
# O AppImage é montado numa pasta com nome diferente a cada abertura, então o cache de telas
# do Qt nunca seria reaproveitado e só encheria ~/.cache. As telas carregam direto (uns 50 ms).
os.environ.setdefault("QML_DISABLE_DISK_CACHE", "1")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

# Avisos do Qt que não dizem nada de útil para quem lê o backlog.log.
QUIET_QT = ("propagateSizeHints", "Could not find the Qt platform plugin \"wayland\"",
            "QSocketNotifier: Can only be used with threads started with QThread")


def setup_logging(data_dir: Path) -> logging.Logger:
    data_dir.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("backlog")
    log.setLevel(logging.INFO)
    if not log.handlers:
        handler = RotatingFileHandler(data_dir / "backlog.log", maxBytes=512 * 1024, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)

    def on_error(kind, value, trace):
        if issubclass(kind, KeyboardInterrupt):
            return
        log.error("Erro inesperado", exc_info=(kind, value, trace))

    sys.excepthook = on_error
    threading.excepthook = lambda args: on_error(args.exc_type, args.exc_value, args.exc_traceback)
    return log


def log_qt_messages(log):
    """Avisos e erros do Qt e das telas (QML) vão para o backlog.log, sem repetir a mesma linha sem parar."""
    from PySide6.QtCore import QtMsgType, qInstallMessageHandler
    seen = {}

    def handler(kind, context, message):
        if kind == QtMsgType.QtDebugMsg or kind == QtMsgType.QtInfoMsg or any(q in message for q in QUIET_QT):
            return
        seen[message] = seen.get(message, 0) + 1
        if seen[message] > 3 or len(seen) > 500:
            return
        where = f" ({Path(context.file).name}:{context.line})" if context is not None and context.file else ""
        level = logging.WARNING if kind == QtMsgType.QtWarningMsg else logging.ERROR
        log.log(level, "Qt: %s%s", message, where)

    qInstallMessageHandler(handler)
    return handler


def apply_palette(app, face: str) -> None:
    """Cores das janelas do próprio Qt (abrir/salvar arquivo, avisos) combinando com a cara do app."""
    from PySide6.QtGui import QColor, QPalette
    colors = ({"window": "#160e13", "base": "#0b0a0d", "alt": "#23131b", "text": "#f6f2e4", "button": "#3b1b26",
               "mid": "#a0324a", "accent": "#fcee0a", "accentText": "#0b0a0d", "off": "#7c4c57"}
              if face == "futurista" else
              {"window": "#24172f", "base": "#1a1024", "alt": "#30203f", "text": "#ffeed6", "button": "#45305a",
               "mid": "#7a5790", "accent": "#6ff0b5", "accentText": "#12301f", "off": "#80658c"})
    palette = QPalette()
    roles = QPalette.ColorRole
    for role, key in ((roles.Window, "window"), (roles.Base, "base"), (roles.AlternateBase, "alt"),
                      (roles.WindowText, "text"), (roles.Text, "text"), (roles.ButtonText, "text"),
                      (roles.Button, "button"), (roles.ToolTipBase, "alt"), (roles.ToolTipText, "text"),
                      (roles.Mid, "mid"), (roles.Dark, "base"), (roles.Light, "mid"), (roles.Midlight, "button"),
                      (roles.Highlight, "accent"), (roles.HighlightedText, "accentText"), (roles.Link, "accent"),
                      (roles.PlaceholderText, "off")):
        palette.setColor(role, QColor(colors[key]))
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors["off"]))
    app.setPalette(palette)


def build_ui(app, svc):
    """Fontes, ponte e telas. Devolve (engine, ponte). Também usado pelos testes."""
    from PySide6.QtCore import QUrl, Qt
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # noqa: F401 - registra o tipo da janela para rootObjects()
    import ponte

    for font in sorted((BASE_DIR / "fontes").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(font))
    ui_font = app.font()
    ui_font.setFamily("Rajdhani")     # janelas do próprio Qt: a letra de pixel cansaria numa lista de arquivos
    ui_font.setPixelSize(15)
    app.setFont(ui_font)
    bridge = ponte.Ponte(svc)

    def repaint_widgets():
        apply_palette(app, bridge.ui.get("cara", "retro"))

    repaint_widgets()
    bridge.uiChanged.connect(repaint_widgets)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("icone", ponte.IconProvider())
    engine.addImageProvider("moldura", ponte.FrameProvider())
    engine.addImageProvider("capa", ponte.CoverProvider(svc.covers_dir))
    engine.rootContext().setContextProperty("app", bridge)
    engine.addImportPath(str(BASE_DIR / "qml"))
    engine.load(QUrl.fromLocalFile(str(BASE_DIR / "qml" / "Main.qml")))
    roots = engine.rootObjects()
    if roots:
        bridge.window = roots[0]
    return engine, bridge


def _clean_old_qml_cache():
    """As versões 6.x deixavam um cache de telas que só crescia. Apaga o que sobrou."""
    try:
        from PySide6.QtCore import QStandardPaths
        cache = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)) / "qmlcache"
        if cache.is_dir() and cache.parent.name == "BacklogLocal":
            shutil.rmtree(cache, ignore_errors=True)
    except Exception:  # noqa: BLE001 - limpeza opcional
        pass


NO_ANSWER = "sem resposta"
LOCK_TRIES = 12                # uns 5 segundos
ALREADY_OPEN = ("O Masterizando Games já está aberto, mas não respondeu.\n\n"
                "Espere um instante e tente de novo. Se a janela estiver travada ou for de uma versão anterior, "
                "feche-a e abra o aplicativo outra vez.")


def _hand_over(server_name, wait_ms) -> str:
    """Se o app já está aberto, pede para ele mostrar a janela.

    Devolve "" se o app não está aberto, a versão de quem respondeu ou NO_ANSWER quando há um app aberto que
    não disse quem é: ou ele está travado, ou é uma versão de antes da 7.0 da numeração antiga (que não sabe responder).
    """
    from PySide6.QtNetwork import QLocalSocket

    import desktop
    socket = QLocalSocket()
    socket.connectToServer(server_name)
    if not socket.waitForConnected(wait_ms):
        return ""
    desktop.let_other_window_come_forward()
    socket.write(b"mostrar")
    socket.flush()
    socket.waitForBytesWritten(500)
    answer = bytes(socket.readAll()) if socket.bytesAvailable() or socket.waitForReadyRead(2500) else b""
    socket.disconnectFromServer()
    text = answer.decode("utf-8", "replace").strip()
    return text.rpartition(" ")[2] if text.startswith(APP_KEY + " ") else NO_ANSWER


def no_place_for_data(data_dir) -> int:
    from PySide6.QtWidgets import QApplication, QMessageBox

    app = QApplication(sys.argv)  # noqa: F841 - a janela de aviso precisa dele
    QMessageBox.critical(None, "Masterizando Games", f"O Masterizando Games está sem permissão para usar a pasta dos seus dados ({data_dir}).\n\n"
                         "Se ele abrisse assim, o que você anotasse sumiria ao fechar. Devolva a permissão nas configurações "
                         "do Flatpak ou instale o Masterizando Games de novo.")
    return 1


def data_folder() -> Path:
    import desktop
    return Path(os.environ.get("BACKLOG_DATA_DIR") or desktop.default_data_dir()).expanduser().absolute()


def main() -> int:
    import desktop

    data_dir = data_folder()
    if desktop.data_would_vanish(data_dir):
        return no_place_for_data(data_dir)
    log = setup_logging(data_dir)
    render_flag = data_dir / "desenho-por-software"

    try:
        import store
        scale = store.read_setting(data_dir / "backlog.db", "ui_scale", "1")
        mine = os.environ.pop("BACKLOG_ESCALA", None)    # marca de que o tamanho foi posto por este app
        if mine and os.environ.get("QT_SCALE_FACTOR") == mine:
            del os.environ["QT_SCALE_FACTOR"]            # reabertura: vale o que estiver gravado agora
        if scale in ("1.1", "1.25", "1.5") and "QT_SCALE_FACTOR" not in os.environ and not desktop.ANDROID:
            os.environ["QT_SCALE_FACTOR"] = scale        # tamanho da interface escolhido em Ajustes
            os.environ["BACKLOG_ESCALA"] = scale
        from PySide6.QtCore import QLibraryInfo, QLocale, QMetaObject, QTimer, QTranslator, Qt
        from PySide6.QtGui import QGuiApplication, QIcon
        from PySide6.QtQuick import QQuickWindow, QSGRendererInterface
        from PySide6.QtWidgets import QApplication, QMessageBox
    except Exception as exc:  # noqa: BLE001 - sem o Qt não existe janela: avisa por outros meios
        log.exception("O Qt não carregou")
        desktop.show_error("Masterizando Games", "O aplicativo não conseguiu abrir a janela neste computador.\n\n"
                           f"Detalhe: {exc}\n\nO registro fica em {data_dir / 'backlog.log'}")
        return 1

    qt_log = log_qt_messages(log)  # noqa: F841 - precisa continuar vivo enquanto o app roda
    if os.environ.get("BACKLOG_RENDER") == "software" or render_flag.exists():
        QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.Software)

    desktop.prepare_windows()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("BacklogLocal")
    app.setApplicationDisplayName("Masterizando Games")
    app.setOrganizationName("BacklogLocal")
    app.setDesktopFileName(desktop.FLATPAK or APP_KEY)
    app.setWindowIcon(QIcon(str(BASE_DIR / "recursos" / "icon-256.png")))
    if desktop.ANDROID:
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)      # hora e bateria em branco, no alto da tela escura
    app.setStyle("Fusion")       # só vale para as janelas do próprio Qt (abrir/salvar arquivo, avisos)
    # Essas janelas também ficam em português do Brasil.
    brasil = QLocale(QLocale.Language.Portuguese, QLocale.Country.Brazil)
    QLocale.setDefault(brasil)
    translator = QTranslator(app)
    if translator.load(brasil, "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)

    # O tamanho da interface tem de caber na tela. Se não couber (trocou de monitor, tela pequena), em vez de
    # abrir uma janela maior que a tela o app grava o maior tamanho que cabe e abre de novo com ele.
    if os.environ.get("BACKLOG_ESCALA") and not os.environ.get("BACKLOG_ESCALA_CONFERIDA"):
        factor = float(scale)
        screens = [(g.width() * factor, g.height() * factor) for g in (s.availableGeometry() for s in app.screens())]
        fits = desktop.best_scale(screens, scale)
        if fits != scale and store.write_setting(data_dir / "backlog.db", "ui_scale", "" if fits == "1" else fits):
            log.warning("A interface em %s não cabe na tela %s; reabrindo em %s", scale, screens, fits)
            os.environ["BACKLOG_ESCALA_CONFERIDA"] = "1"
            os.environ["BACKLOG_ESCALA_REDUZIDA"] = f"{scale}>{fits}"
            logging.shutdown()
            try:
                desktop.reopen()
            except OSError:
                log.exception("Não consegui reabrir com o tamanho menor")

    # Uma janela só: abrir o app de novo traz a janela que já está aberta para a frente.
    # A trava prova que há outro app nos mesmos dados; os servidores locais são a conversa com ele.
    # No Android quem garante a janela única é o próprio sistema.
    server_names = [] if desktop.ANDROID else desktop.socket_names(data_dir)

    def already_open(wait_ms) -> bool:
        answer = next(filter(None, (_hand_over(name, wait_ms) for name in server_names)), "")
        if not answer:
            return False
        if answer == NO_ANSWER:
            # Os dois usariam os mesmos dados: não podem ficar abertos juntos.
            log.info("Já há um aplicativo aberto que não respondeu; este não abriu")
            QMessageBox.information(None, "Masterizando Games", ALREADY_OPEN)
        else:
            log.info("Já estava aberto (versão %s): janela trazida para a frente", answer)
        return True

    if already_open(400):
        return 0
    lock = desktop.DataLock(data_dir / ".janela.lock")
    for _ in range(LOCK_TRIES):          # o outro pode estar abrindo (ainda não escuta) ou acabando de fechar
        if lock.acquire():
            break
        if already_open(300):
            return 0
        time.sleep(.3)
    else:
        log.warning("Os dados estão em uso por outro aplicativo aberto; este não abriu")
        QMessageBox.information(None, "Masterizando Games", ALREADY_OPEN)
        return 0
    servers = []
    for name in server_names:
        from PySide6.QtNetwork import QLocalServer
        QLocalServer.removeServer(name)
        server = QLocalServer()
        if server.listen(name):
            servers.append(server)
        else:
            log.warning("Não consegui escutar novas aberturas em %s: %s", name, server.errorString())

    try:
        import erros
        import servico
        svc = servico.Servico(data_dir)
    except Exception as exc:  # noqa: BLE001 - mostrar o erro para a pessoa, sem terminal
        log.exception("Falha ao abrir os dados")
        QMessageBox.critical(None, "Masterizando Games", f"Não consegui abrir os dados em {data_dir}.\n\n"
                             f"Motivo: {erros.explicar(exc) or 'está no arquivo backlog.log, nessa pasta'}.\n\n"
                             "As cópias automáticas ficam na pasta “backups” dessa mesma pasta.")
        return 1

    engine, bridge = build_ui(app, svc)
    if not engine.rootObjects():
        log.error("A tela principal não abriu")
        QMessageBox.critical(None, "Masterizando Games", "A janela do app não abriu. Veja o arquivo backlog.log "
                                                    f"na pasta {data_dir}.")
        return 1
    window = engine.rootObjects()[0]

    def scene_error(_error, message):
        # Placa de vídeo sem suporte: na próxima vez o app abre desenhando por software.
        log.error("Erro de vídeo (%s); próxima abertura usa desenho por software", message)
        render_flag.write_text("1", encoding="utf-8")
        QMessageBox.warning(None, "Masterizando Games", "A placa de vídeo não conseguiu desenhar a janela. "
                                                   "Abra o app de novo: ele vai usar um modo compatível.")
        app.quit()

    if isinstance(window, QQuickWindow):
        window.sceneGraphError.connect(scene_error)

    def bring_to_front(server):
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.write(f"{APP_KEY} {servico.VERSION}\n".encode())   # quem abriu de novo fica sabendo a versão
            conn.flush()
            conn.disconnected.connect(conn.deleteLater)
        # tira do minimizado sem desfazer o maximizado, e pede a frente (no Wayland quem decide é o sistema)
        window.setWindowStates(window.windowStates() & ~Qt.WindowState.WindowMinimized)
        window.show()
        window.raise_()
        window.requestActivate()

    for server in servers:
        server.newConnection.connect(partial(bring_to_front, server))

    def save_everything():
        # Sair pelo sistema (desligar, encerrar sessão) também grava o que estava sendo digitado.
        try:
            QMetaObject.invokeMethod(window, "guardarTudo")
        except Exception:  # noqa: BLE001
            log.exception("Não consegui gravar ao sair")

    app.aboutToQuit.connect(save_everything)
    try:
        import signal
        signal.signal(signal.SIGTERM, lambda *_: app.quit())
        signal.signal(signal.SIGINT, lambda *_: app.quit())
        pulse = QTimer()
        pulse.timeout.connect(lambda: None)      # deixa o Python perceber os sinais acima
        pulse.start(400)
    except (ValueError, OSError):
        pass

    try:
        desktop.refresh_menu_entry(BASE_DIR / "recursos" / "icon-256.png")
    except OSError:
        pass
    threading.Thread(target=_clean_old_qml_cache, daemon=True).start()
    QTimer.singleShot(4000, bridge.run_background_tasks)

    if os.environ.get("BACKLOG_IR"):
        # Só para testes: abre uma tela logo no começo (ex.: {"page":"retro","params":{}}).
        from PySide6.QtCore import QMetaObject, Q_ARG, Qt as _Qt
        QTimer.singleShot(1000, lambda: QMetaObject.invokeMethod(
            window, "testar", _Qt.DirectConnection, Q_ARG("QVariant", "ir"), Q_ARG("QVariant", os.environ["BACKLOG_IR"])))
    if os.environ.get("BACKLOG_SCREENSHOT"):
        # Só para testes: tira uma foto da janela e fecha.
        def shot():
            window.grabWindow().save(os.environ["BACKLOG_SCREENSHOT"])
            app.quit()
        QTimer.singleShot(int(os.environ.get("BACKLOG_SCREENSHOT_DELAY", "1500")), shot)

    log.info("Masterizando Games %s aberto (dados em %s)", servico.VERSION, data_dir)
    code = app.exec()
    # Fecha as telas antes da ponte, para nenhuma tela procurar a ponte que já saiu.
    import shiboken6
    window.close()
    bridge.window = None
    del window
    shiboken6.delete(engine)
    del engine, bridge
    for server in servers:
        server.close()
    lock.release()
    return code


if __name__ == "__main__":
    sys.exit(main())
