import QtQuick
import QtQuick.Layouts

// O ano do Diário de uma vez: um mês por linha, uma marca por acontecimento. Tocar num mês leva a lista até ele.
ColumnLayout {
    id: l
    property var historia: ({})
    signal ir(int indice)
    readonly property var nomes: ({ finished: "zerou", started: "começou", dropped: "abandonou", hundred: "fez 100%", replay: "rejogou", session: "jogou" })
    readonly property var usadas: {
        var u = []
        ;(historia.meses || []).forEach(function(m) { m.marcas.forEach(function(k) { if (u.indexOf(k) < 0) u.push(k) }) })
        return ["finished", "started", "dropped", "session", "hundred", "replay"].filter(function(k) { return u.indexOf(k) >= 0 })
    }
    spacing: 0
    // cheia: zerou; vazada: começou; apagada: abandonou; losango: fez 100%; pequena: jogou ou rejogou
    component Marca: Item {
        property string tipo: ""
        width: 11; height: 11
        Rectangle {
            anchors.centerIn: parent
            readonly property bool grande: ["finished", "started", "dropped"].indexOf(parent.tipo) >= 0
            readonly property bool losango: parent.tipo === "hundred"
            width: grande ? 11 : (losango ? 8 : 5); height: width; radius: losango ? 0 : width / 2; rotation: losango ? 45 : 0
            color: parent.tipo === "started" ? "transparent" : (parent.tipo === "dropped" ? Tema.apagado : Tema.text)
            border.width: parent.tipo === "started" ? 1.5 : 0
            border.color: Tema.muted
        }
    }
    Rotulo { Layout.fillWidth: true; text: l.historia.titulo || ""; font.pixelSize: 21; lineHeight: 1.12; wrapMode: Text.WordWrap; elide: Text.ElideNone }
    Rotulo { visible: text !== ""; Layout.fillWidth: true; Layout.topMargin: 6; text: l.historia.texto || ""; fraco: true; font.pixelSize: 15; lineHeight: 1.2; wrapMode: Text.WordWrap; elide: Text.ElideNone }
    Item { Layout.preferredHeight: 18 }
    Repeater {
        model: l.historia.meses || []
        Rectangle {
            id: mes
            required property var modelData
            Layout.fillWidth: true
            implicitHeight: Math.max(30, marcas.height + 14)
            color: area.containsMouse ? Tema.surface2 : "transparent"
            Rotulo { x: 6; y: 6; text: mes.modelData.nome; font.pixelSize: 14; color: mes.modelData.indice >= 0 ? Tema.text2 : Tema.faint }
            Flow {
                id: marcas
                x: 48; y: 10
                width: parent.width - 54
                spacing: 5
                Repeater { model: mes.modelData.marcas; Marca { required property string modelData; tipo: modelData } }
            }
            Clique { id: area; enabled: mes.modelData.indice >= 0; raio: 4; folga: 0; nome: "Ir para " + mes.modelData.completo; onClicked: l.ir(mes.modelData.indice) }
        }
    }
    Flow {
        Layout.fillWidth: true
        Layout.topMargin: 16
        Layout.leftMargin: 6
        spacing: 16
        Repeater { model: l.usadas; Row { required property string modelData; spacing: 7; Marca { anchors.verticalCenter: parent.verticalCenter; tipo: parent.modelData } Rotulo { text: l.nomes[parent.modelData]; fraco: true; font.pixelSize: 13 } } }
    }
}
