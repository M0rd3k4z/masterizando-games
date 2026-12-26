import QtQuick
import QtQuick.Layouts

// Dar uma nota de 1 a 11: um clique no número. Clicar de novo na mesma nota tira.
ColumnLayout {
    id: n
    property int nota: 0
    property int previa: 0
    property int tamanho: Tema.celular ? Math.min(32, Math.floor((Tema.larguraJanela - 116) / 11)) : 32
    readonly property int mostrada: previa > 0 ? previa : nota
    readonly property var escala: app.constants().scores
    signal escolhida(int nota)
    spacing: 8

    Item {
        implicitWidth: n.tamanho * 11 + 4 * 10
        implicitHeight: n.tamanho
        Row {
            id: fileira
            spacing: 4
            Repeater {
                model: n.escala
                Caixa {
                    id: casa
                    required property var modelData
                    readonly property color cor: modelData.color
                    readonly property bool acesa: n.mostrada === 0 || n.mostrada === modelData.value
                    width: n.tamanho
                    height: n.tamanho
                    radius: 8
                    color: n.mostrada === modelData.value ? cor : Tema.alfa(cor, acesa ? .45 : .22)
                    border.width: n.nota === modelData.value ? 2 : 0
                    border.color: Tema.text
                    Text {
                        anchors.centerIn: parent
                        text: casa.modelData.value
                        color: n.mostrada === casa.modelData.value ? casa.modelData.ink : Tema.text
                        font.family: Tema.fonte
                        font.pixelSize: Tema.px(14)
                        font.weight: Tema.peso(Font.Bold)
                    }
                }
            }
        }
        Clique {
            nome: "Nota: " + (n.nota ? n.nota + ", " + n.escala[n.nota - 1].label : "sem nota") + ". As setas mudam a nota."
            raio: 8
            Accessible.role: Accessible.Slider
            Keys.onRightPressed: if (n.nota < 11) n.escolhida(n.nota + 1)
            Keys.onLeftPressed: if (n.nota > 0) n.escolhida(n.nota - 1)
            function valorEm(x) { return Math.max(1, Math.min(11, Math.ceil((x + 2) / (n.tamanho + 4)))) }
            onPositionChanged: function(m) { n.previa = valorEm(m.x) }
            onExited: n.previa = 0
            onClicked: function(m) { if (!m) return; var v = valorEm(m.x); n.previa = 0; n.escolhida(v === n.nota ? 0 : v) }
        }
    }
    RowLayout {
        spacing: 10
        Rotulo {
            text: n.mostrada ? n.mostrada + " · " + n.escala[n.mostrada - 1].label : "Sem nota"
            fraco: !n.mostrada
            font.pixelSize: Tema.px(14)
            font.weight: n.mostrada ? Tema.peso(Font.DemiBold) : Tema.peso(Font.Normal)
        }
        Botao { opacity: n.nota > 0 ? 1 : 0; enabled: n.nota > 0; compacto: true; tipo: "fantasma"; text: "Tirar a nota"; onClicked: n.escolhida(0) }
    }
}
