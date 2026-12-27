import QtQuick

// Caixa com fundo e borda fina. Usa-se como um Rectangle: color, radius, border.width e border.color.
Item {
    id: c
    component Borda: QtObject { property real width: 0; property color color: "#000000" }
    property color color: "#ffffff"
    property real radius: 0
    property alias border: borda
    Borda { id: borda }
    Rectangle { anchors.fill: parent; z: -1; radius: Math.min(c.radius, 10, height / 2); color: c.color; border.width: borda.width > 0 ? (borda.width > 2 ? 2 : 1) : 0; border.color: borda.color; antialiasing: true }
}
