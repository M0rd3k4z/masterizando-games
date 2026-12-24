import QtQuick

// Foto do perfil em círculo. Sem foto, mostra a inicial do nome (ou um bonequinho).
Item {
    id: a
    property string url: ""
    property string nome: ""
    property int tamanho: 72
    property bool sobreImagem: false       // contorno claro, para ficar em cima de uma imagem
    width: tamanho
    height: tamanho
    implicitWidth: tamanho
    implicitHeight: tamanho
    Rectangle {
        anchors.fill: parent
        radius: width / 2
        visible: a.url === ""
        color: a.sobreImagem ? Qt.rgba(1, 1, 1, .16) : Tema.accentSoft
        border.width: 2
        border.color: a.sobreImagem ? Qt.rgba(1, 1, 1, .8) : Tema.alfa(Tema.accent, .6)
        Text {
            visible: a.nome !== ""
            anchors.centerIn: parent
            text: a.nome.charAt(0).toUpperCase()
            color: a.sobreImagem ? "#ffffff" : Tema.accent
            font.family: Tema.fonteTitulo
            font.pixelSize: Math.round(a.tamanho * .44)
            font.weight: Font.ExtraBold
        }
        Icone { visible: a.nome === ""; anchors.centerIn: parent; nome: "user"; cor: a.sobreImagem ? "#ffffff" : Tema.accent; tamanho: Math.round(a.tamanho * .46) }
    }
    Capa { visible: a.url !== ""; anchors.fill: parent; raio: 999; url: a.url; nome: "" }
    Rectangle {
        visible: a.url !== ""
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.width: 2
        border.color: a.sobreImagem ? Qt.rgba(1, 1, 1, .85) : Tema.line2
    }
}
