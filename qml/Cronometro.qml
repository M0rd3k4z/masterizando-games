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
    function feito(r) { if (r && r.error) Nav.toast("error", r.error) }
    spacing: 8
    Botao {
        compacto: c.compacto
        tipo: c.meu ? "secundario" : (c.destaque ? "destaque" : "contorno")
        icone: c.contando ? "pause" : "play"
        text: c.contando ? "Pausar" : (c.meu ? "Continuar" : "Iniciar")
        dica: c.meu ? "" : "Ligar o cronômetro"
        onClicked: c.feito(c.contando ? app.pauseStopwatch() : app.startStopwatch(c.jogoId))
    }
    Botao { visible: c.meu; compacto: c.compacto; tipo: c.destaque ? "destaque" : "contorno"; icone: "check"; text: c.compacto ? "Concluir" : "Concluir jogatina"
            dica: c.compacto ? "Concluir a jogatina e guardar no histórico" : ""; onClicked: Nav.askStop() }
    Botao {
        visible: !c.meu
        compacto: c.compacto
        icone: "clock"
        text: c.compacto ? "" : "Anotar tempo"
        dica: c.compacto ? "Anotar tempo" : ""
        onClicked: Nav.askTime(c.jogoId)
    }
}
