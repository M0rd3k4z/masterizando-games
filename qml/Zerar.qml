import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// "Zerado", "Dropar" e "Finalizar": a tela inteira para o jogo que terminou, que ficou pelo caminho ou, sem ter fim, que se parou de jogar.
// Zerado: data, tempo, nota, condição de zeramento, 100% e opinião. As linhas sobem quando ela abre, e a nota mexe na altura delas.
// Abandonado: data, tempo, nota e o motivo, sem as linhas.
// Infinito finalizado: data (a da última jogatina), tempo, nota e opinião, também sem as linhas: não conta como zerado.
Popup {
    id: fimDeJogo
    property var jogo: ({})
    property string modo: "zerar"        // zerar, largar ou finalizar
    readonly property bool largou: modo === "largar"
    readonly property bool zerou: modo === "zerar"
    readonly property var textos: ({
        zerar: { alto: "Você zerou", data: "Terminou em", leitor: "Finalizado em", botao: "Marcar como zerado", icone: "flag" },
        largar: { alto: "Você abandonou", data: "Abandonou em", leitor: "Abandonado em", botao: "Marcar como abandonado", icone: "circle-x" },
        finalizar: { alto: "Você finalizou", data: "Parou de jogar em", leitor: "Parou de jogar em", botao: "Marcar como finalizado", icone: "circle-check" }
    })[modo]
    readonly property string fimDoAnoPassado: "31/12/" + (Number(app.today().slice(-4)) - 1)
    property var condicoes: []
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
    function abrir(id, qual) {
        var r = app.game(id)
        if (r.error) { Nav.toast("error", r.error); return }
        jogo = r
        modo = qual || "zerar"
        condicoes = app.taxonomy().completions
        nota = r.score || 0
        previa = 0
        fim.text = r.finishedOn || (modo === "finalizar" && r.lastPlayed) || app.today()
        tempo.text = r.playtimeEdit || ""
        cem.checked = !!r.hundred
        condicao.trocar(r.completion || "")
        condicao.fechar()
        opiniao.text = (largou ? r.dropReason : r.review) || ""
        corpo.contentY = 0
        linhas.subida = 0
        open()
        subir.restart()
    }
    function salvar() {
        condicao.firmar()
        var dados = { finished_on: fim.text, playtime: tempo.text, score: nota }
        if (largou) dados.drop_reason = opiniao.text
        else dados.review = opiniao.text
        if (zerou) { dados.completion = condicao.text.trim(); dados.hundred = cem.checked ? 1 : 0 }
        var r = largou ? app.dropGame(jogo.id, dados) : zerou ? app.finishGame(jogo.id, dados) : app.endGame(jogo.id, dados)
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
            // as linhas ficam só no espaço que sobra embaixo: nunca atrás do texto
            readonly property real folga: height * .93 - (centro.y + centro.implicitHeight + 24)
            visible: fimDeJogo.zerou && folga > 20
            onFolgaChanged: requestPaint()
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
                        var y = h * (.93 + .06 * t) - Math.min(h * .24, folga) * forca * subida * Math.pow(1 - t, 1.3) * alto
                        if (x < 0) c.moveTo(x, y); else c.lineTo(x, y)
                    }
                    c.stroke()
                }
            }
        }
    }
    contentItem: Flickable {
        id: corpo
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
                cem: cem.checked && fimDeJogo.zerou
                seloGrande: true
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                spacing: 10
                Rotulo { text: fimDeJogo.textos.alto; color: fimDeJogo.zerou ? Tema.agora : Tema.muted; font.pixelSize: 18 }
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
                    Rotulo { text: fimDeJogo.textos.data; fraco: true; font.pixelSize: 14 }
                    Rotulo { text: "Tempo jogado"; fraco: true; font.pixelSize: 14 }
                    CampoData { id: fim; nomeLeitor: fimDeJogo.textos.leitor; Layout.fillWidth: true }
                    CampoTempo { id: tempo; nomeLeitor: "Tempo jogado"; Layout.fillWidth: true }
                }
                // quem finaliza em janeiro o jogo do ano que passou não quer que ele caia no ano novo
                Botao {
                    visible: fimDeJogo.modo === "finalizar"
                    Layout.leftMargin: -11
                    compacto: true; tipo: "fantasma"; icone: "calendar"
                    text: "Foi no fim de " + fimDeJogo.fimDoAnoPassado.slice(-4)
                    onClicked: fim.text = fimDeJogo.fimDoAnoPassado
                }
                Rotulo { visible: fimDeJogo.zerou; text: "Condição de zeramento"; fraco: true; font.pixelSize: 14; Layout.topMargin: 4; Layout.bottomMargin: -6 }
                RowLayout {
                    visible: fimDeJogo.zerou
                    Layout.fillWidth: true
                    spacing: 18
                    CampoLista {
                        id: condicao
                        nomeLeitor: "Condição de zeramento"
                        Layout.fillWidth: true
                        placeholderText: "Ex.: Terminar a história, todas as fases…"
                        opcoes: fimDeJogo.condicoes
                    }
                    Interruptor { id: cem; text: "Fiz 100%" }
                }
                Rotulo { visible: fimDeJogo.largou; text: "Por que abandonou"; fraco: true; font.pixelSize: 14; Layout.topMargin: 4; Layout.bottomMargin: -6 }
                AreaTexto {
                    id: opiniao
                    Layout.fillWidth: true
                    alturaMinima: 72
                    nomeLeitor: fimDeJogo.largou ? "Por que abandonou" : "Sua opinião"
                    placeholderText: fimDeJogo.largou ? "O que fez você largar o jogo? (opcional)" : "O que você achou? (opcional)"
                }
                RowLayout {
                    Layout.topMargin: 6
                    spacing: 10
                    Botao { text: fimDeJogo.textos.botao; icone: fimDeJogo.textos.icone; tipo: fimDeJogo.zerou ? "destaque" : "primario"; onClicked: fimDeJogo.salvar() }
                    Botao { text: "Ainda não"; tipo: "fantasma"; dica: "Fechar sem mudar nada (Esc)"; onClicked: fimDeJogo.close() }
                }
            }
        }
    }
}
