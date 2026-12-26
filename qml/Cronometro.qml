import QtQuick
import QtQuick.Layouts

// Os botões do cronômetro de um jogo: Iniciar, Pausar ou Continuar, Concluir, Anotar tempo.
RowLayout {
    id: c
    property int jogoId: 0
    property bool compacto: true
    property bool destaque: false        // no topo do Início, o botão que importa vem cheio
    readonly property bool meu: app.stopwatch.active && app.stopwatch.gameId === jogoId
    readonly property bool contando: meu && app.stopwatch.running
    property bool semAnotar: false       // no cartão estreito, anotar o tempo fica nas ações rápidas
    readonly property bool curto: compacto || Tema.celular
    spacing: 8
    Botao {
        compacto: c.compacto
        tipo: c.meu ? "secundario" : (c.destaque ? "destaque" : "contorno")
        icone: c.contando ? "pause" : "play"
        text: c.contando ? "Pausar" : (c.meu ? "Continuar" : "Iniciar")
        dica: c.meu ? "" : "Ligar o cronômetro"
        onClicked: Nav.showError(c.contando ? app.pauseStopwatch() : app.startStopwatch(c.jogoId))
    }
    Botao { visible: c.meu; compacto: c.compacto; tipo: c.destaque ? "destaque" : "contorno"; icone: "check"; text: c.curto ? "Concluir" : "Concluir jogatina"
            dica: c.curto ? "Concluir a jogatina e guardar no histórico" : ""; onClicked: Nav.askStop() }
    Botao {
        visible: !c.meu && !c.semAnotar
        compacto: c.compacto
        icone: "clock"
        text: c.curto ? "" : "Anotar tempo"
        dica: c.curto ? "Anotar tempo" : ""
        onClicked: Nav.askTime(c.jogoId)
    }
}
