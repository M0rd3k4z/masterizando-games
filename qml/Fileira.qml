import QtQuick

// Botões de filtro ou abas: no computador quebram em várias linhas; no celular ficam numa só, que corre com o dedo.
Flickable {
    id: f
    default property alias conteudo: itens.data
    property alias spacing: itens.spacing
    implicitHeight: itens.height
    // soma direta dos botões: medir a posição deles, ao girar o celular, dava uma volta sem fim
    readonly property real ocupado: {
        var t = 0
        for (var i = 0; i < itens.children.length; ++i) {
            var b = itens.children[i]
            if (b.visible && b.width > 0) t += b.width + itens.spacing
        }
        return Math.max(0, t - itens.spacing)
    }
    contentWidth: Tema.celular ? ocupado : width
    contentHeight: itens.height
    flickableDirection: Flickable.HorizontalFlick
    boundsBehavior: Flickable.StopAtBounds
    interactive: contentWidth > width
    Flow {
        id: itens
        width: Tema.celular ? 4000 : f.width
        spacing: 8
    }
}
