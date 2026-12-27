import QtQuick

// Doze meses: em cada um, empilhadas, as capas dos jogos que terminaram nele. A altura da pilha é a quantidade.
Item {
    id: m
    property var meses: []
    property int pico: 1
    readonly property real vao: width < 760 ? 8 : 20
    readonly property real coluna: (width - vao * 11) / 12
    // quantas capas lado a lado: o mínimo que deixa o mês mais cheio caber na altura
    readonly property int porFila: { for (var n = 2; n < 6; ++n) if (Math.ceil(pico / n) * (larguraDe(n) * 1.4 + 4) <= 340) return n; return 6 }
    readonly property real capaL: Math.min(46, larguraDe(porFila))
    readonly property real capaA: capaL * 1.4
    function larguraDe(n) { return Math.min(46, (coluna - (n - 1) * 4) / n) }
    implicitHeight: Math.ceil(pico / porFila) * (capaA + 4) + 78
    Rectangle { y: m.height - 47; width: parent.width; height: 1; color: Tema.line2 }
    Row {
        height: parent.height
        spacing: m.vao
        Repeater {
            model: m.meses
            Item {
                id: mes
                required property var modelData
                width: m.coluna
                height: m.height
                readonly property var jogos: modelData.jogos
                readonly property int filas: Math.ceil(jogos.length / m.porFila)
                Repeater {
                    model: mes.jogos
                    Capa {
                        id: capinha
                        required property var modelData
                        required property int index
                        x: (index % m.porFila) * (m.capaL + 4)
                        y: m.height - 52 - (Math.floor(index / m.porFila) + 1) * (m.capaA + 4) + 4
                        width: m.capaL; height: m.capaA; raio: 3
                        url: modelData.cover; nome: ""; corBase: Tema.surface3
                        scale: area.containsMouse || area.activeFocus ? 1.14 : 1
                        z: area.containsMouse ? 2 : 0
                        Behavior on scale { NumberAnimation { duration: 110 } }
                        Clique { id: area; raio: 3; nome: "Abrir " + capinha.modelData.name; onClicked: Nav.openGame(capinha.modelData.id) }
                        Loader { active: area.containsMouse; sourceComponent: Component { Dica { parent: capinha; visible: true; delay: 80
                            text: capinha.modelData.name + "\nTerminou em " + capinha.modelData.finished + (capinha.modelData.playtime ? ", com " + capinha.modelData.playtime : "") + (capinha.modelData.score ? ", nota " + capinha.modelData.score : "") } } }
                    }
                }
                Rotulo {
                    visible: mes.modelData.quantos > 0
                    y: m.height - 52 - mes.filas * (m.capaA + 4) - height - 2
                    text: mes.modelData.quantos
                    font.pixelSize: mes.modelData.top ? 20 : 15
                    font.weight: mes.modelData.top ? Font.Medium : Font.Normal
                    color: mes.modelData.top ? Tema.text : Tema.muted
                }
                Rotulo { y: m.height - 38; text: mes.modelData.nome; font.pixelSize: 15; color: mes.modelData.top ? Tema.text : (mes.modelData.quantos ? Tema.text2 : Tema.faint) }
                Rotulo { y: m.height - 18; text: mes.modelData.ano; fraco: true; font.pixelSize: 13 }
            }
        }
    }
}
