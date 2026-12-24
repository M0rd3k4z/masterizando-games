import QtQuick
import QtQuick.Controls.Basic

// Lista suspensa. model: [{value, label}] (ou textos). Lista aberta sempre legível (fundo sólido).
ComboBox {
    id: cb
    property bool destaque: false        // filtro em uso
    property string valor: currentIndex >= 0 && model && model.length > currentIndex
                           ? String(typeof model[currentIndex] === "object" ? model[currentIndex].value : model[currentIndex]) : ""
    signal escolhido(string valor)
    property string nomeLeitor: ""
    Accessible.name: (nomeLeitor ? nomeLeitor + ": " : "") + displayText
    textRole: "label"
    valueRole: "value"
    hoverEnabled: true
    font.family: Tema.fonte
    font.pixelSize: Tema.px(14)
    implicitHeight: 40
    leftPadding: 12
    rightPadding: 34

    function selecionar(v) {
        for (var i = 0; i < (model ? model.length : 0); ++i) {
            var item = model[i]
            if (String(typeof item === "object" ? item.value : item) === String(v)) { currentIndex = i; return }
        }
        currentIndex = -1
    }
    onActivated: function(i) { escolhido(valor) }

    contentItem: Text {
        text: cb.displayText
        font: cb.font
        color: cb.enabled ? Tema.text : Tema.apagado
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Icone {
        x: cb.width - width - 12
        y: (cb.height - height) / 2
        nome: "chevron-down"
        cor: Tema.muted
        tamanho: 16
    }
    background: Caixa {
        radius: 10
        color: cb.destaque ? Qt.tint(Tema.surface2, Tema.alfa(Tema.accent, .16)) : Tema.surface2
        border.width: cb.visualFocus || cb.popup.visible ? 2 : 1
        border.color: (cb.destaque || cb.visualFocus || cb.popup.visible) ? Tema.accent : (cb.hovered ? Tema.line2 : Tema.line)
    }
    delegate: ItemDelegate {
        id: d
        required property var modelData
        required property int index
        width: ListView.view ? ListView.view.width : cb.width
        height: 36
        hoverEnabled: true
        highlighted: cb.highlightedIndex === index
        contentItem: Text {
            text: typeof d.modelData === "object" ? d.modelData.label : d.modelData
            color: cb.currentIndex === d.index ? Tema.accent : Tema.text
            font.family: Tema.fonte
            font.pixelSize: Tema.px(14)
            font.weight: cb.currentIndex === d.index ? Tema.peso(Font.Bold) : Tema.peso(Font.Normal)
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Caixa {
            color: d.highlighted || d.hovered ? Tema.surface3 : "transparent"
            radius: 6
        }
    }
    popup: Popup {
        y: cb.height + 4
        width: Math.max(cb.width, 200)
        implicitHeight: Math.min(contentItem.implicitHeight + 12, 444)     // até 12 opções sem rolar
        padding: 6
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: cb.popup.visible ? cb.delegateModel : null
            currentIndex: cb.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator {}
        }
        background: Caixa {
            color: Tema.surface
            radius: 12
            border.width: 1
            border.color: Tema.line2
        }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
