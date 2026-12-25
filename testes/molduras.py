"""Procura o que passa da moldura: texto, botão ou campo para fora da janelinha ou do cartão em que está."""
import shiboken6
from PySide6.QtCore import QMetaObject, QObject, QPointF

FOLGA = 1.5                                            # arredondamento de tela ampliada
JANELINHAS = ("Janela_", "Zerar_", "Tempo_", "Sugerir_", "Meta_", "MudarVarios_", "EscolherJogo_", "Confirmar_", "LimparTudo_")
CONTEUDO = ("Botao_", "Rotulo_", "Campo_", "CampoLista_", "Lista_", "Segmentos_", "Etiqueta2_", "Interruptor_", "QQuickText")
MOLDURAS = ("Caixa_", "Painel_")


def classe(objeto):
    return objeto.metaObject().className()


def janelinhas(j):
    vistas = {}
    for raiz in (j.janela, j.janela.contentItem()):
        for o in raiz.findChildren(QObject):
            if shiboken6.isValid(o) and classe(o).startswith(JANELINHAS) and o.property("contentItem") is not None:
                vistas[id(o)] = o
    return list(vistas.values())


def _limites(item):
    a, b = item.mapToScene(QPointF(0, 0)), item.mapToScene(QPointF(item.width(), 0))
    return a.x(), b.x()


def _pecas(j, raiz):
    return [i for i in j.itens(raiz) if i.isVisible() and i.width() > 0 and i.height() > 0 and i.opacity() > 0
            and classe(i).startswith(CONTEUDO)]


def _nome(item):
    return f"{classe(item).split('_')[0]} «{str(item.property('text') or item.property('texto') or '')[:30]}»"


def vazamentos_da_janelinha(j, popup):
    corpo = popup.property("contentItem")
    esquerda, direita = _limites(corpo)
    return [f"{_nome(i)} passa {round(max(_limites(i)[1] - direita, esquerda - _limites(i)[0]), 1)}"
            for i in _pecas(j, corpo) if _limites(i)[1] > direita + FOLGA or _limites(i)[0] < esquerda - FOLGA]


def _recorta(item, ate):
    """Alguma área que recorta o conteúdo (lista que rola, por exemplo) entre o item e a moldura?"""
    while item is not None and item is not ate:
        if item.clip():
            return True
        item = item.parentItem()
    return False


def vazamentos_da_tela(j):
    ruins = set()
    for moldura in j.itens():
        if not moldura.isVisible() or not classe(moldura).startswith(MOLDURAS) or moldura.width() < 60:
            continue
        esquerda, direita = _limites(moldura)
        for i in _pecas(j, moldura):
            passa = max(_limites(i)[1] - direita, esquerda - _limites(i)[0])
            if passa > FOLGA and not _recorta(i.parentItem(), moldura):
                ruins.add(f"{_nome(i)} passa {round(passa, 1)} de {classe(moldura).split('_')[0]} de {round(moldura.width())}")
    return sorted(ruins)


def depois_de_assentar(j, medir):
    """A tela se arruma por um instante ao abrir: só conta o que continua fora do lugar."""
    ruins = medir()
    for _ in range(5):
        if not ruins:
            break
        j.esperar(150)
        ruins = medir()
    return ruins


def abrir(j, popup):
    QMetaObject.invokeMethod(popup, "open")
    j.esperar(120)


def fechar(j, popup):
    QMetaObject.invokeMethod(popup, "close")
    j.esperar(60)
