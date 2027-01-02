import QtQuick
import QtQuick.Layouts

// Os dados de um jogo para ler: datas, tempo, dificuldade... Só aparece o que está preenchido.
Flow {
    id: f
    property var jogo: ({})
    property var constantes: app.constants()
    spacing: 26
    readonly property var itens: {
        var j = jogo || {}, l = []
        function por(rotulo, valor) { if (valor) l.push({ rotulo: rotulo, valor: valor }) }
        var fim = j.status === "dropped" ? "Abandonado em" : "Finalizado em"
        if (j.status === "endless" && !j.finishedOn) por("Jogando desde", j.startedOn)
        else if (j.startedOn && j.finishedOn) por("Jogou de", j.startedOn === j.finishedOn ? j.startedOn : j.startedOn + " a " + j.finishedOn)
        else { por("Iniciado em", j.startedOn); por(fim, j.finishedOn) }
        if (j.postTime && j.status === "endless") por("Tempo jogado", j.totalTime)      // um infinito não se zera: é tudo um tempo só
        else if (j.postTime) { por("Para zerar", j.playtime ? j.playtimeEdit : ""); por("Depois de zerar", j.postTime); por("Ao todo", j.playtime ? j.totalTime : "") }
        else por("Tempo jogado", j.playtime ? (j.playtimeEdit || j.playtime) + (j.replayTime ? " + " + j.replayTime + " rejogando" : "") : "")
        if (j.status !== "played" && j.status !== "dropped" && j.status !== "endless") por("Duração estimada", j.estimate)
        por("Dificuldade", j.difficultyLabel)
        if (j.status === "backlog" || j.status === "wishlist")
            por("Vontade de jogar", j.interest === "high" ? "Quero muito" : (j.interest === "someday" ? "Talvez um dia" : "Quero jogar"))
        por("Condição de zeramento", j.completion)
        por("Por que abandonou", j.dropReason)
        return l
    }
    Repeater {
        model: f.itens
        Column {
            id: fato
            required property var modelData
            spacing: 2
            Rotulo { text: fato.modelData.rotulo; fraco: true; font.pixelSize: Tema.px(13) }
            Rotulo { width: Math.min(implicitWidth, f.width); text: fato.modelData.valor; font.pixelSize: Tema.px(16); font.weight: Tema.peso(Font.DemiBold)
                     wrapMode: Text.Wrap; elide: Text.ElideNone }
        }
    }
}
