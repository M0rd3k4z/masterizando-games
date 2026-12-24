import QtQuick

// Área clicável para o que não é um Botao: além do mouse, recebe a tecla Tab, responde a Enter e
// espaço, mostra o contorno do foco e diz ao leitor de tela o que é. `onClicked` pode vir com null (teclado).
MouseArea {
    id: a
    property string nome: ""             // o que o leitor de tela fala
    property real raio: 10               // cantos do contorno do foco
    property real folga: -3              // negativo: o contorno fica por fora
    property bool marcavel: false        // faz parte de uma escolha (aba, opção...)
    property bool marcado: false
    anchors.fill: parent
    hoverEnabled: true
    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
    activeFocusOnTab: enabled
    Accessible.role: marcavel ? Accessible.RadioButton : Accessible.Button
    Accessible.name: nome
    Accessible.focusable: true
    Accessible.checkable: marcavel
    Accessible.checked: marcado
    Accessible.onPressAction: a.clicked(null)
    Keys.onReturnPressed: a.clicked(null)
    Keys.onEnterPressed: a.clicked(null)
    Keys.onSpacePressed: a.clicked(null)
    Rectangle {
        anchors.fill: parent
        anchors.margins: a.folga
        visible: a.activeFocus
        radius: a.raio - a.folga
        color: "transparent"
        border.width: 2
        border.color: Tema.accent
    }
}
