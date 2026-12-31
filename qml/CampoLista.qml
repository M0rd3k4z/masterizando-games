import QtQuick
import QtQuick.Controls.Basic

// Caixa de texto com sugestões: escolhe da lista ou escreve um valor novo.
Campo {
    id: c
    property var opcoes: []           // textos
    property bool aberta: false
    signal confirmado(string valor)   // ao escolher uma sugestão ou sair do campo
    rightPadding: 36
    function simples(t) { return String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase() }
    // primeiro as que começam com o que foi digitado, depois as que só contêm; acento e maiúscula não importam
    readonly property var filtradas: {
        var q = simples(escrito.trim())
        var base = opcoes || []
        if (!q || base.indexOf(escrito) >= 0) return base
        var comeco = [], meio = []
        base.forEach(function(o) {
            var i = c.simples(o).indexOf(q)
            if (i === 0) comeco.push(o); else if (i > 0) meio.push(o)
        })
        return comeco.concat(meio)
    }
    onTextEdited: { aberta = true; lista.currentIndex = -1 }
    onPreeditTextChanged: if (preeditText !== "") { aberta = true; lista.currentIndex = -1 }
    onActiveFocusChanged: if (!activeFocus) { fechar(); confirmado(text.trim()) }
    Keys.onDownPressed: { aberta = true; lista.currentIndex = Math.min(lista.currentIndex + 1, lista.count - 1) }
    Keys.onUpPressed: lista.currentIndex = Math.max(lista.currentIndex - 1, -1)
    Keys.onReturnPressed: escolherAtual()
    Keys.onEnterPressed: escolherAtual()
    Keys.onEscapePressed: function(event) { if (aberta) { fechar(); event.accepted = true } else event.accepted = false }
    Keys.onBackPressed: function(event) { event.accepted = aberta; fechar() }
    function escolherAtual() {
        firmar()
        if (aberta && lista.currentIndex >= 0) escolher(filtradas[lista.currentIndex])
        else { fechar(); confirmado(text.trim()) }
    }
    function escolher(v) { trocar(v); fechar(); confirmado(v) }
    function fechar() { aberta = false }

    Icone {
        anchors.right: parent.right
        anchors.rightMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        nome: "chevron-down"
        cor: Tema.muted
        tamanho: 16
        MouseArea {
            anchors.fill: parent
            anchors.margins: -8
            cursorShape: Qt.PointingHandCursor
            onClicked: { c.forceActiveFocus(); c.aberta = !c.aberta }
        }
    }
    Popup {
        id: pop
        // sem espaço embaixo do campo, a lista abre para cima
        property bool acima: false
        y: acima ? -height - 4 : c.height + 4
        onAboutToShow: {
            var topo = c.mapToItem(null, 0, 0).y, embaixo = (c.Window.height || 9999) - topo - c.height
            acima = embaixo < implicitHeight + 12 && topo > embaixo
        }
        width: c.width
        visible: c.aberta && c.filtradas.length > 0
        closePolicy: Popup.CloseOnPressOutsideParent | Popup.CloseOnEscape
        onClosed: c.aberta = false
        padding: 6
        implicitHeight: Math.min(lista.contentHeight + 12, 300)
        contentItem: ListView {
            id: lista
            clip: true
            model: c.filtradas
            currentIndex: -1
            // a ListView volta sozinha para o 1º item quando a lista muda; aí a 1ª seta pularia a 1ª sugestão
            onCountChanged: currentIndex = -1
            onModelChanged: currentIndex = -1
            ScrollIndicator.vertical: ScrollIndicator {}
            delegate: ItemDelegate {
                id: d
                required property var modelData
                required property int index
                width: lista.width
                height: 34
                hoverEnabled: true
                contentItem: Text {
                    text: d.modelData
                    color: Tema.text
                    font.family: Tema.fonte
                    font.pixelSize: Tema.px(14)
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
                background: Caixa { radius: 6; color: d.hovered || lista.currentIndex === d.index ? Tema.surface3 : "transparent" }
                onClicked: c.escolher(d.modelData)
            }
        }
        background: Caixa { color: Tema.surface; radius: 12; border.width: 1; border.color: Tema.line2 }
    }
}
