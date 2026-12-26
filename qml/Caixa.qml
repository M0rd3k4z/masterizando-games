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
    Rectangle { anchors.fill: parent; z: -1; radius: Math.min(c.radius, 10, height / 2); color: c.color; border.width: borda.width > 0 ? (borda.width > 2 ? 2 : 1) : 0; border.color: borda.color; antialiasing: true }
}
