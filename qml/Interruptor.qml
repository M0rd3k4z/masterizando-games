import QtQuick
import QtQuick.Controls.Basic

// Liga/desliga. dourado: usa o dourado do 100% quando ligado.
Switch {
    id: s
    property bool dourado: false
    hoverEnabled: true
    Accessible.name: text
    font.family: Tema.fonte
    font.pixelSize: Tema.tTexto
    spacing: 10
    padding: 0
    indicator: Caixa {
        implicitWidth: 42
        implicitHeight: 24
        x: s.leftPadding
        y: (s.height - height) / 2
        radius: 12
        color: s.checked ? (s.dourado ? Tema.gold : Tema.accent) : Tema.surface3
        border.width: s.visualFocus ? 2 : 1
        border.color: s.visualFocus ? Tema.accent : (s.checked ? "transparent" : Tema.line2)
        Caixa {
            x: s.checked ? parent.width - width - 3 : 3
            y: 3
            width: 18; height: 18; radius: 9
            color: s.checked ? (s.dourado ? Tema.goldInk : Tema.accentInk) : Tema.muted
            Behavior on x { NumberAnimation { duration: 120 } }
        }
    }
    contentItem: Text {
        text: s.text
        font: s.font
        color: Tema.text
        verticalAlignment: Text.AlignVCenter
        wrapMode: Tema.celular ? Text.WordWrap : Text.NoWrap
        leftPadding: s.indicator.width + s.spacing
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
