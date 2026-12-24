import QtQuick

// A nota de um jogo, sempre do mesmo jeito: o número na cor da escala e o nome dela.
Row {
    id: n
    property var jogo: ({})              // precisa de score, scoreLabel, scoreColor e scoreInk
    property bool comNome: true
    property bool pequena: true
    property int larguraNome: 0          // para alinhar várias notas numa lista
    visible: !!jogo && jogo.score > 0
    spacing: 7
    Etiqueta2 {
        id: numero
        pequena: n.pequena
        width: Math.max(implicitWidth, n.pequena ? 24 : 30)
        texto: n.jogo && n.jogo.score ? String(n.jogo.score) : ""
        fundo: (n.jogo && n.jogo.scoreColor) || Tema.surface3
        tinta: (n.jogo && n.jogo.scoreInk) || Tema.text
        anchors.verticalCenter: parent.verticalCenter
    }
    Rotulo {
        visible: n.comNome
        width: n.larguraNome || implicitWidth
        text: (n.jogo && n.jogo.scoreLabel) || ""
        color: Tema.text2
        font.pixelSize: Tema.px(n.pequena ? 13 : 15)
        font.weight: Tema.peso(Font.DemiBold)
        anchors.verticalCenter: parent.verticalCenter
    }
}
