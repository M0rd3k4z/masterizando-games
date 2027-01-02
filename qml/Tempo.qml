import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// "Quanto você jogou?": anota um tempo digitado, guarda o do cronômetro ou corrige uma vez já anotada.
Janela {
    id: q
    property string modo: "anotar"       // anotar, cronometro, corrigir
    property int alvo: 0                 // o jogo (anotar) ou o registro (corrigir)
    property string totalAtual: ""
    property bool total: false
    property bool zerado: false          // num jogo zerado, o tempo é de depois (pós-zeramento) ou de antes
    property bool post: false
    property var depois: null            // o que fazer depois de guardar o tempo do cronômetro
    readonly property bool comDia: !total
    largura: 480
    fechaFora: false
    titulo: modo === "corrigir" ? "Corrigir a jogatina" : (modo === "cronometro" ? "Concluir a jogatina" : "Quanto você jogou?")

    function anotar(id) {
        var r = app.game(id)
        if (r.error) { Nav.toast("error", r.error); return }
        modo = "anotar"; alvo = id; totalAtual = r.playtimeEdit || ""; total = false; depois = null
        zerado = r.status === "played"; post = zerado
        subtitulo = r.name + (!totalAtual ? ". Ainda sem tempo anotado." : zerado ? ". Zerado em " + totalAtual + (r.postTime ? ", e mais " + r.postTime + " depois." : ".") : ". Total até agora: " + totalAtual + ".")
        campo.text = ""
        dia.text = app.today()
        open()
        campo.comecar()
    }
    // Para de contar e mostra o tempo para conferir. Fechar sem guardar deixa o cronômetro pausado, com o tempo nele.
    function guardarCronometro(aoGuardar) {
        var c = app.stopwatch
        if (!c.active) return
        var r = app.pauseStopwatch()
        if (r.error) { Nav.toast("error", r.error); return }
        modo = "cronometro"; alvo = c.gameId; total = false; depois = aoGuardar || null; zerado = false
        subtitulo = c.name + ". Confira o tempo que o cronômetro contou e corrija se precisar." + (c.post ? " Entra como pós-zeramento." : "")
        var p = app.stopwatchParts()
        campo.text = p.h + ":" + p.m + ":" + p.s
        dia.text = c.day
        open()
        campo.comecar()
    }
    function corrigir(vez, nome, jaZerou) {
        modo = "corrigir"; alvo = vez.id; total = false; depois = null; zerado = !!jaZerou; post = !!vez.post
        subtitulo = nome + ". O total do jogo acompanha a correção."
        campo.text = vez.time
        dia.text = vez.day
        open()
        campo.comecar()
    }
    function salvar() {
        var dados = Object.assign(campo.partes(), { day: dia.text, total: total })
        if (zerado) dados.post = post && !total
        var r = modo === "cronometro" ? app.finishStopwatch(dados)
              : (modo === "corrigir" ? app.updateSession(alvo, dados) : app.addTime(alvo, dados))
        if (r.error) { Nav.toast("error", r.error); return }
        close()
        if (depois) depois()
    }
    function trocar(paraTotal) {
        if (paraTotal === total) return
        total = paraTotal
        // o total atual já vem escrito, para só ajustar; ao voltar, o campo fica limpo de novo
        if (total && campo.text === "") campo.text = totalAtual
        else if (!total && campo.text === totalAtual) campo.text = ""
        campo.comecar()
    }

    CampoTempo { id: campo; objectName: "campoTempo"; grande: true; Layout.fillWidth: true; onEnter: q.salvar() }
    Segmentos {
        visible: q.zerado
        atual: q.total ? "total" : q.post ? "depois" : "antes"
        opcoes: [{ key: "depois", label: "Depois de zerar" }, { key: "antes", label: "Antes de zerar" }].concat(q.modo === "anotar" ? [{ key: "total", label: "Total certo" }] : [])
        onEscolhido: function(k) { q.post = k === "depois"; q.trocar(k === "total") }
    }
    Rotulo {
        visible: q.zerado && !q.total
        Layout.fillWidth: true
        wrapMode: Text.WordWrap; elide: Text.ElideNone
        fraco: true; font.pixelSize: Tema.px(13)
        text: q.post ? "É o pós-zeramento: conta nas suas horas, sem mexer no tempo que você levou para zerar." : "Soma no tempo que você levou para zerar."
    }
    Segmentos {
        visible: q.modo === "anotar" && !q.zerado
        atual: q.total ? "total" : "somar"
        opcoes: [{ key: "somar", label: "Somar ao total" }, { key: "total", label: "Este é o total certo" }]
        onEscolhido: function(k) { q.trocar(k === "total") }
    }
    Rotulo {
        visible: q.total
        Layout.fillWidth: true
        wrapMode: Text.WordWrap; elide: Text.ElideNone
        fraco: true; font.pixelSize: Tema.px(13)
        text: (q.zerado ? "Troca o tempo que você levou para zerar por este." : "Troca o total do jogo por este tempo.") + " As jogatinas já guardadas continuam no histórico e no diário."
    }
    ColumnLayout {
        visible: q.comDia
        Layout.fillWidth: true
        spacing: 6
        Rotulo { text: "Dia em que jogou"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
        CampoData { nomeLeitor: "Dia em que jogou"; id: dia; Layout.fillWidth: true }
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 4
        Botao { visible: q.modo === "cronometro"; text: "Descartar"; tipo: "perigo"; icone: "trash-2"; onClicked: q.pergunta.open() }
        Item { Layout.fillWidth: true }
        Botao { text: q.modo === "cronometro" ? "Agora não" : "Cancelar"; tipo: "fantasma"; onClicked: q.close() }
        Botao { id: guardar; text: q.modo === "cronometro" ? "Guardar no histórico" : "Guardar"; icone: "check"; tipo: "primario"; onClicked: q.salvar() }
    }
    property Confirmar pergunta: Confirmar {
        titulo: "Descartar este tempo?"
        texto: "O cronômetro volta para zero e este tempo não é somado ao jogo. Não dá para desfazer."
        sim: "Descartar"
        perigo: true
        onConfirmado: {
            var r = app.discardStopwatch()
            if (r.error) { Nav.toast("error", r.error); return }
            q.close()
        }
    }
}
