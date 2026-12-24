import QtQuick

// Capa de um jogo (ou um cartão com o nome, quando não tem imagem) com o selo de 100%.
Item {
    id: capa
    property string url: ""          // file:///.../capas/arquivo.jpg
    property string nome: ""
    property string detalhe: ""      // console, embaixo do nome no cartão sem imagem
    property color corBase: Tema.surface3
    property bool cem: false
    property int raio: Tema.raio
    property int desfoque: 0
    property bool seloGrande: false
    readonly property string arquivo: url ? url.split("/").pop() : ""
    readonly property bool temImagem: img.status === Image.Ready
    readonly property real raioReal: Math.min(raio, width / 2, height / 2)

    Rectangle {
        id: semImagem
        anchors.fill: parent
        radius: capa.raioReal
        visible: !capa.temImagem
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.darker(capa.corBase, Tema.claro ? 1.05 : 1.25) }
            GradientStop { position: 1; color: Tema.claro ? Qt.lighter(capa.corBase, 1.6) : Tema.surface }
        }
        Column {
            anchors.centerIn: parent
            width: parent.width - 24
            spacing: 6
            visible: capa.nome !== "" && capa.width >= 60
            Text {
                width: parent.width
                text: capa.nome
                color: "#ffffff"
                font.family: Tema.fonte
                font.pixelSize: Math.max(11, Math.min(17, capa.width / 11))
                font.weight: Font.Bold
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                maximumLineCount: 4
                elide: Text.ElideRight
                style: Text.Raised
                styleColor: Qt.rgba(0, 0, 0, .35)
            }
            Text {
                width: parent.width
                visible: capa.detalhe !== "" && capa.height > 140
                text: capa.detalhe
                color: Qt.rgba(1, 1, 1, .8)
                font.family: Tema.fonte
                font.pixelSize: 12
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }
        }
    }
    Image {
        id: img
        // O raio vai como parte da largura: a imagem é feita maior quando a tela está ampliada, e o canto cresce junto.
        readonly property string parteDoRaio: (capa.raio / Math.max(1, Math.round(capa.width))).toFixed(5)
        anchors.fill: parent
        source: capa.arquivo ? "image://capa/" + parteDoRaio + "/" + capa.desfoque + "/" + capa.arquivo : ""
        // sem multiplicar pela ampliação da tela: o Qt já faz isso ao pedir a imagem
        sourceSize: Qt.size(Math.max(1, Math.round(capa.width)), Math.max(1, Math.round(capa.height)))
        asynchronous: true
        cache: true
        smooth: true
        visible: status === Image.Ready
    }
    Rectangle {
        anchors.fill: parent
        radius: capa.raioReal
        color: "transparent"
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, Tema.claro ? 0 : .06)
    }
    Selo {
        visible: capa.cem
        grande: capa.seloGrande
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: capa.seloGrande ? 12 : Math.min(8, capa.width / 14)
        scale: capa.width < 90 ? .8 : 1
        transformOrigin: Item.TopRight
    }
}
