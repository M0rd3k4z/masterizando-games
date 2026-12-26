import QtQuick

// Escolha entre poucas opções, lado a lado. opcoes: [{key, label, icon, dica, desligado}].
Caixa {
    id: s
    property var opcoes: []
    property string atual: ""
    property bool compacto: false
    signal escolhido(string chave)
    // no celular, as opções que não cabem numa linha descem para a outra
    readonly property real natural: { var t = 0; for (var i = 0; i < linha.children.length; ++i) if (linha.children[i].width > 0) t += linha.children[i].width + linha.spacing; return Math.max(0, t - linha.spacing) }
    readonly property real cabe: Tema.larguraJanela - 80
    implicitWidth: (Tema.celular ? Math.min(natural, cabe) : natural) + 8
    implicitHeight: Tema.celular ? linha.height + 8 : (compacto ? 28 : 32) + 8
    radius: 12
    color: Tema.surface2
    border.width: 1
    border.color: Tema.line
    Flow {
        id: linha
        anchors.centerIn: parent
        width: Tema.celular ? Math.min(s.natural + 1, s.cabe) : s.natural + .01
        spacing: 2
        Repeater {
            model: s.opcoes
            Caixa {
                id: op
                required property var modelData
                readonly property bool marcado: s.atual === modelData.key
                readonly property bool desligado: !!modelData.desligado
                opacity: desligado ? .42 : 1
                width: conteudo.implicitWidth + (Tema.celular ? 14 : (s.compacto ? 18 : 24))
                height: s.compacto ? 28 : 32
                radius: 9
                color: marcado ? Tema.surface : (area.containsMouse && !desligado ? Tema.surface3 : "transparent")
                border.width: marcado ? 1 : 0
                border.color: Tema.line2
                Row {
                    id: conteudo
                    anchors.centerIn: parent
                    spacing: 6
                    Icone {
                        visible: !!op.modelData.icon && !(Tema.celular && op.modelData.label)      // no celular, só o nome
                        nome: op.modelData.icon || ""
                        cor: op.marcado ? Tema.accent : Tema.muted
                        tamanho: 15
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        visible: !!op.modelData.label
                        text: op.modelData.label || ""
                        color: op.marcado ? Tema.text : Tema.text2
                        font.family: Tema.fonte
                        font.pixelSize: Tema.px(s.compacto ? 13 : 14)
                        font.weight: op.marcado ? Tema.peso(Font.Bold) : Tema.peso(Font.Medium)
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
                Clique {
                    id: area
                    nome: op.modelData.dica || op.modelData.label || ""
                    raio: 9
                    folga: 0
                    marcavel: true
                    marcado: op.marcado
                    cursorShape: op.desligado ? Qt.ArrowCursor : Qt.PointingHandCursor
                    activeFocusOnTab: !op.desligado
                    onClicked: if (!op.desligado) s.escolhido(op.modelData.key)
                }
                Loader {
                    active: !!op.modelData.dica && area.containsMouse
                    sourceComponent: Component { Dica { parent: op; visible: true; text: op.modelData.dica } }
                }
            }
        }
    }
}
