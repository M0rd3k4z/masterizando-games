"""Ponte entre as telas (QML) e as regras do app (servico.py).

Cada método marcado com @Slot pode ser chamado do QML como `app.metodo(...)`.
Os resultados são dicionários e listas simples. Quando algo dá errado, o método
devolve {"error": "mensagem"} em vez de levantar exceção, para a tela mostrar o aviso.
"""
import json
import logging
import math
import os
import re
import shutil
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtCore import QObject, QBuffer, QByteArray, QIODevice, QPointF, QRectF, QSize, Qt, QTimer, QUrl, Signal, Slot, Property
from PySide6.QtGui import QBrush, QColor, QGuiApplication, QImage, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QDialog, QFileDialog

import backup
import catalog
import desktop
import erros
import library
import resumos
import servico
import store
from regras.cronometro import clock_parts

log = logging.getLogger("backlog")
BASE_DIR = Path(__file__).resolve().parent
RESOURCES = BASE_DIR / "recursos"
COVER_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".gif")
DAY_CHECK_SECONDS = 20         # de quanto em quanto tempo o app vê se o dia virou
WATCH_SAVE_SECONDS = 10      # de quanto em quanto tempo o cronômetro ligado é gravado
IMAGE_FILTER = "Imagens (*.jpg *.jpeg *.png *.webp *.gif)"


# Erros com mensagem do próprio app, em português. Os parecidos (UnicodeError...) vêm do Python, em inglês.
OWN_MESSAGES = (ValueError, backup.BackupError)


def _safe(fn):
    """Transforma ValueError em {"error": ...}; os inesperados vão para o log, com um texto em português na tela."""
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - a tela precisa de uma resposta, não de um travamento
            if type(exc) in OWN_MESSAGES:
                return {"error": str(exc)}
            log.exception("Erro em %s", fn.__name__)
            reason = erros.explicar(exc)
            return {"error": f"Não consegui fazer isso: {reason}." if reason else
                    "Algo deu errado. Tente de novo; se continuar, o motivo está no registro (backlog.log)."}
    wrapper.__name__ = fn.__name__
    return wrapper


def _plain(value):
    """Converte valores do QML (QJSValue, QVariantMap) em tipos Python."""
    if hasattr(value, "toVariant"):
        value = value.toVariant()
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _local_path(url_or_path) -> str:
    text = str(url_or_path or "")
    if text.startswith("file:"):
        return QUrl(text).toLocalFile()
    return text


# --------------------------------------------------------------------------
# Imagens: ícones (SVG do Lucide na cor pedida) e capas com cantos arredondados
# --------------------------------------------------------------------------
class IconProvider(QQuickImageProvider):
    """image://icone/<nome>/<cor> -> ícone do Lucide desenhado na cor pedida."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        sprite = (RESOURCES / "icons.svg").read_text(encoding="utf-8")
        self.symbols = {m.group(1): m.group(2) for m in re.finditer(
            r'<symbol id="i-([a-z0-9-]+)" viewBox="0 0 24 24">(.*?)</symbol>', sprite, re.S)}

    def requestImage(self, ident, size, requested):
        name, _, color = ident.partition("/")
        color = color.lstrip("#") or "ffffff"
        opacity = 1.0
        if len(color) == 8:            # #aarrggbb (cor com transparência vinda do QML)
            opacity = int(color[:2], 16) / 255
            color = color[2:]
        color = "#" + color
        fill = "none"
        if name.endswith("@fill"):
            name, fill = name[:-5], color
        body = self.symbols.get(name)
        if body is None:
            log.warning("Ícone desconhecido: %s", name)
            body = self.symbols.get("circle-help", "")
        width = requested.width() if requested.width() > 0 else 24
        height = requested.height() if requested.height() > 0 else width
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" '
               f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="{opacity:.3f}">{body}</svg>')
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter, QRectF(0, 0, width, height))
        painter.end()
        if size is not None:
            size.setWidth(width)
            size.setHeight(height)
        return image


def _outline(shape, cut, x, y, width, height) -> QPainterPath:
    """Contorno de uma caixa: "r" = cantos em degrau (retrô), "f" = canto de baixo à direita cortado (futurista)."""
    right, bottom = x + width, y + height
    cut = max(0, min(cut, width / 2, height / 2))
    if shape == "r":
        points = [(x + cut, y), (right - cut, y), (right - cut, y + cut), (right, y + cut), (right, bottom - cut),
                  (right - cut, bottom - cut), (right - cut, bottom), (x + cut, bottom), (x + cut, bottom - cut),
                  (x, bottom - cut), (x, y + cut), (x + cut, y + cut)]
    else:
        points = [(x, y), (right, y), (right, bottom - cut), (right - cut, bottom), (x, bottom)]
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*p) for p in points]))
    path.closeSubpath()
    return path


class FrameProvider(QQuickImageProvider):
    """image://moldura/<r|f>/<corte>/<espessura>/<largura>/<fundo>/<borda> -> caixa desenhada no tamanho pedido."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, ident, size, requested):
        shape, cut, thick, logical, fill, edge = ident.split("/")
        width, height = max(1, requested.width()), max(1, requested.height())
        scale = width / max(1, int(logical))          # a tela ampliada pede uma imagem maior
        cut, thick = float(cut) * scale, float(thick) * scale
        if shape == "r":
            cut, thick = round(cut), round(thick)
        out = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(Qt.GlobalColor.transparent)
        painter = QPainter(out)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, shape == "f")
        outer = _outline(shape, cut, 0, 0, width, height)
        if thick > 0:
            inner_cut = cut if shape == "r" else max(0, cut - thick * .586)
            inner = _outline(shape, inner_cut, thick, thick, max(1, width - 2 * thick), max(1, height - 2 * thick))
            painter.fillPath(outer.subtracted(inner), QColor("#" + edge))
            painter.fillPath(inner, QColor("#" + fill))
        else:
            painter.fillPath(outer, QColor("#" + fill))
        painter.end()
        if size is not None:
            size.setWidth(width)
            size.setHeight(height)
        return out


