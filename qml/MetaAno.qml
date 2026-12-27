import QtQuick
import QtQuick.Layouts

// O ano e a meta. `painel`: o quadro amarelo ao lado do destaque (futurista); senão, uma faixa com a barra.
Item {
    id: m
    property var ano: ({ year: "", finished: 0, goal: 0, goalPct: 0, goalLeft: 0, hundred: 0, dropped: 0, replays: 0, time: "" })
    property bool painel: false
    signal mudarMeta()
    readonly property string faltam: ano.goal <= 0 ? "Sem meta definida"
        : (ano.goalLeft > 0 ? (ano.goalLeft === 1 ? "Falta 1 para a meta" : "Faltam " + ano.goalLeft + " para a meta") : "Meta de " + ano.goal + " batida!")
    readonly property string detalhes: {
        var p = []
        if (ano.time && ano.time !== "0h") p.push(ano.time + " de jogo")
        if (ano.hundred) p.push(ano.hundred + " com 100%")
        if (ano.replays) p.push(ano.replays + (ano.replays === 1 ? " rejogada" : " rejogadas"))
        if (ano.dropped) p.push(ano.dropped + (ano.dropped === 1 ? " abandonado" : " abandonados"))
        return p.join(", ")
    }
    implicitHeight: painel ? 392 : faixa.implicitHeight

    component Barra8: Row {
        id: barra
        property color cheia: Tema.principal
        property color vazia: Tema.surface2
        property int altura: 24
        readonly property bool emPartes: m.ano.goal > 0 && m.ano.goal <= 24
        spacing: 4
        Repeater {
            model: barra.emPartes ? m.ano.goal : 1
            Rectangle {
                required property int index
                width: barra.emPartes ? (barra.width - (m.ano.goal - 1) * 4) / m.ano.goal : barra.width
                height: barra.altura
                color: barra.emPartes && index < m.ano.finished ? barra.cheia : barra.vazia
                Rectangle { visible: !barra.emPartes; width: parent.width * m.ano.goalPct / 100; height: parent.height; color: barra.cheia }
                Rectangle { visible: Tema.retro && parent.color === barra.cheia; width: parent.width; height: 6; color: Qt.lighter(barra.cheia, 1.18) }
            }
        }
    }

    // ---- quadro ----
    Caixa {
        visible: m.painel
        anchors.fill: parent
        corte: 36
        color: Tema.accent
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 26
            spacing: 6
            Rotulo { text: "Zerados em " + m.ano.year; color: Tema.accentInk; font.pixelSize: 24; font.weight: Tema.peso(Font.Bold) }
            Row {
                Rotulo { id: feitos; text: m.ano.finished; titulo: true; color: Tema.accentInk; font.pixelSize: m.ano.finished > 99 ? 96 : 140; font.weight: Tema.peso(Font.ExtraBold); lineHeight: .9 }
                Rotulo { visible: m.ano.goal > 0; text: "/" + m.ano.goal; titulo: true; color: Tema.accentInk; font.pixelSize: 50; font.weight: Tema.peso(Font.ExtraBold); anchors.baseline: feitos.baseline }
            }
            Barra8 { visible: m.ano.goal > 0; Layout.fillWidth: true; cheia: Tema.accentInk; vazia: Tema.alfa(Tema.accentInk, .18); altura: 22 }
            Rotulo { text: m.faltam; color: Tema.accentInk; font.pixelSize: 19; font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true; Layout.topMargin: 4 }
            Rotulo { text: m.detalhes; color: Tema.accentInk; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2 }
            Item { Layout.fillHeight: true }
            RowLayout {
                spacing: 8
                Botao { visible: app.retrospectiveSeason; compacto: true; tipo: "sobreAmarelo"; text: "Retrospectiva"; dica: "Ver a retrospectiva"; onClicked: Nav.go("retro", {}) }
                Botao { compacto: true; tipo: "sobreAmarelo"; text: m.ano.goal > 0 ? "Mudar a meta" : "Definir meta"; onClicked: m.mudarMeta() }
            }
        }
    }

    // ---- faixa ----
    ColumnLayout {
        id: faixa
        visible: !m.painel
        width: parent.width
        spacing: 8
        Rotulo { visible: !!m.ano.frase; Layout.fillWidth: true; text: m.ano.frase || ""; font.pixelSize: 21; wrapMode: Text.WordWrap; elide: Text.ElideNone }
        GridLayout {
            Layout.fillWidth: true
            columns: 4
            columnSpacing: 18
            rowSpacing: 8
            Rotulo { text: m.ano.year; titulo: true; color: Tema.muted; font.pixelSize: Tema.px(21); font.weight: Tema.peso(Font.Bold) }
            Item {
                id: trilha
                visible: m.ano.goal > 0
                Layout.row: 0; Layout.column: 1; Layout.fillWidth: true; Layout.preferredHeight: trilha.passou ? 48 : 34
                readonly property bool passou: pontos > 1 && m.ano.finished > m.ano.goal
                Rectangle { visible: trilha.passou; x: 14 + (m.ano.goal - 1) * trilha.passo; y: 24; width: 1; height: 8; color: Tema.muted }
                Rotulo { visible: trilha.passou; x: Math.min(parent.width - width, 14 + (m.ano.goal - 1) * trilha.passo - width / 2); y: 32; text: "meta"; fraco: true; font.pixelSize: 13 }
                Rectangle { y: 16; x: 14; width: parent.width - 28; height: 1; color: "#45423d" }
                readonly property int pontos: Math.max(m.ano.goal, m.ano.finished) > 60 ? 0 : Math.max(m.ano.goal, m.ano.finished)
                readonly property real passo: pontos > 1 ? (width - 28) / (pontos - 1) : 0
                Rectangle { y: 16; x: 14; height: 2; color: Tema.accent
                            width: trilha.pontos > 1 ? trilha.passo * Math.max(0, Math.min(trilha.pontos, m.ano.finished) - 1) : (trilha.width - 28) * Math.min(100, m.ano.goalPct) / 100 }
                Repeater {
                    model: trilha.pontos
                    Rectangle { required property int index; width: 9; height: 9; radius: 5; y: 12; x: 14 + index * trilha.passo - 4
                                color: index < m.ano.finished ? Tema.accent : "#000000"; border.width: index < m.ano.finished ? 0 : 1; border.color: "#6e6960" }
                }
            }
            Rotulo { text: m.ano.goal > 0 ? m.ano.finished + " de " + m.ano.goal : m.ano.finished; titulo: true; font.pixelSize: Tema.px(21); font.weight: Tema.peso(Font.Bold); Layout.row: 0; Layout.column: 2 ; Clique { nome: "Mudar a meta"; enabled: m.ano.goal > 0; onClicked: m.mudarMeta() } HoverHandler { id: sobreMeta }
                     Loader { active: sobreMeta.hovered && m.ano.goal > 0; sourceComponent: Component { Dica { parent: sobreMeta.parent; visible: true; text: m.faltam + ". Clique para mudar a meta" } } } }
            Botao { visible: app.retrospectiveSeason && m.ano.goal > 0; Layout.row: 0; Layout.column: 3; compacto: true; tipo: "fantasma"; text: "Retrospectiva"; dica: "Ver a retrospectiva"; onClicked: Nav.go("retro", {}) }
            Item { visible: m.ano.goal <= 0; Layout.fillWidth: true; Layout.row: 0; Layout.column: 3}
        }
        Linha {
            visible: m.ano.goal <= 0
            Layout.fillWidth: true
            spacing: 8
            Rotulo { Layout.fillWidth: true; wrapMode: Text.NoWrap; fraco: true; text: m.faltam + (m.detalhes ? ". " + m.detalhes + "." : ".") }
            RowLayout {
              spacing: 8
              Botao { visible: app.retrospectiveSeason; compacto: true; tipo: "fantasma"; icone: "calendar-days"; text: "Ver a retrospectiva"; onClicked: Nav.go("retro", {}) }
              Botao { compacto: true; tipo: "fantasma"; icone: "target"; text: m.ano.goal > 0 ? "Mudar a meta" : "Definir meta"; onClicked: m.mudarMeta() }
            }
        }
    }
}
