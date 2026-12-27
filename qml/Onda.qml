import QtQuick

// As horas de jogo, semana a semana: uma frase com o mês mais cheio, a linha (medida do zero) e os meses embaixo.
// Com o mouse, a frase dá lugar à semana apontada e aos jogos dela. A bolinha coral é a semana de hoje.
Item {
    id: o
    property var ritmo: ({})
    readonly property var semanas: ritmo.semanas || []
    readonly property int ultima: semanas.length - 1
    readonly property int apontada: sobre.hovered && ultima > 0 ? Math.max(0, Math.min(ultima, Math.round(sobre.point.position.x / cheia * (todas - 1)))) : -1
    readonly property real horas: apontada >= 0 ? semanas[apontada] / 10 : 0
    readonly property bool poucas: ultima < 4       // no começo do ano, uma haste por semana; a linha vem depois
    readonly property bool temDados: !!ritmo.titulo
    implicitHeight: 334
    visible: temDados
    readonly property real cheia: width - 6                                   // a largura do ano inteiro
    readonly property int todas: Math.max(2, ritmo.todas || 52)
    function xDe(n) { return cheia * n / (todas - 1) }
    function yDe(n) { return linha.y + linha.height * (.985 - .94 * (o.ritmo.alturas ? o.ritmo.alturas[n] : 0)) }

    HoverHandler { id: sobre }
    Column {
        id: fala
        width: parent.width
        height: 104
        spacing: 6
        Rotulo {
            objectName: "fraseOnda"
            width: parent.width
            text: o.apontada < 0 ? (o.ritmo.titulo || "") : (o.apontada === o.ultima ? "Esta semana: " : "Semana de " + o.ritmo.faixas[o.apontada] + ": ")
                  + (o.horas >= 1 ? (o.ritmo.estimado ? "cerca de " : "") + Math.round(o.horas) + "h." : (o.horas > 0 ? "menos de 1h." : "nada."))
            font.pixelSize: 21; font.weight: Font.Normal; lineHeight: 1.1
            wrapMode: Text.WordWrap; maximumLineCount: 2
        }
        Rotulo {
            width: parent.width
            text: o.apontada < 0 ? (o.ritmo.texto || "") : (o.ritmo.quem[o.apontada] ? "Com " + o.ritmo.quem[o.apontada] + "." : "")
            fraco: true; font.pixelSize: 14; lineHeight: 1.15
            wrapMode: Text.WordWrap; maximumLineCount: 2
        }
    }
    Image {
        id: linha
        x: 0
        y: fala.height + 6
        width: Math.max(2, o.xDe(o.ultima))      // a linha para na semana de hoje; o resto do ano ainda vem
        height: parent.height - y - 26
        source: o.temDados && !o.poucas ? "image://linhas/onda/" + o.semanas.join("-") : ""
        sourceSize: Qt.size(Math.round(width), Math.round(height))
    }
    Rectangle { y: linha.y + linha.height; width: o.cheia; height: 1; color: Tema.line2 }
    Repeater {
        model: o.ritmo.meses || []
        Rotulo {
            required property var modelData
            required property int index
            readonly property int pular: o.width < 460 && (o.ritmo.meses.length > 8) ? 2 : 1
            visible: index % pular === 0 && x + width <= o.width
            x: o.xDe(modelData.semana)
            y: linha.y + linha.height + 7
            text: modelData.nome; font.pixelSize: 13; color: modelData.semana <= o.ultima + 1 ? Tema.muted : Tema.apagado
        }
    }
    Repeater {
        model: o.poucas && o.temDados ? o.ultima + 1 : 0
        Rectangle { required property int index; x: o.xDe(index) - 1; y: o.yDe(index); width: 2; height: linha.y + linha.height - y; color: index === o.ultima ? Tema.agora : Tema.text }
    }
    // a semana apontada
    Rectangle { visible: o.apontada >= 0; x: o.xDe(o.apontada); y: o.yDe(Math.max(0, o.apontada)); width: 1; height: linha.y + linha.height - y; color: Tema.text }
    Rectangle { visible: o.apontada >= 0 && o.apontada < o.ultima; width: 11; height: 11; radius: 6; color: Tema.text; border.width: 2; border.color: "#000000"
                x: o.xDe(o.apontada) - 5; y: o.yDe(Math.max(0, o.apontada)) - 5 }
    // hoje
    Rectangle { width: 13; height: 13; radius: 7; color: Tema.agora; border.width: 2; border.color: "#000000"; x: o.xDe(o.ultima) - 7; y: o.yDe(Math.max(0, o.ultima)) - 6 }
}