class LinesProvider(QQuickImageProvider):
    """image://linhas/onda/<valores> e image://linhas/roda/<valores>/<hoje> -> as linhas brancas, desenhadas com o que se jogou.

    <valores> são números inteiros separados por "-": um por semana na onda, um por dia na roda.
    """

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, ident, size, requested):
        kind, values, *rest = ident.split("/")
        values = [int(v) for v in values.split("-") if v.isdigit()] or [0]
        width, height = max(8, requested.width()), max(8, requested.height())
        out = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(Qt.GlobalColor.transparent)
        painter = QPainter(out)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if kind == "onda":
            self._wave(painter, values, width, height)
        else:
            self._wheel(painter, values, width, height, int(rest[0]) if rest else -1)
        painter.end()
        if size is not None:
            size.setWidth(width)
            size.setHeight(height)
        return out

    @staticmethod
    def _wave(painter, values, width, height, lines=15):
        # A altura é a diferença entre as semanas: quem tem um jogo de meses joga um pouco em todas, e sem descontar esse
        # tanto a onda virava um degrau.
        low, high = min(values), max(values)
        levels = [(.12 if v else 0) + .88 * (v - low) / (high - low) if high > low else (.5 if high else 0) for v in values]
        spread, step = len(values) + 6, 3 * height / 300

        def smooth(place, sigma):
            total = weight = 0
            for i in range(int(place - 3 * sigma) - 1, int(place + 3 * sigma) + 2):
                near = math.exp(-((place - i) / sigma) ** 2)
                weight += near
                total += near * levels[i] if 0 <= i < len(levels) else 0
            return total / weight

        peak = max(max(smooth(n / 2, 1.15) for n in range(2 * len(levels))), .001) if high else 1
        for line in range(lines):
            t = line / (lines - 1)
            sigma = 1.15 + 1.5 * t
            path = QPainterPath()
            x = 0.0
            while x <= width + step:
                rise = smooth(x / width * spread - 3, sigma) / peak
                y = height * (.86 + .10 * t - .66 * rise * (1 - t) ** 1.35)
                path.moveTo(x, y) if x == 0 else path.lineTo(x, y)
                x += step
            fade = QLinearGradient(0, 0, width, 0)
            color = QColor("#f4efe4")
            for stop, alpha in ((0, 0), (.14, .04), (.42, 1), (1, 1)):
                color.setAlphaF(alpha * (.95 - .80 * t))
                fade.setColorAt(stop, color)
            painter.setPen(QPen(QBrush(fade), 1.3 * height / 300))
            painter.drawPath(path)

    @staticmethod
    def _wheel(painter, values, width, height, today):
        side = min(width, height)
        inner = side * .27
        played = [v for n, v in enumerate(values) if v and n != today] or [0]
        low, high = min(played), max(max(played), 1)
        for day, value in enumerate(values):
            angle = math.tau * day / len(values) - math.pi / 2
            extra = max(0, min(1, (value - low) / max(1, high - low)))       # quanto passou do dia mais calmo
            reach = inner + side * (.03 + .19 * extra ** .55 if value else .008)
            color = QColor("#ff7a66" if day == today else "#f4efe4")
            color.setAlphaF(1 if day == today else (.9 if value else .28))
            pen = QPen(color, side * (.006 if day == today else .0019))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            reach = max(reach, inner + side * .05) if day == today else reach
            painter.drawLine(QPointF(width / 2 + inner * math.cos(angle), height / 2 + inner * math.sin(angle)),
                             QPointF(width / 2 + reach * math.cos(angle), height / 2 + reach * math.sin(angle)))


