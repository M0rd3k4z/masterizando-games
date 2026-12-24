import QtQuick
import QtQuick.Controls.Basic

// Dica que aparece ao parar o mouse em cima de algo, nas cores do tema.
ToolTip {
    id: t
    delay: 450
    padding: 8
    leftPadding: 10
    rightPadding: 10
    font.family: Tema.fonte
    font.pixelSize: Tema.px(13)
    contentItem: Text {
        text: t.text
        font: t.font
        color: Tema.text
        wrapMode: Text.Wrap
    }
    background: Caixa {
        color: Tema.surface3
        radius: 8
        border.width: 1
        border.color: Tema.line2
    }
}
