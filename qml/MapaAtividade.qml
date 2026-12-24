import QtQuick

// Mapa de atividade: um quadradinho por dia das últimas semanas (domingo em cima).
Item {
    id: m
    property var dados: ({ weeks: [], labels: [] })
    readonly property int semanas: dados && dados.weeks ? dados.weeks.length : 0
    readonly property int folga: 3
    readonly property int margemDias: 28
    readonly property int lado: semanas ? Math.max(6, Math.min(15, Math.floor((width - margemDias - (semanas - 1) * folga) / semanas))) : 10
    property var focoItem: null
    property string focoTexto: ""
    implicitHeight: 20 + 7 * lado + 6 * folga
    Repeater {
        model: m.dados && m.dados.labels ? m.dados.labels : []
        Text {
            required property var modelData
            x: m.margemDias + modelData.week * (m.lado + m.folga)
            y: 0
            text: modelData.text
            color: Tema.muted
            font.family: Tema.fonte
            font.pixelSize: 11
        }
    }
    Repeater {
        model: [{ linha: 1, t: "seg" }, { linha: 3, t: "qua" }, { linha: 5, t: "sex" }]
        Text {
            required property var modelData
            x: 0
            y: 20 + modelData.linha * (m.lado + m.folga) + (m.lado - height) / 2
            text: modelData.t
            color: Tema.faint
            font.family: Tema.fonte
            font.pixelSize: 10
        }
    }
    Row {
        x: m.margemDias
        y: 20
        spacing: m.folga
        Repeater {
            model: m.dados && m.dados.weeks ? m.dados.weeks : []
            Column {
                id: semana
                required property var modelData
                spacing: m.folga
                Repeater {
                    model: semana.modelData
                    Rectangle {
                        id: dia
                        required property var modelData
                        width: m.lado
                        height: m.lado
                        radius: Math.max(2, m.lado / 4)
                        visible: !modelData.future
                        color: Tema.corAtividade(modelData.level)
                        border.width: modelData.level === 0 ? 1 : 0
                        border.color: Tema.alfa(Tema.line2, .5)
                        HoverHandler {
                            onHoveredChanged: {
                                if (hovered) {
                                    m.focoTexto = dia.modelData.d + ": " + (dia.modelData.c === 0 ? "nada registrado"
                                        : dia.modelData.c + (dia.modelData.c === 1 ? " jogo" : " jogos"))
                                    m.focoItem = dia
                                } else if (m.focoItem === dia) m.focoItem = null
                            }
                        }
                    }
                }
            }
        }
    }
    Dica {
        parent: m.focoItem || m
        visible: m.focoItem !== null
        text: m.focoTexto
        delay: 120
    }
}
