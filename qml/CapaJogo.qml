import QtQuick

// Capa pequena com o nome embaixo, para as fileiras de jogos. Clicar abre o jogo.
Item {
    id: c
    property var jogo: ({})
    property int largura: 110
    property string legenda: ""       // linha de baixo (data, tempo...)
    property bool mostrarNome: true
    property bool mostrarNota: false
    width: largura
    implicitWidth: largura
    implicitHeight: capa.height + (mostrarNome ? 8 + nome.implicitHeight + (legenda !== "" ? 18 : 0) : 0)
    height: implicitHeight
    activeFocusOnTab: !!jogo && !!jogo.id
    Accessible.role: Accessible.Button
    Accessible.name: jogo && jogo.name ? "Abrir " + jogo.name + (legenda !== "" ? ", " + legenda : "") : ""
    Accessible.focusable: true
    Accessible.onPressAction: abrir()
    Keys.onReturnPressed: abrir()
    Keys.onEnterPressed: abrir()
    Keys.onSpacePressed: abrir()
    function abrir() { if (jogo && jogo.id) Nav.openGame(jogo.id) }
    HoverHandler { id: sobre; enabled: !Tema.toque; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: c.abrir() }
    Capa {
        id: capa
        width: c.largura
        height: Math.round(c.largura * 1.5)
        raio: c.largura < 90 ? 8 : 10
        url: c.jogo.cover || ""
        nome: c.jogo.name || ""
        corBase: c.jogo.consoleColor || Tema.surface3
        cem: !!c.jogo.hundred
        Caixa {
            anchors.fill: parent
            corte: Tema.retro ? 3 : capa.corte
            color: "transparent"
            border.width: c.activeFocus ? 3 : 2
            border.color: Tema.accent
            visible: sobre.hovered || c.activeFocus
        }
        Etiqueta2 {
            visible: c.mostrarNota && !!c.jogo.score
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            anchors.margins: 6
            pequena: true
            texto: c.jogo.score ? String(c.jogo.score) : ""
            fundo: c.jogo.scoreColor || Tema.surface3
            tinta: c.jogo.scoreInk || Tema.text
        }
    }
    Rotulo {
        id: nome
        visible: c.mostrarNome
        anchors.top: capa.bottom
        anchors.topMargin: 8
        width: c.largura
        text: c.jogo.name || ""
        font.pixelSize: Tema.px(13)
        font.weight: Tema.peso(Font.DemiBold)
    }
    Rotulo {
        visible: c.mostrarNome && c.legenda !== ""
        anchors.top: nome.bottom
        anchors.topMargin: 1
        width: c.largura
        text: c.legenda
        fraco: true
        font.pixelSize: Tema.px(12)
    }
    Loader {
        active: sobre.hovered && !c.mostrarNome
        sourceComponent: Component { Dica { parent: c; visible: true; text: c.jogo.name || "" } }
    }
}
