import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// "Zerei": a tela inteira para o jogo que terminou. As linhas sobem quando ela abre, e a nota mexe na altura delas.
// Passa o jogo para Zerado já com data, tempo, nota, 100% e opinião.
Popup {
    id: fimDeJogo
    property var jogo: ({})
    property int nota: 0
    property int previa: 0
    readonly property int mostrada: previa || nota
    readonly property var escala: app.constants().scores
    parent: Overlay.overlay
    width: parent ? parent.width : 800
    height: parent ? parent.height : 600
    padding: 0
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    function abrir(id) {
        var r = app.game(id)
        if (r.error) { Nav.toast("error", r.error); return }
        jogo = r
        nota = r.score || 0
        previa = 0
        fim.text = r.finishedOn || app.today()
        tempo.text = r.playtimeEdit || ""
        cem.checked = !!r.hundred
        opiniao.text = r.review || ""
        linhas.subida = 0
        open()
        subir.restart()
    }
    function salvar() {
        var r = app.finishGame(jogo.id, { finished_on: fim.text, playtime: tempo.text, score: nota,
                                          hundred: cem.checked ? 1 : 0, review: opiniao.text })
        if (r.error) { Nav.toast("error", r.error); return }
        close()
    }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 260 } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 180 } }
    background: Rectangle {
        color: "#000000"
        Canvas {
            id: linhas
            anchors.fill: parent
            opacity: fimDeJogo.height < 760 ? .35 : 1
            property real subida: 0
            property real forca: .35 + .65 * fimDeJogo.mostrada / 11
            Behavior on forca { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
            onSubidaChanged: requestPaint()
            onForcaChanged: requestPaint()
            NumberAnimation { id: subir; target: linhas; property: "subida"; from: 0; to: 1; duration: 1500; easing.type: Easing.OutCubic }
            onPaint: {
                var c = getContext("2d"), w = width, h = height
                c.reset()
                c.strokeStyle = "#f4efe4"
                c.lineWidth = 1.2
                for (var k = 0; k < 12; ++k) {
                    var t = k / 11
                    c.globalAlpha = (.75 - .65 * t) * Math.min(1, subida * 2)
                    c.beginPath()
                    for (var x = -10; x <= w + 10; x += 10) {
                        var u = x / w
                        var alto = Math.exp(-Math.pow((u - .5) / .2, 2)) + .4 * Math.exp(-Math.pow((u - .14) / .08, 2)) + .5 * Math.exp(-Math.pow((u - .87) / .09, 2))
                        var y = h * (.93 + .06 * t) - h * .24 * forca * subida * Math.pow(1 - t, 1.3) * alto
                        if (x < 0) c.moveTo(x, y); else c.lineTo(x, y)
                    }
                    c.stroke()
                }
            }
        }
    }
    contentItem: Flickable {
        contentHeight: Math.max(height, centro.implicitHeight + 60)
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        RowLayout {
            id: centro
            width: Math.min(parent.width - 60, 900)
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.max(30, (fimDeJogo.height - implicitHeight) / 2 - Math.max(0, (fimDeJogo.height - 760) * .16))
            spacing: 56
            Capa {
                visible: fimDeJogo.width >= 900
                Layout.preferredWidth: 270
                Layout.preferredHeight: 405
                Layout.alignment: Qt.AlignTop
                url: fimDeJogo.jogo.cover || ""
                nome: fimDeJogo.jogo.name || ""
                corBase: fimDeJogo.jogo.consoleColor || Tema.surface3
                cem: cem.checked
                seloGrande: true
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                spacing: 10
                Rotulo { text: "Você zerou"; color: Tema.agora; font.pixelSize: 18 }
                Rotulo {
                    Layout.fillWidth: true
                    text: fimDeJogo.jogo.name || ""
                    font.pixelSize: text.length > 24 ? 32 : 48
                    font.weight: Tema.fino
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                }
                // a nota, num clique
                Row {
                    Layout.topMargin: 10
                    spacing: 2
                    Repeater {
                        model: fimDeJogo.escala
                        Item {
                            id: casa
                            required property var modelData
                            objectName: "nota" + modelData.value
                            readonly property bool escolhida: fimDeJogo.nota === modelData.value
                            width: Math.min(46, (centro.width - (fimDeJogo.width >= 900 ? 326 : 0) - 24) / 11)
                            height: 52
                            Text {
                                anchors.centerIn: parent
                                text: casa.modelData.value
                                font.family: Tema.fonte
                                font.weight: Tema.fino
                                font.pixelSize: casa.escolhida || areaNota.containsMouse ? 38 : 24
                                Behavior on font.pixelSize { NumberAnimation { duration: 120 } }
                                color: casa.escolhida || areaNota.containsMouse ? Tema.text : (fimDeJogo.mostrada > casa.modelData.value ? Tema.muted : Tema.apagado)
                            }
                            Rectangle { visible: casa.escolhida; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; width: 22; height: 2; color: Tema.text }
                            Clique {
                                id: areaNota
                                nome: "Nota " + casa.modelData.value + ", " + casa.modelData.label
                                marcavel: true
                                marcado: casa.escolhida
                                onContainsMouseChanged: fimDeJogo.previa = containsMouse ? casa.modelData.value : 0
                                onClicked: fimDeJogo.nota = casa.escolhida ? 0 : casa.modelData.value
                            }
                        }
                    }
                }
                Rotulo { text: fimDeJogo.mostrada ? fimDeJogo.escala.filter(function(s) { return s.value === fimDeJogo.mostrada })[0].label : "Que nota você dá?"; fraco: true; font.pixelSize: 16 }
                GridLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    columns: 2
                    columnSpacing: 18
                    rowSpacing: 4
                    Rotulo { text: "Terminou em"; fraco: true; font.pixelSize: 14 }
                    Rotulo { text: "Tempo jogado"; fraco: true; font.pixelSize: 14 }
                    CampoData { id: fim; nomeLeitor: "Finalizado em"; Layout.fillWidth: true }
                    CampoTempo { id: tempo; nomeLeitor: "Tempo jogado"; Layout.fillWidth: true }
                }
                Interruptor { id: cem; text: "Fiz 100%"; Layout.topMargin: 4 }
                AreaTexto { id: opiniao; Layout.fillWidth: true; alturaMinima: 72; placeholderText: "O que você achou? (opcional)" }
                RowLayout {
                    Layout.topMargin: 6
                    spacing: 10
                    Botao { text: "Marcar como zerado"; icone: "flag"; tipo: "destaque"; onClicked: fimDeJogo.salvar() }
                    Botao { text: "Ainda não"; tipo: "fantasma"; dica: "Fechar sem mudar nada (Esc)"; onClicked: fimDeJogo.close() }
                }
            }
        }
    }
}