class CoverProvider(QQuickImageProvider):
    """image://capa/<corte ÷ largura>/<desfoque>/<arquivo> -> capa no tamanho pedido, com o canto cortado.

    Fazer isso aqui (e não com efeitos do QML) funciona em qualquer placa de vídeo,
    inclusive no modo de desenho por software. Corte 0 (retrô) deixa a imagem inteira.
    Quando a capa é mais alta que o lugar dela, aparece o meio; "?foco=0.2" no fim sobe para perto do topo (0 é o topo).
    """

    def __init__(self, covers_dir: Path):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.covers_dir = covers_dir

    def requestImage(self, ident, size, requested):
        parts = ident.split("/", 2)
        if len(parts) != 3:
            return QImage()
        try:
            name, _, focus = parts[2].partition("?foco=")
            cut, blur, focus = float(parts[0] or 0), int(parts[1] or 0), min(1, max(0, float(focus or .5)))
        except ValueError:
            return QImage()
        path = (self.covers_dir / name).resolve()
        if path.parent != self.covers_dir.resolve() or not path.is_file():
            return QImage()
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        source = reader.size()
        width = requested.width() if requested.width() > 0 else 300
        height = requested.height() if requested.height() > 0 else round(width * 1.5)
        if source.isValid() and source.width() > 0:
            # lê já reduzido (economiza memória com capas grandes) mantendo a proporção para o recorte
            scale = max(width / source.width(), height / source.height())
            if scale < 1:
                reader.setScaledSize(QSize(max(1, round(source.width() * scale)),
                                           max(1, round(source.height() * scale))))
        image = reader.read()
        if image.isNull():
            return QImage()
        if image.width() < width or image.height() < height or (image.width() > width and image.height() > height):
            image = image.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                 Qt.TransformationMode.SmoothTransformation)
        x = (image.width() - width) // 2
        y = int((image.height() - height) * focus)
        image = image.copy(x, y, width, height)
        if blur:
            # Desfoque barato (sem placa de vídeo): encolhe e estica duas vezes, em grades diferentes.
            for factor in (blur, max(2, blur // 3)):
                small = image.scaled(max(2, width // factor), max(2, height // factor),
                                     Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
                image = small.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        out = image
        if cut > 0:
            # apagar só o canto deixa a borda lisa (recortar com setClipPath deixava serrilhada) e não repinta a capa inteira
            out = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            corner = max(0, min(cut * width, width / 2, height / 2))
            triangle = QPainterPath(QPointF(width, height - corner))
            triangle.lineTo(width, height)
            triangle.lineTo(width - corner, height)
            triangle.closeSubpath()
            painter = QPainter(out)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
            painter.fillPath(triangle, QColor("black"))
            painter.end()
        if size is not None:
            size.setWidth(width)
            size.setHeight(height)
        return out


# --------------------------------------------------------------------------
# A ponte
# --------------------------------------------------------------------------
class Ponte(QObject):
    dataChanged = Signal()                       # algo mudou nos dados: telas abertas recarregam
    notice = Signal(str, str, str, str)          # tipo (ok/error/info/undo), texto, rótulo da ação, ação
    uiChanged = Signal()                         # tema, cor de destaque, tamanho das capas...
    openGame = Signal(int)                       # pedido para abrir um jogo (ex.: depois de desfazer)
    stopwatchChanged = Signal()                  # o cronômetro ligou, pausou, parou ou mudou de jogo
    stopwatchTick = Signal()                     # passou um segundo no cronômetro
    retrospectiveSeasonChanged = Signal()        # começou ou acabou dezembro com o app aberto
    stopwatchFound = Signal()                    # a cópia restaurada tinha um tempo contado e não guardado
    noticesGone = Signal(str)                    # avisos cuja ação deixou de valer ("*" = todos os que têm ação)

    def __init__(self, svc: servico.Servico, parent=None):
        super().__init__(parent)
        self.svc = svc
        self.window = None                       # janela principal (nativo.py preenche): mãe das janelas de arquivo
        self.dialog_override = None              # testes: função que responde no lugar da janela de arquivo
        self._ui = svc.ui()
        self._undo = {}                          # ficha -> o que uma ação rápida mudou
        self._watch_text = ""
        self._watch_saved = 0                    # segundos contados na última gravação
        self._watch_problem = False              # já avisou que não está conseguindo gravar
        self._season = svc.retrospective_season()
        self._day_timer = QTimer(self)               # o app pode ficar aberto na virada do dia
        self._day_timer.setInterval(DAY_CHECK_SECONDS * 1000)
        self._day_timer.timeout.connect(self._check_season)
        self._day_timer.start()
        self._watch_timer = QTimer(self)
        self._watch_timer.setInterval(200)
        self._watch_timer.timeout.connect(self._tick)
        self.dataChanged.connect(self._watch_changed)      # o jogo pode ter trocado de nome ou saído da biblioteca
        self._watch_changed()

    # ------------------------------------------------------------------
    # Constantes e personalização
    # ------------------------------------------------------------------
    @Slot(result="QVariant")
    def constants(self):
        return {
            "statuses": [{"key": k, "label": v, "hint": catalog.STATUS_HINTS[k]} for k, v in catalog.STATUSES.items()],
            "scores": [{"value": v, "label": lbl, "color": c, "ink": catalog.text_on(c)}
                       for v, (lbl, c) in sorted(catalog.SCORES.items())],
            "difficulties": [{"value": code, "label": f"{code} · {lbl}", "color": c, "ink": catalog.text_on(c)}
                             for code, (lbl, c) in catalog.DIFFICULTIES.items()],
            "sorts": [{"key": k, "label": v[0], "desc": v[2]} for k, v in library.SORTS.items()],
            "filterTitles": library.FILTER_TITLES,
            "panelFilters": list(library.PANEL_FILTERS),
            "filterTabs": {k: list(v) for k, v in library.FILTER_TABS.items()},
            "fieldStatuses": {k: list(v) for k, v in catalog.FIELD_STATUSES.items()},
            "interests": [{"key": k, "label": v} for k, v in catalog.INTERESTS.items()],
            "queueStatuses": list(catalog.QUEUE_STATUSES),
            "queueMax": store.QUEUE_MAX,
            "stalledDays": resumos.STALLED_DAYS,
            "version": servico.VERSION,
            "trashDays": store.TRASH_DAYS,
        }


    def _get_ui(self):
        return self._ui

    ui = Property("QVariant", _get_ui, notify=uiChanged)

    def _reload_ui(self):
        self._ui = self.svc.ui()
        self.uiChanged.emit()

    @Slot(str, "QVariant", result="QVariant")
    @_safe
    def setUi(self, name, value):
        self._ui = self.svc.set_ui(name, _plain(value))
        self.uiChanged.emit()
        return self._ui

    @Slot(str, result=str)
    def setting(self, name):
        return str(self.svc.setting(f"ui_{name}", "") or "")

    @Slot(str, str)
    def setSetting(self, name, value):
        self.svc.set_setting(f"ui_{name}", value)

    # ------------------------------------------------------------------
    # Avisos com ação (desfazer, abrir)
    # ------------------------------------------------------------------
    @Slot(str, result="QVariant")
    @_safe
    def runAction(self, action):
        """Executa a ação de um aviso: "undoDelete:<id>", "undoRestore:<arquivo>", "undo:<ficha>",
        "undoRename:<ficha>", "undoMany:<ficha>", "open:<id>"."""
        kind, _, arg = str(action).partition(":")
        if kind == "undoDelete":
            result = self.svc.undo_delete(int(arg))
            self.noticesGone.emit(f"undoDelete:{int(arg)}")   # o mesmo jogo pode ter um "Desfazer" ainda na tela
            self.dataChanged.emit()
            self.notice.emit("ok", f"“{result['name']}” voltou para a biblioteca.", "", "")
            return {"open": result["id"]}
        if kind == "undoRestore":
            with self._busy():
                result = self.svc.undo_restore(arg)
            self._after_restore()
            self.notice.emit("ok", "Pronto: a biblioteca de antes está de volta.", "", "")
            return {"go": "home"}
        if kind == "undoRename":
            undo = self._undo.pop(arg, None)
            if undo is None:
                raise ValueError("Não dá mais para desfazer essa ação.")
            count = self.svc.undo_rename(undo)
            self.dataChanged.emit()
            self.notice.emit("ok", f"Desfeito: “{undo['old']}” voltou em {catalog.plural(count, 'jogo', 'jogos')}.", "", "")
            return {}
        if kind == "undoMany":
            undo = self._undo.pop(arg, None)
            if undo is None:
                raise ValueError("Não dá mais para desfazer essa ação.")
            count = self.svc.undo_many(undo)
            self.dataChanged.emit()
            kept = len(undo) - count
            rest = f" {catalog.plural(kept, 'jogo mudou', 'jogos mudaram')} depois disso e ficou como está." if kept == 1 else (
                f" {kept} jogos mudaram depois disso e ficaram como estão." if kept else "")
            self.notice.emit("ok", f"Desfeito em {catalog.plural(count, 'jogo', 'jogos')}.{rest}", "", "")
            return {}
        if kind == "undo":
            snap = self._undo.pop(arg, None)
            if snap is None:
                raise ValueError("Não dá mais para desfazer essa ação.")
            game = self.svc.undo_quick_status(snap)
            self.dataChanged.emit()
            self.notice.emit("ok", f"Desfeito: “{game['name']}” voltou para {game['statusLabel']}.", "", "")
            return {}
        if kind == "open":
            return {"open": int(arg)}
        if kind == "go":
            page, _, tab = arg.partition(":")
            return {"go": page, "tab": tab}
        return {}

    def _remember_undo(self, undo) -> str:
        token = uuid.uuid4().hex[:12]
        self._undo[token] = undo
        while len(self._undo) > 20:
            self._undo.pop(next(iter(self._undo)))
        return token

    @Slot(result="QVariant")
    def startupNotes(self):
        """Avisos para mostrar uma vez, quando a janela abre."""
        notes = []
        if self.svc.upgraded_from:
            notes.append({"kind": "ok", "text": f"Seus dados foram atualizados para a versão {servico.VERSION}. "
                                                "Uma cópia de como estavam ficou guardada nas cópias automáticas."})
        if self.svc.daily_problem:
            notes.append({"kind": "error", "text": f"A cópia diária dos seus dados não foi feita: {self.svc.daily_problem}. "
                                                   "Resolva isso antes de cadastrar coisas novas."})
        if self.svc.newer_data:
            notes.append({"kind": "info", "text": "Estes dados já foram usados numa versão mais nova do Masterizando Games. "
                                                  "Tudo continua funcionando, mas prefira abrir a versão mais nova."})
        reduced = os.environ.pop("BACKLOG_ESCALA_REDUZIDA", "")
        if ">" in reduced:
            label = {"1": "o tamanho normal", "1.1": "110%", "1.25": "125%", "1.5": "150%"}
            before, _, now = reduced.partition(">")
            notes.append({"kind": "info", "text": f"A interface em {label.get(before, before)} não cabe nesta tela, "
                                                  f"então o app abriu em {label.get(now, now)}."})
        return notes

    @Slot(result="QVariant")
    def scalesThatFit(self):
        """Tamanhos da interface com que a janela cabe na tela de agora (os outros ficam apagados em Ajustes)."""
        try:
            factor = float(os.environ.get("BACKLOG_ESCALA") or 1)
        except ValueError:
            factor = 1.0
        screens = [(g.width() * factor, g.height() * factor)
                   for g in (s.availableGeometry() for s in QGuiApplication.screens())]
        return [k for k in reversed(desktop.UI_SCALES) if k == "1" or not screens or desktop.scale_fits(screens, k)]

    def run_background_tasks(self):
        """Chamado pelo nativo.py depois que a janela abriu: cópia automática da semana, fora da tela."""
        if os.environ.get("BACKLOG_TESTE") == "1":      # o teste não faz (nem apaga) cópias na pasta da pessoa
            return

        def work():
            try:
                done = self.svc.auto_backup_if_due()
            except Exception as exc:  # noqa: BLE001 - a pessoa precisa saber que está sem a cópia da semana
                log.exception("A cópia automática falhou")
                reason = str(exc) if type(exc) in OWN_MESSAGES else erros.explicar(exc)
                self.notice.emit("error", "A cópia automática da semana não foi feita"
                                 + (f": {reason.rstrip('.')}" if reason else "")
                                 + ". O aplicativo tenta de novo na próxima vez que abrir.",
                                 "Ver ajustes", "go:settings:dados")
                return
            if done:
                log.info("Cópia automática salva em %s", done)
                self.notice.emit("info", f"Cópia automática da semana salva em {Path(done).parent}.", "", "")
        threading.Thread(target=work, name="copia-automatica", daemon=True).start()

    # ------------------------------------------------------------------
    # Janelas de arquivo (presas à janela do app, lembrando a última pasta)
    # ------------------------------------------------------------------
    @contextmanager
    def _busy(self):
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            yield
        finally:
            QGuiApplication.restoreOverrideCursor()

    def _ask(self, kind, title, filters="", save_name="", multiple=False, folder=False) -> list:
        """Mostra a janela de abrir/salvar e devolve a lista de caminhos escolhidos (vazia se cancelou)."""
        if self.dialog_override is not None:
            chosen = self.dialog_override(kind, title, save_name)
            return [str(c) for c in (chosen if isinstance(chosen, (list, tuple)) else [chosen]) if c]
        start = self.svc.setting(f"dir_{kind}", "") or ""
        if not start or not Path(start).is_dir():
            start = str(Path.home())
        dialog = QFileDialog(None, title, start, filters)
        if folder:
            dialog.setFileMode(QFileDialog.FileMode.Directory)
            dialog.setOption(QFileDialog.Option.ShowDirsOnly, True)
        elif save_name:
            dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
            dialog.setFileMode(QFileDialog.FileMode.AnyFile)
            dialog.selectFile(save_name)
            dialog.setDefaultSuffix(Path(save_name).suffix.lstrip("."))
        else:
            dialog.setFileMode(QFileDialog.FileMode.ExistingFiles if multiple else QFileDialog.FileMode.ExistingFile)
        if self.window is not None:
            dialog.winId()                               # cria a janela para poder dizer quem é a mãe dela
            handle = dialog.windowHandle()
            if handle is not None:
                handle.setTransientParent(self.window)
            dialog.setWindowModality(Qt.WindowModality.WindowModal)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        files = [f for f in dialog.selectedFiles() if f] if accepted else []
        dialog.deleteLater()
        if files:
            last = Path(files[0]) if folder else Path(files[0]).parent
            try:
                self.svc.set_setting(f"dir_{kind}", str(last))
            except Exception:  # noqa: BLE001 - lembrar a pasta é só um conforto
                log.exception("Não consegui lembrar a pasta")
        return files

    # ------------------------------------------------------------------
    # Biblioteca e jogos
    # ------------------------------------------------------------------
    @Slot("QVariant", result="QVariant")
    @_safe
    def library(self, args):
        return self.svc.library(_plain(args) or {})

    @Slot(int, result="QVariant")
    @_safe
    def game(self, game_id):
        return self.svc.game(game_id)

    @Slot("QVariant", int, result="QVariant")
    @_safe
    def neighbors(self, args, game_id):
        return self.svc.neighbors(_plain(args) or {}, game_id)

    @Slot(str, result="QVariant")
    def findGames(self, name):
        return self.svc.find_games(name[:200])

    @Slot(str, str, result="QVariant")
    def pickGames(self, query, scope):
        return self.svc.pick_games(query[:100], scope)

    @Slot(result="QVariant")
    def taxonomy(self):
        tax = self.svc.taxonomy()
        return {"consoles": tax["consoles"], "genres": tax["genres"], "types": tax["types"],
                "completions": self.svc.completions()}

    @Slot(str, result=str)
    def lastStatus(self, wanted):
        if wanted in catalog.STATUSES:
            return wanted
        last = self.svc.setting("last_status")
        return last if last in catalog.STATUSES else "playing"

    def _note_created(self, created):
        for item in created or []:
            self.notice.emit("info", f"“{item['value']}” é novo: entrou na lista de {item['label']}s.", "", "")

    @Slot("QVariant", str, bool, result="QVariant")
    @_safe
    def addGame(self, data, cover_file, confirm_dup):
        result = self.svc.add_game(_plain(data) or {}, cover_file=cover_file, confirm_dup=confirm_dup)
        if "id" in result:
            self._note_created(result.get("created"))
            self.dataChanged.emit()
        return result

    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def updateGame(self, game_id, data):
        result = self.svc.update_game(game_id, _plain(data) or {})
        self._note_created(result.get("created"))
        self.dataChanged.emit()
        return result

    @Slot(int, str, result="QVariant")
    @_safe
    def quickStatus(self, game_id, status):
        """Muda a situação com um clique (Início, ações rápidas) e oferece Desfazer."""
        result, undo = self.svc.quick_status(game_id, status)
        token = self._remember_undo(undo)
        self.dataChanged.emit()
        game = result["game"]
        extra = " A data de hoje foi anotada." if result["auto"] else ""
        self.notice.emit("undo", f"“{game['name']}” agora está em {game['statusLabel']}.{extra}", "Desfazer",
                         f"undo:{token}")
        return result

    @Slot("QVariant", "QVariant", bool, result="QVariant")
    @_safe
    def updateMany(self, game_ids, data, dates):
        """Muda situação, console ou gênero de vários jogos e oferece um só Desfazer para todos."""
        result = self.svc.update_many(_plain(game_ids) or [], _plain(data) or {}, bool(dates))
        if not result["changed"]:
            self.notice.emit("info", "Nada mudou: esses jogos já estavam assim.", "", "")
            return {"changed": 0}
        self._note_created(result["created"])
        token = self._remember_undo(result["undo"])
        self.dataChanged.emit()
        self.notice.emit("undo", f"{catalog.plural(result['changed'], 'jogo mudou', 'jogos mudaram')}.", "Desfazer",
                         f"undoMany:{token}")
        return {"changed": result["changed"]}

    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def finishGame(self, game_id, data):
        """"Zerei": passa o jogo para Zerado já com data, tempo, nota e 100%."""
        fields = dict(_plain(data) or {})
        fields["status"] = "played"
        result = self.svc.update_game(game_id, fields)
        self._note_created(result.get("created"))
        with self.svc.db() as db:
            count = db.execute("SELECT COUNT(*) FROM games WHERE status = 'played'").fetchone()[0]
        self.notice.emit("ok", f"“{result['game']['name']}” zerado. É o seu {count}º jogo zerado!", "Abrir",
                         f"open:{game_id}")
        self.dataChanged.emit()
        return result

    @Slot(int, result="QVariant")
    @_safe
    def touchGame(self, game_id):
        self.svc.touch_game(game_id)
        self.dataChanged.emit()
        return {}

    @Slot(int, result="QVariant")
    @_safe
    def deleteGame(self, game_id):
        result = self.svc.delete_game(game_id)
        self.noticesGone.emit(f"open:{game_id}")
        self.dataChanged.emit()
        self.notice.emit("undo", f"“{result['name']}” foi removido da biblioteca.", "Desfazer",
                         f"undoDelete:{result['trashId']}")
        return result

    @Slot(int, result="QVariant")
    @_safe
    def undoDelete(self, trash_id):
        return self.runAction(f"undoDelete:{trash_id}")

    @Slot(result="QVariant")
    def trash(self):
        return self.svc.trash()

    # Próximos ----------------------------------------------------------
    @Slot(int, result="QVariant")
    @_safe
    def queueAdd(self, game_id):
        message = self.svc.queue_add(game_id)
        self.dataChanged.emit()
        self.notice.emit("ok", message, "", "")
        return {}

    @Slot(int, result="QVariant")
    @_safe
    def queueRemove(self, game_id):
        self.svc.queue_remove(game_id)
        self.dataChanged.emit()
        return {}

    @Slot(int, int, result="QVariant")
    @_safe
    def queueMove(self, game_id, step):
        self.svc.queue_move(game_id, step)
        self.dataChanged.emit()
        return {}

    # Rejogadas ---------------------------------------------------------
    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def addReplay(self, game_id, data):
        game = self.svc.add_replay(game_id, _plain(data) or {})
        self.dataChanged.emit()
        self.notice.emit("ok", "Rejogada registrada.", "", "")
        return {"game": game}

    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def updateReplay(self, replay_id, data):
        game = self.svc.update_replay(replay_id, _plain(data) or {})
        self.dataChanged.emit()
        return {"game": game}

    @Slot(int, result="QVariant")
    @_safe
    def deleteReplay(self, replay_id):
        game = self.svc.delete_replay(replay_id)
        self.dataChanged.emit()
        return {"game": game}

    # Retrospectiva: só em dezembro ------------------------------------
    def _check_season(self):
        season = self.svc.retrospective_season()
        if season != self._season:
            self._season = season
            self.retrospectiveSeasonChanged.emit()

    retrospectiveSeason = Property(bool, lambda self: self._season, notify=retrospectiveSeasonChanged)

    # Cronômetro e tempo anotado ----------------------------------------
    def _watch_changed(self):
        self._watch = self.svc.stopwatch()
        if self._watch["running"]:
            self._watch_timer.start()
        else:
            self._watch_timer.stop()
        self._watch_saved = self.svc.stopwatch_seconds()
        self.stopwatchChanged.emit()
        self._tick()

    def _tick(self):
        seconds = self.svc.stopwatch_seconds()
        text = catalog.fmt_hms(seconds) or "0:00:00"
        if text != self._watch_text:
            self._watch_text = text
            self.stopwatchTick.emit()
        if seconds - self._watch_saved >= WATCH_SAVE_SECONDS:
            self._watch_saved = seconds
            self.saveStopwatch()

    @Slot()
    def saveStopwatch(self):
        """Grava o que foi contado até aqui. Também é chamado ao fechar o app."""
        try:
            self.svc.save_stopwatch()
            self._watch_problem = False
        except Exception as exc:  # noqa: BLE001 - o cronômetro continua contando na memória
            log.exception("Não consegui gravar o cronômetro")
            if not self._watch_problem:
                self._watch_problem = True
                reason = erros.explicar(exc)
                self.notice.emit("error", "O cronômetro continua contando, mas não estou conseguindo gravar o tempo"
                                 + (f": {reason}" if reason else "") + ". Se o aplicativo fechar agora, ele se perde.", "", "")

    stopwatch = Property("QVariant", lambda self: self._watch, notify=stopwatchChanged)
    stopwatchText = Property(str, lambda self: self._watch_text, notify=stopwatchTick)

    @Slot(int, result="QVariant")
    @_safe
    def startStopwatch(self, game_id):
        self.svc.start_stopwatch(game_id)
        self._watch_changed()
        return {}

    @Slot(result="QVariant")
    @_safe
    def pauseStopwatch(self):
        self.svc.pause_stopwatch()
        self._watch_changed()
        return {}

    @Slot(result="QVariant")
    def stopwatchParts(self):
        """O tempo contado, separado para os três campos: {h, m, s}."""
        return clock_parts(self.svc.stopwatch_seconds())

    @Slot("QVariant", result="QVariant")
    @_safe
    def finishStopwatch(self, data):
        game = self.svc.finish_stopwatch(_plain(data) or {})
        self.dataChanged.emit()
        self.notice.emit("ok", f"Tempo guardado em “{game['name']}”. Total: {game['playtimeEdit']}.", "", "")
        return {"game": game}

    @Slot(result="QVariant")
    @_safe
    def discardStopwatch(self):
        self.svc.discard_stopwatch()
        self._watch_changed()
        return {}

    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def addTime(self, game_id, data):
        game = self.svc.add_time(game_id, _plain(data) or {})
        self.dataChanged.emit()
        self.notice.emit("ok", f"Tempo anotado em “{game['name']}”. Total: {game['playtimeEdit']}.", "", "")
        return {"game": game}

    @Slot(int, "QVariant", result="QVariant")
    @_safe
    def updateSession(self, session_id, data):
        game = self.svc.update_session(session_id, _plain(data) or {})
        self.dataChanged.emit()
        return {"game": game}

    @Slot(int, result="QVariant")
    @_safe
    def deleteSession(self, session_id):
        game = self.svc.delete_session(session_id)
        self.dataChanged.emit()
        return {"game": game}

    # ------------------------------------------------------------------
    # Capas e imagens do perfil
    # ------------------------------------------------------------------
    @Slot(result=bool)
    def clipboardHasCover(self):
        """O que está copiado é uma imagem (ou um arquivo de imagem) e não um texto: o Ctrl+V vai para a capa."""
        mime = QGuiApplication.clipboard().mimeData()
        if mime is None:
            return False
        if mime.hasUrls():
            return any(u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in COVER_SUFFIXES for u in mime.urls())
        return mime.hasImage() and not mime.hasText()

    def _image_from_clipboard(self):
        mime = QGuiApplication.clipboard().mimeData()
        if mime is not None and mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile():
                    return self.svc.save_cover_file(url.toLocalFile())
        image = QGuiApplication.clipboard().image()
        if image.isNull():
            raise ValueError("Não tem imagem copiada. Copie uma imagem e tente de novo.")
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        return self.svc.save_cover_bytes(bytes(buffer.data()))

    def _stage_image(self, source, title="Escolher a capa"):
        """Guarda uma imagem em capas/. Devolve o nome do arquivo, ou "" se a pessoa cancelou."""
        if source == "arquivo":
            files = self._ask("image", title, IMAGE_FILTER)
            return self.svc.save_cover_file(files[0]) if files else ""
        if source == "colar":
            return self._image_from_clipboard()
        text = str(source or "")
        if re.match(r"^(https?|ftp):", text, re.I):
            raise ValueError("Essa imagem está na internet, e o Masterizando Games trabalha sem internet. "
                             "Salve a imagem no computador (ou copie a imagem) e use Ctrl+V.")
        return self.svc.save_cover_file(_local_path(text))

    @Slot(str, result="QVariant")
    @_safe
    def stageCover(self, source):
        """Guarda uma capa para um jogo que ainda vai ser cadastrado.

        source: "arquivo" (abre a janela de escolher), "colar" ou o endereço de um arquivo arrastado.
        Devolve {"file": nome, "url": imagem} ou {} se a pessoa cancelou.
        """
        name = self._stage_image(source)
        return {"file": name, "url": self.svc.cover_url(name)} if name else {}

    @Slot(str)
    def discardCover(self, name):
        self.svc.discard_cover(name)

    @Slot(int, str, result="QVariant")
    @_safe
    def setCover(self, game_id, source):
        name = self._stage_image(source)
        if not name:
            return {}
        url = self.svc.set_cover(game_id, name)
        self.dataChanged.emit()
        self.notice.emit("ok", "Capa atualizada.", "", "")
        return {"file": name, "url": url}

    @Slot(int, result="QVariant")
    @_safe
    def removeCover(self, game_id):
        self.svc.remove_cover(game_id)
        self.dataChanged.emit()
        self.notice.emit("ok", "Capa removida.", "", "")
        return {}

    @Slot(str, result="QVariant")
    @_safe
    def setGoal(self, text):
        count = self.svc.set_goal(text)
        self.dataChanged.emit()
        self.notice.emit("ok", f"Meta do ano: {catalog.plural(count, 'jogo zerado', 'jogos zerados')}." if count
                         else "Meta do ano tirada.", "", "")
        return {"goal": count}

    # ------------------------------------------------------------------
    # Início, sugestão, diário, estatísticas e favoritos
    # ------------------------------------------------------------------
    @Slot(result="QVariant")
    @_safe
    def home(self):
        return self.svc.home()

    @Slot(int, result="QVariant")
    @_safe
    def rhythm(self, year):
        """Quanto se jogou por semana e por dia: o desenho das linhas."""
        return self.svc.ritmo(year)

    @Slot(result="QVariant")
    @_safe
    def suggestOptions(self):
        return self.svc.suggest_options()

    @Slot("QVariant", result="QVariant")
    @_safe
    def suggest(self, filters):
        return self.svc.suggest(_plain(filters) or {})

    @Slot("QVariant", result="QVariant")
    @_safe
    def diary(self, args):
        return self.svc.diary(_plain(args) or {})

    @Slot(str, result="QVariant")
    @_safe
    def yearSummary(self, year):
        return self.svc.year_summary(year or None)

    @Slot(str, result=str)
    def askImagePath(self, name):
        """Onde salvar uma imagem gerada pelo app (resumo do ano). Devolve "" se a pessoa cancelou."""
        files = self._ask("export", "Salvar a imagem", "Imagem PNG (*.png)", save_name=name)
        if not files:
            return ""
        return files[0] if files[0].lower().endswith(".png") else files[0] + ".png"

    @Slot(str, result="QVariant")
    @_safe
    def retrospective(self, year):
        return self.svc.retrospective(year or None)

    @Slot(result="QVariant")
    @_safe
    def stats(self):
        return self.svc.stats()

    @Slot(result="QVariant")
    @_safe
    def favorites(self):
        return self.svc.favorites()

    @Slot("QVariant", result="QVariant")
    @_safe
    def saveFavorites(self, ids):
        self.svc.save_favorites([int(i or 0) for i in (_plain(ids) or [])])
        self.dataChanged.emit()
        return {}

    @Slot(int, result="QVariant")
    @_safe
    def addFavorite(self, game_id):
        message = self.svc.add_favorite(game_id)
        self.dataChanged.emit()
        self.notice.emit("ok", message, "", "")
        return {}

    @Slot(int, result="QVariant")
    @_safe
    def removeFavorite(self, game_id):
        self.svc.remove_favorite(game_id)
        self.dataChanged.emit()
        return {}

    # ------------------------------------------------------------------
    # Ajustes
    # ------------------------------------------------------------------
    @Slot(result="QVariant")
    def settingsInfo(self):
        return self.svc.settings_info()

    @Slot(str, result="QVariant")
    @_safe
    def setJourney(self, text):
        self.svc.set_journey(text)
        self.dataChanged.emit()
        self.notice.emit("ok", "Data de início da jornada salva.", "", "")
        return {}

    @Slot(str, str, "QVariant", result="QVariant")
    @_safe
    def saveLists(self, consoles, genres, types):
        self.svc.save_lists(consoles, genres, _plain(types) or [])
        self.dataChanged.emit()
        self.notice.emit("ok", "Listas salvas.", "", "")
        return {}

    @Slot(result="QVariant")
    @_safe
    def resetGenres(self):
        self.svc.reset_genres()
        self.dataChanged.emit()
        self.notice.emit("ok", "Gêneros e subgêneros voltaram para a lista padrão.", "", "")
        return {}

    @Slot(str, result="QVariant")
    @_safe
    def valueCounts(self, kind):
        return self.svc.value_counts(kind)

    @Slot(str, str, str, str, result="QVariant")
    @_safe
    def renameValue(self, kind, old, new, genre):
        with self._busy():
            result = self.svc.rename_value(kind, old, new, genre)
        token = self._remember_undo(result["undo"])
        self.dataChanged.emit()
        self.notice.emit("undo", f"“{old}” agora é “{' '.join(new.split())}” em "
                                 f"{catalog.plural(result['changed'], 'jogo', 'jogos')} e nas listas.", "Desfazer",
                         f"undoRename:{token}")
        return {"changed": result["changed"]}

    @Slot(bool, result="QVariant")
    @_safe
    def bulkCovers(self, replace):
        paths = self._ask("image", "Escolher as capas (o nome do arquivo é o nome do jogo)", IMAGE_FILTER,
                          multiple=True)
        if not paths:
            return {"cancelled": True}
        with self._busy():
            messages = self.svc.bulk_covers(paths, replace=replace)
        self.dataChanged.emit()
        for m in messages:
            self.notice.emit(m["kind"], m["text"], "", "")
        return {"messages": messages}

    @Slot(result="QVariant")
    @_safe
    def makeBackup(self):
        files = self._ask("backup", "Salvar a cópia de segurança", "Cópia do Masterizando Games (*.zip)",
                          save_name=self.svc.backup_name())
        if not files:
            return {"cancelled": True}
        dest = files[0] if files[0].lower().endswith(".zip") else files[0] + ".zip"
        with self._busy():
            info = self.svc.make_backup(dest, remember=False)
            place = dest
            self.svc.remember_backup()           # só depois de a cópia estar no lugar escolhido
        self.notice.emit("ok", f"Cópia salva com {info['games']} jogo(s) e {info['covers']} imagem(ns): {place}", "", "")
        if info["missing"]:
            self.notice.emit("info", "Atenção: " + catalog.plural(
                info["missing"], "imagem não foi encontrada na pasta das capas e ficou", "imagens não foram encontradas na "
                "pasta das capas e ficaram") + " fora da cópia. Os jogos foram todos.", "", "")
        return info

    @Slot(result=str)
    def chooseBackup(self):
        try:
            files = self._ask("backup", "Escolher a cópia de segurança", "Cópia do Masterizando Games (*.zip *.db)")
        except (ValueError, OSError) as exc:     # só no Android, onde o arquivo escolhido é copiado antes
            log.exception("Não consegui trazer a cópia escolhida")
            self.notice.emit("error", str(exc) if type(exc) is ValueError else
                             f"Não consegui ler esse arquivo: {erros.explicar(exc) or 'tente de novo'}.", "", "")
            return ""
        return files[0] if files else ""

    def _after_restore(self):
        """Os dados inteiros mudaram: relê a personalização e avisa as telas."""
        self._reload_ui()
        self._undo.clear()
        self.noticesGone.emit("*")               # "Desfazer" e "Abrir" antigos apontariam para a biblioteca de antes
        self.dataChanged.emit()
        if self._watch["recovered"]:
            self.stopwatchFound.emit()

    @Slot(str, result="QVariant")
    @_safe
    def restoreBackup(self, path):
        with self._busy():
            result = self.svc.restore(path)
        self._after_restore()
        if result["undo"]:
            self.notice.emit("undo", result["message"] + " A biblioteca de antes ficou guardada.", "Desfazer",
                             f"undoRestore:{result['undo']}")
        else:
            self.notice.emit("ok", result["message"], "", "")
        return result

    @Slot(str, result="QVariant")
    @_safe
    def wipeLibrary(self, word):
        """Começar do zero. `word` é a palavra que a pessoa escreveu para confirmar."""
        with self._busy():
            result = self.svc.wipe(word)
        self._after_restore()
        self.notice.emit("undo", "Pronto: o Masterizando Games está vazio. O que havia antes ficou guardado neste computador.", "Desfazer",
                         f"undoRestore:{result['undo']}")
        return result

    @Slot(result="QVariant")
    @_safe
    def chooseAutoBackupFolder(self):
        files = self._ask("auto", "Escolher a pasta das cópias automáticas", folder=True)
        if not files:
            return {"cancelled": True}
        self.svc.set_auto_backup(folder=files[0], enabled=True)
        done = None
        with self._busy():
            done = self.svc.auto_backup_if_due(force=True)
        self.notice.emit("ok", "Cópia automática ligada. " + ("A primeira cópia já foi feita." if done else
                               "A primeira cópia sai quando você tiver jogos na biblioteca."), "", "")
        return {"folder": files[0]}

    @Slot(bool, result="QVariant")
    @_safe
    def setAutoBackup(self, enabled):
        self.svc.set_auto_backup(enabled=enabled)
        return {}

    @Slot(bool, result="QVariant")
    @_safe
    def importPreview(self, overwrite):
        files = self._ask("sheet", "Escolher a planilha", "Planilha do Excel (*.xlsx)")
        if not files:
            return {"cancelled": True}
        with self._busy():
            return self.svc.import_preview(files[0], overwrite=overwrite)

    @Slot(str, bool, result="QVariant")
    @_safe
    def importConfirm(self, token, overwrite):
        with self._busy():
            message = self.svc.import_confirm(token, overwrite=overwrite)
        self.dataChanged.emit()
        self.notice.emit("ok", message, "", "")
        return {"message": message}

    @Slot(result="QVariant")
    @_safe
    def exportSheet(self):
        files = self._ask("sheet", "Salvar a planilha", "Planilha do Excel (*.xlsx)", save_name=self.svc.export_name())
        if not files:
            return {"cancelled": True}
        dest = files[0] if files[0].lower().endswith(".xlsx") else files[0] + ".xlsx"
        with self._busy():
            self.svc.export_sheet(dest)
            place = dest
        self.notice.emit("ok", f"Planilha salva em {place}", "", "")
        return {"path": place}

    @Slot()
    def openDataFolder(self):
        self.openFolder(str(self.svc.data_dir))

    @Slot(str)
    def openFolder(self, path):
        if not path or not desktop.open_path(path):
            self.notice.emit("info", f"Não consegui abrir a pasta. Ela fica em {path}", "", "")

    @Slot(bool, result="QVariant")
    @_safe
    def menuEntry(self, install):
        try:
            if install:
                desktop.install_menu_entry(RESOURCES / "icon-256.png")
                self.notice.emit("ok", "Pronto: o Masterizando Games está no menu de aplicativos.", "", "")
            else:
                desktop.remove_menu_entry()
                self.notice.emit("ok", "Atalho removido do menu de aplicativos.", "", "")
        except (OSError, RuntimeError) as exc:
            reason = str(exc) if isinstance(exc, RuntimeError) else erros.explicar(exc)
            log.warning("Atalho do menu: %s", exc)
            raise ValueError(f"Não consegui mexer no atalho: {reason or 'o motivo está no registro (backlog.log)'}") from None
        return {}

    @Slot(bool, result="QVariant")
    @_safe
    def setSoftwareRender(self, on):
        self.svc.set_software_render(on)
        return {}

    # ------------------------------------------------------------------
    # Janela: tamanho e posição lembrados entre uma abertura e outra
    # ------------------------------------------------------------------
    @Slot(result="QVariant")
    def windowState(self):
        try:
            state = json.loads(self.svc.setting("ui_window", "") or "{}")
        except ValueError:
            state = {}
        return state if isinstance(state, dict) else {}

    @Slot(int, int, int, int, bool)
    def saveWindowState(self, x, y, width, height, maximized):
        try:
            self.svc.set_setting("ui_window", json.dumps({"x": x, "y": y, "w": width, "h": height, "max": maximized}))
        except Exception:  # noqa: BLE001 - fechar a janela nunca pode falhar por causa disso
            log.exception("Não consegui guardar o tamanho da janela")

    # ------------------------------------------------------------------
    # Utilidades para a tela
    # ------------------------------------------------------------------
    @Slot(str, result=str)
    def normalizeDate(self, text):
        """Data digitada -> dd/mm/aaaa (ou o texto original se não der para entender)."""
        try:
            iso = catalog.parse_date(text)
        except ValueError:
            return text
        return catalog.fmt_date(iso) if iso else ""

    @Slot(result=str)
    def today(self):
        from datetime import date
        return catalog.fmt_date(date.today().isoformat())

    @Slot(str, result=str)
    def consoleColor(self, name):
        return catalog.console_color(name) if name else ""

    @Slot(str, result=str)
    def inkOn(self, color):
        return catalog.text_on(color) if color else "#ffffff"

    @Slot(result=str)
    def newId(self):
        return uuid.uuid4().hex
