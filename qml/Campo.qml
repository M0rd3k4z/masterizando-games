import QtQuick
import QtQuick.Controls.Basic

// Caixa de texto de uma linha.
TextField {
    id: c
    property bool invalido: false
    property string nomeLeitor: ""      // o que o leitor de tela fala (sem ele, o texto de exemplo)
    // O teclado do celular segura a palavra (sublinhada) até ela terminar, e `text` só a recebe depois. `escrito` já conta com ela.
    readonly property string escrito: preeditText === "" ? text : text.slice(0, cursorPosition) + preeditText + text.slice(cursorPosition)
    function firmar() { if (preeditText !== "") Qt.inputMethod.commit() }
    // Troca o texto com o campo aberto. Sem recomeçar, o teclado do celular continuaria da palavra que tinha antes e a traria de volta.
    function trocar(novo) {
        if (preeditText !== "") clear()           // joga fora também a palavra que o teclado ainda segura
        text = novo
        if (activeFocus && Tema.toque) Qt.inputMethod.reset()
    }
    Accessible.name: nomeLeitor || placeholderText
    font.family: Tema.fonte
    font.pixelSize: Tema.tTexto
    color: Tema.text
    placeholderTextColor: Tema.faint
    selectionColor: Tema.accent
    selectedTextColor: Tema.accentInk
    leftPadding: 12
    rightPadding: 12
    implicitHeight: 40
    verticalAlignment: TextInput.AlignVCenter
    selectByMouse: true
    // Ctrl+V com uma imagem copiada (e nenhum texto) é para a capa da tela, mesmo com o cursor aqui.
    Keys.onPressed: function(event) {
        if (event.matches(StandardKey.Paste) && app.clipboardHasCover()) { event.accepted = true; Nav.pasteCover() }
    }
    background: Caixa {
        radius: 10
        color: c.enabled ? Tema.surface2 : Tema.surface
        border.width: c.activeFocus ? 2 : 1
        border.color: c.invalido ? Tema.danger : (c.activeFocus ? Tema.accent : (c.hovered ? Tema.line2 : Tema.line))
    }
}
