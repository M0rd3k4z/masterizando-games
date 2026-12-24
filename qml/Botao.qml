import QtQuick
import QtQuick.Controls.Basic

// Botão com ícone opcional. tipo: primario, secundario, contorno, fantasma, perigo, ativo, dourado.
// "contorno" é uma ação que ainda está por fazer: vazado, e só se preenche quando o mouse passa.
Button {
    id: b
    property string icone: ""
    property string tipo: "secundario"
    property bool compacto: false
    property bool soIcone: text === ""
    property string dica: ""
    hoverEnabled: true
    Accessible.name: text || dica
    Accessible.description: text ? dica : ""
    focusPolicy: Qt.StrongFocus
    font.family: Tema.fonte
    font.pixelSize: compacto ? 13 : 14
    font.weight: Font.DemiBold
    implicitHeight: compacto ? 32 : 40
    implicitWidth: soIcone ? implicitHeight : Math.max(implicitHeight, linha.implicitWidth + leftPadding + rightPadding)
    leftPadding: soIcone ? 0 : (compacto ? 11 : 16)
    rightPadding: soIcone ? 0 : (compacto ? 12 : 18)
    topPadding: 0
    bottomPadding: 0

    readonly property color corTexto: {
        if (!enabled) return Tema.apagado
        switch (tipo) {
        case "primario": return Tema.accentInk
        case "perigo": return Tema.danger
        case "ativo": return Tema.accent
        case "contorno": return (hovered || down) ? Tema.accentInk : Tema.accent
        case "dourado": return Tema.goldInk
        case "fantasma": return hovered ? Tema.text : Tema.text2
        }
        return Tema.text
    }

    Loader {
        active: b.dica !== "" && b.hovered
        sourceComponent: Component { Dica { parent: b; visible: true; text: b.dica } }
    }

    contentItem: Item {
        implicitWidth: linha.implicitWidth
        implicitHeight: linha.implicitHeight
        Row {
            id: linha
            anchors.centerIn: parent
            spacing: 8
            Icone {
                anchors.verticalCenter: parent.verticalCenter
                visible: b.icone !== ""
                nome: b.icone
                cor: b.corTexto
                tamanho: b.compacto ? 15 : 17
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                visible: !b.soIcone
                text: b.text
                font: b.font
                color: b.corTexto
            }
        }
    }

    background: Rectangle {
        radius: b.compacto ? 9 : 10
        color: {
            if (!b.enabled) return b.tipo === "primario" ? Tema.surface3 : "transparent"
            switch (b.tipo) {
            case "primario": return b.down ? Tema.accent : (b.hovered ? Tema.accentStrong : Tema.accent)
            case "fantasma": return b.down ? Tema.surface3 : (b.hovered ? Tema.surface2 : "transparent")
            case "perigo": return b.hovered ? Tema.dangerSoft : "transparent"
            case "ativo": return Tema.accentSoft
            case "contorno": return b.down ? Tema.accentStrong : (b.hovered ? Tema.accent : "transparent")
            case "dourado": return b.hovered ? Tema.goldHi : Tema.gold
            }
            return b.down ? Tema.surface3 : (b.hovered ? Tema.surface3 : Tema.surface2)
        }
        border.width: b.tipo === "contorno" ? 1.5 : ((b.tipo === "secundario" || b.tipo === "ativo" || b.tipo === "perigo") ? 1 : 0)
        border.color: (b.tipo === "ativo" || b.tipo === "contorno") ? Tema.accent : (b.tipo === "perigo" ? Tema.alfa(Tema.danger, .35)
                     : (b.hovered ? Tema.line2 : Tema.line))
        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: parent.radius + 3
            color: "transparent"
            border.width: 2
            border.color: Tema.accent
            visible: b.visualFocus
        }
    }

    HoverHandler { cursorShape: b.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
}
