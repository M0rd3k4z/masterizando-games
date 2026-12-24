import QtQuick
import QtQuick.Layouts

// Ícone do Lucide desenhado na cor pedida (sem efeitos de placa de vídeo).
Image {
    id: ic
    property string nome: ""
    property color cor: Tema.text
    property int tamanho: 18
    property bool cheio: false
    width: tamanho
    height: tamanho
    Layout.preferredWidth: tamanho
    Layout.preferredHeight: tamanho
    sourceSize: Qt.size(tamanho * 2, tamanho * 2)
    source: nome ? "image://icone/" + nome + (cheio ? "@fill" : "") + "/" + String(cor).replace("#", "") : ""
    smooth: true
    asynchronous: false
}
