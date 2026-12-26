import QtQuick
import QtQuick.Controls.Basic

// Botão com ícone opcional. tipo: primario, destaque, secundario, contorno, fantasma, perigo, ativo, dourado
// e sobreAmarelo (o quadro do ano no futurista).
// "contorno" é uma ação que ainda está por fazer: vazado, e só se preenche quando o mouse passa.
Button {
    id: b
    property string icone: ""
    property string tipo: "secundario"
    property bool compacto: false
    property bool soIcone: text === ""
    property string dica: ""
    hoverEnabled: !Tema.toque      // sem mouse, o botão tocado ficaria aceso
    // sem teclado, os atalhos não fazem sentido no que o leitor de tela fala
    Accessible.name: text || (Tema.toque ? dica.replace(/ \((Ctrl\+.|N|Esc)\)$/, "") : dica)
    Accessible.description: text ? dica : ""
    focusPolicy: Qt.StrongFocus
    font.family: Tema.fonte
    font.pixelSize: Tema.px(compacto ? 13 : 14)
    font.weight: Tema.peso(Font.DemiBold)
    implicitHeight: compacto ? (Tema.toque ? 38 : 32) : (Tema.toque ? 44 : 40)
    implicitWidth: soIcone ? implicitHeight : Math.max(implicitHeight, linha.implicitWidth + leftPadding + rightPadding)
    leftPadding: soIcone ? 0 : (compacto ? 11 : 16)
    rightPadding: soIcone ? 0 : (compacto ? 12 : 18)
    topPadding: 0
    bottomPadding: 0

    readonly property color corTexto: {
        if (!enabled) return Tema.apagado
        switch (tipo) {
        case "primario": return Tema.principalInk
        case "destaque": return Tema.accentInk
        case "perigo": return Tema.danger
        case "ativo": return Tema.retro ? Tema.bg : Tema.accentInk
        case "contorno": return (hovered || down) ? Tema.accentInk : Tema.accent
        case "dourado": return Tema.goldInk
        case "sobreAmarelo": return Tema.accent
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

    background: Caixa {
        id: fundo
        radius: 10
        readonly property bool cheio: b.enabled && ["primario", "destaque", "secundario", "ativo", "dourado"].indexOf(b.tipo) >= 0
        color: {
            if (!b.enabled) return b.tipo === "primario" ? Tema.surface3 : "transparent"
            switch (b.tipo) {
            case "primario": return b.hovered && !b.down ? Qt.lighter(Tema.principal, 1.12) : Tema.principal
            case "destaque": return b.hovered && !b.down ? Tema.accentStrong : Tema.accent
            case "fantasma": return b.down ? Tema.surface3 : (b.hovered ? Tema.surface2 : "transparent")
            case "perigo": return b.hovered ? Tema.dangerSoft : "transparent"
            case "ativo": return Tema.retro ? Tema.text : Tema.accent
            case "contorno": return b.down ? Tema.accentStrong : (b.hovered ? Tema.accent : "transparent")
            case "dourado": return b.hovered ? Tema.goldHi : Tema.gold
            case "sobreAmarelo": return b.hovered ? Tema.surface3 : Tema.bg
            }
            return b.hovered ? Tema.surface3 : Tema.surface2
        }
        border.width: b.tipo === "contorno" ? 1.5 : ((b.tipo === "secundario" || b.tipo === "perigo") ? 1 : 0)
        border.color: b.tipo === "contorno" ? Tema.accent : (b.tipo === "perigo" ? Tema.alfa(Tema.danger, .5) : (b.hovered ? Tema.line2 : Tema.line))
        Rectangle {      // o degrau de baixo dos botões em pixel art; some quando se aperta
            visible: Tema.retro && fundo.cheio && !b.down
            x: 3; width: parent.width - 6
            y: parent.height - 3; height: 3
            color: Qt.darker(fundo.color, 1.4)
        }
        Caixa {
            anchors.fill: parent
            anchors.margins: -4
            radius: 10
            color: "transparent"
            border.width: 2
            border.color: Tema.dado
            visible: b.visualFocus
        }
    }

    HoverHandler { cursorShape: b.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
}
