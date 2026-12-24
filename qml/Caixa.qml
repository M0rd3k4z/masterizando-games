import QtQuick

// Caixa com fundo e borda no formato da cara escolhida: cantos em degrau de pixel (retrô) ou canto
// cortado (futurista). Usa-se como um Rectangle: color, radius, border.width e border.color.
Item {
    id: c
    component Borda: QtObject { property real width: 0; property color color: "#000000" }
    property color color: "#ffffff"
    property real radius: 0
    property alias border: borda
    property int corte: Tema.corte(radius, width, height)
    readonly property int espessura: borda.width <= 0 ? 0 : (Tema.retro ? (borda.width > 1 || (radius >= 12 && height > 60) ? 3 : 2) : Math.round(borda.width))
    Borda { id: borda }
    Image {
        anchors.fill: parent
        z: -1
        visible: c.color.a > 0 || (c.espessura > 0 && borda.color.a > 0)
        asynchronous: false
        smooth: !Tema.retro
        source: visible && c.width >= 1 && c.height >= 1
                ? "image://moldura/" + (Tema.retro ? "r" : "f") + "/" + c.corte + "/" + c.espessura + "/" + Math.round(c.width) + "/"
                  + String(c.color).substring(1) + "/" + String(borda.color).substring(1) : ""
        sourceSize: Qt.size(Math.max(1, Math.round(c.width)), Math.max(1, Math.round(c.height)))
    }
}
