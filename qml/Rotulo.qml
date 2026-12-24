import QtQuick

// Texto padrão do app.
Text {
    property bool fraco: false
    property bool titulo: false
    color: fraco ? Tema.muted : Tema.text
    font.family: titulo ? Tema.fonteTitulo : Tema.fonte
    font.pixelSize: Tema.tTexto
    font.weight: Tema.peso(Font.Medium)
    font.variableAxes: titulo ? Tema.eixosTitulo : ({})
    wrapMode: Text.NoWrap
    elide: Text.ElideRight
    textFormat: Text.PlainText
    renderType: Text.QtRendering
}
