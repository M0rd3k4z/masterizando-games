import QtQuick
import QtQuick.Layouts

// Um recorde das Estatísticas Perpétuas, com a capa de todos os que empataram. Acima de cinco, o resto vem no "Ver todos".
ColumnLayout {
    id: r
    property var recorde: ({ nome: "", valor: "", texto: "", partes: [] })
    property bool todos: false
    readonly property int limite: 5
    readonly property int escondidos: recorde.partes.reduce(function(s, p) { return s + Math.max(0, p.jogos.length - limite) }, 0)
    spacing: 4
    Rotulo { Layout.fillWidth: true; text: r.recorde.nome; fraco: true; font.pixelSize: 15 }
    Rotulo { Layout.fillWidth: true; text: r.recorde.valor; font.pixelSize: 34; font.weight: Tema.fino }
    Repeater {
        model: r.recorde.partes
        ColumnLayout {
            id: parte
            required property var modelData
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 8
            Rotulo { visible: text !== ""; text: parte.modelData.nome; font.pixelSize: 16; color: Tema.text2 }
            Flow {
                Layout.fillWidth: true
                spacing: 12
                Repeater {
                    model: r.todos ? parte.modelData.jogos : parte.modelData.jogos.slice(0, r.limite)
                    Item {
                        id: vencedor
                        required property var modelData
                        width: 76; height: 108
                        Capa { anchors.fill: parent; raio: 4; nome: vencedor.modelData.name; url: vencedor.modelData.cover; corBase: Tema.surface3
                               scale: area.containsMouse || area.activeFocus ? 1.05 : 1; Behavior on scale { NumberAnimation { duration: 110 } } }
                        Clique { id: area; raio: 4; nome: "Abrir " + vencedor.modelData.name; onClicked: Nav.openGame(vencedor.modelData.id) }
                        Loader { active: area.containsMouse; sourceComponent: Component { Dica { parent: vencedor; visible: true; delay: 100; text: vencedor.modelData.name } } }
                    }
                }
            }
        }
    }
    Rotulo { Layout.fillWidth: true; Layout.topMargin: 6; text: r.recorde.texto; font.pixelSize: 16; color: Tema.text2; wrapMode: Text.WordWrap; elide: Text.ElideNone
             visible: r.recorde.partes.length === 1 && r.recorde.texto !== r.recorde.valor }
    Botao {
        objectName: "verEmpatados"
        visible: r.escondidos > 0
        Layout.leftMargin: -11
        tipo: "fantasma"; compacto: true
        icone: r.todos ? "chevron-up" : "chevron-down"
        text: r.todos ? "Mostrar menos" : "Ver todos (mais " + r.escondidos + ")"
        onClicked: r.todos = !r.todos
    }
}
