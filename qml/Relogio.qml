import QtQuick
import QtQuick.Layouts

// O cronômetro ligado, com pausar e concluir. Tocar nele abre o jogo.
Caixa {
    id: relogio
    objectName: "relogio"
    signal erro(string texto)
    implicitWidth: linhaRelogio.implicitWidth + 18
    implicitHeight: 40
    radius: 10
    color: Tema.accentSoft
    border.width: 1
    border.color: Tema.alfa(Tema.accent, app.stopwatch.running ? .8 : .3)
    HoverHandler { id: sobreRelogio; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: Nav.openGame(app.stopwatch.gameId) }
    Loader {
        active: sobreRelogio.hovered && !pausaRelogio.hovered && !paraRelogio.hovered
        sourceComponent: Component { Dica { parent: relogio; visible: true; text: app.stopwatch.name + (app.stopwatch.running ? "" : " (pausado)") } }
    }
    RowLayout {
        id: linhaRelogio
        anchors.centerIn: parent
        spacing: 6
        Icone { nome: "timer"; cor: app.stopwatch.running ? Tema.accent : Tema.muted; tamanho: 18; Layout.leftMargin: 3 }
        Rotulo {
            id: horaRelogio
            text: app.stopwatchText
            color: app.stopwatch.running ? Tema.text : Tema.text2
            font.weight: Tema.peso(Font.Bold)
            font.features: ({ "tnum": 1 })
            Layout.minimumWidth: medida.advanceWidth + 2
            TextMetrics { id: medida; font: horaRelogio.font; text: app.stopwatchText.replace(/[0-9]/g, "0") }
        }
        Botao {
            id: pausaRelogio
            compacto: true; tipo: "fantasma"
            icone: app.stopwatch.running ? "pause" : "play"
            dica: app.stopwatch.running ? "Pausar" : "Continuar"
            onClicked: {
                var r = app.stopwatch.running ? app.pauseStopwatch() : app.startStopwatch(app.stopwatch.gameId)
                if (r.error) relogio.erro(r.error)
            }
        }
        Botao { id: paraRelogio; compacto: true; tipo: "fantasma"; icone: "check"; dica: "Concluir a jogatina"; onClicked: Nav.askStop() }
    }
}
