import QtQuick
import QtQuick.Controls.Basic

// Caixa de texto de várias linhas, com rolagem.
Rectangle {
    id: r
    property alias text: area.text
    property alias placeholderText: area.placeholderText
    property alias area: area
    property int alturaMinima: 120
    property string nomeLeitor: ""      // o que o leitor de tela fala
    // Avisa quando há algo para gravar: ao sair do campo e também depois de uma
    // pausa de 2 segundos na digitação (para nada se perder se a janela fechar).
    signal editado()
    implicitHeight: Math.max(alturaMinima, Math.min(area.implicitHeight + 4, 420))
    radius: 10
    color: Tema.surface2
    border.width: area.activeFocus ? 2 : 1
    border.color: area.activeFocus ? Tema.accent : Tema.line
    Timer { id: pausa; interval: 2000; onTriggered: r.editado() }
    ScrollView {
        anchors.fill: parent
        anchors.margins: 2
        clip: true
        TextArea {
            id: area
            font.family: Tema.fonte
            font.pixelSize: Tema.tTexto
            color: Tema.text
            placeholderTextColor: Tema.faint
            selectionColor: Tema.accent
            selectedTextColor: Tema.accentInk
            wrapMode: TextArea.Wrap
            padding: 10
            selectByMouse: true
            background: null
            Keys.onPressed: function(event) {
                if (event.matches(StandardKey.Paste) && app.clipboardHasCover()) { event.accepted = true; Nav.pasteCover() }
            }
            // Tab passa para o próximo campo, em vez de ficar preso aqui
            Keys.onTabPressed: nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
            Keys.onBacktabPressed: nextItemInFocusChain(false).forceActiveFocus(Qt.BacktabFocusReason)
            Accessible.name: r.nomeLeitor || placeholderText
            onTextChanged: if (activeFocus) pausa.restart()
            onActiveFocusChanged: if (!activeFocus) { pausa.stop(); r.editado() }
        }
    }
}
