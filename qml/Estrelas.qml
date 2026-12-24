import QtQuick
import QtQuick.Layouts

// Nota de 1 a 11: cinco estrelas em meias (1 a 10) e o botão "Jogo da vida" (11).
RowLayout {
    id: e
    property int nota: 0
    property bool editavel: true
    property bool mostrarRotulo: true
    property bool mostrarJogoDaVida: true
    property int tamanho: 26
    property int previa: 0
    signal escolhida(int nota)
    spacing: 12
    readonly property int mostrada: previa > 0 ? previa : nota
    readonly property var rotulos: ["", "Tragédia", "Terrível", "Ruim", "Medíocre", "Tanto faz", "Decente", "Bom", "Muito bom", "Ótimo", "Incrível", "Jogo da vida"]

    Item {
        implicitWidth: e.tamanho * 5 + 4 * 4
        implicitHeight: e.tamanho
        Row {
            spacing: 4
            Repeater {
                model: 5
                Item {
                    id: estrela
                    required property int index
                    width: e.tamanho
                    height: e.tamanho
                    readonly property real cheia: Math.max(0, Math.min(2, (e.mostrada >= 11 ? 10 : e.mostrada) - index * 2)) / 2
                    Icone { anchors.fill: parent; tamanho: e.tamanho; nome: "star"; cheio: true; cor: Tema.starEmpty }
                    Item {
                        width: parent.width * estrela.cheia
                        height: parent.height
                        clip: true
                        Icone { width: e.tamanho; height: e.tamanho; tamanho: e.tamanho; nome: "star"; cheio: true; cor: e.mostrada >= 11 ? Tema.goty : Tema.star }
                    }
                }
            }
        }
        Clique {
            enabled: e.editavel
            nome: "Nota: " + (e.nota ? e.nota + ", " + e.rotulos[e.nota] : "sem nota") + ". As setas mudam a nota."
            Accessible.role: Accessible.Slider
            Keys.onRightPressed: if (e.nota < 10) e.escolhida(e.nota + 1)
            Keys.onLeftPressed: if (e.nota > 0) e.escolhida(e.nota - 1)
            function valorEm(x) { return Math.max(1, Math.min(10, Math.ceil(x / (width / 10)))) }
            onPositionChanged: function(m) { e.previa = valorEm(m.x) }
            onExited: e.previa = 0
            onClicked: function(m) { if (!m) return; var v = valorEm(m.x); e.previa = 0; e.escolhida(v === e.nota ? 0 : v) }
        }
    }
    Text {
        visible: e.mostrarRotulo
        text: e.mostrada ? (e.mostrada + " · " + e.rotulos[e.mostrada]) : (e.editavel ? "Sem nota" : "")
        color: e.mostrada ? Tema.text : Tema.muted
        font.family: Tema.fonte
        font.pixelSize: 14
        font.weight: e.mostrada ? Font.DemiBold : Font.Normal
        Layout.minimumWidth: 120
    }
    Botao {
        visible: e.editavel && e.mostrarJogoDaVida
        compacto: true
        tipo: e.nota === 11 ? "ativo" : "secundario"
        icone: "sparkles"
        text: "Jogo da vida"
        onClicked: e.escolhida(e.nota === 11 ? 0 : 11)
    }
    Botao {
        visible: e.editavel && e.nota > 0
        compacto: true
        tipo: "fantasma"
        text: "Limpar"
        onClicked: e.escolhida(0)
    }
}
