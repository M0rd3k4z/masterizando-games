import QtQuick

// Botões de filtro ou abas: no computador quebram em várias linhas; no celular ficam numa só, que corre com o dedo.
Flickable {
    id: f
    default property alias conteudo: itens.data
    property alias spacing: itens.spacing
    implicitHeight: itens.height
    property real ocupado: 0             // medido depois de arrumar os botões: ao girar o celular, medir junto dava uma volta sem fim
    function medir() { ocupado = itens.childrenRect.width }
    contentWidth: Tema.celular ? ocupado : width
    contentHeight: itens.height
    flickableDirection: Flickable.HorizontalFlick
    boundsBehavior: Flickable.StopAtBounds
    interactive: contentWidth > width
    Flow {
        id: itens
        width: Tema.celular ? 4000 : f.width
        spacing: 8
        onPositioningComplete: Qt.callLater(f.medir)
    }
}
