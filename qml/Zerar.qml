import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// "Zerei": passa o jogo para Zerado já com data, tempo, nota, 100% e opinião.
Janela {
    id: z
    property var jogo: ({})
    property int nota: 0
    largura: 600
    fechaFora: false
    titulo: "Você zerou " + (jogo.name || "") + "?"
    subtitulo: "Confira os dados e salve. Dá para mudar tudo depois, na página do jogo."
    function abrir(id) {
        var r = app.game(id)
        if (r.error) { Nav.toast("error", r.error); return }
        jogo = r
        nota = r.score || 0
        fim.text = r.finishedOn || app.today()
        tempo.text = r.playtimeEdit || ""
        cem.checked = !!r.hundred
        opiniao.text = r.review || ""
        open()
    }
    function salvar() {
        var r = app.finishGame(jogo.id, { finished_on: fim.text, playtime: tempo.text, score: nota,
                                          hundred: cem.checked ? 1 : 0, review: opiniao.text })
        if (r.error) { Nav.toast("error", r.error); return }
        close()
    }
    Linha {
        Layout.fillWidth: true
        spacing: 20
        Capa {
            visible: !Tema.celular
            Layout.preferredWidth: 120
            Layout.preferredHeight: 180
            Layout.alignment: Qt.AlignTop
            url: z.jogo.cover || ""
            nome: z.jogo.name || ""
            corBase: z.jogo.consoleColor || Tema.surface3
            cem: cem.checked
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            Rotulo { text: "Finalizado em"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
            CampoData { nomeLeitor: "Finalizado em"; id: fim; Layout.fillWidth: true }
            Rotulo { text: "Tempo jogado (horas : minutos : segundos)"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); Layout.topMargin: 8 }
            CampoTempo { nomeLeitor: "Tempo jogado"; id: tempo; Layout.fillWidth: true }
            Rotulo { text: "Nota"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); Layout.topMargin: 8 }
            Notas { tamanho: Tema.celular ? Math.min(28, Math.floor((z.width - 74) / 11)) : 28; nota: z.nota; onEscolhida: function(n) { z.nota = n } }
            Interruptor { id: cem; dourado: true; text: "Fiz 100%"; Layout.topMargin: 6 }
        }
    }
    AreaTexto { id: opiniao; Layout.fillWidth: true; alturaMinima: 84; placeholderText: "O que você achou? (opcional)" }
    RowLayout {
        Layout.fillWidth: true
        Item { Layout.fillWidth: true }
        Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: z.close() }
        Botao { text: "Marcar como zerado"; icone: "circle-check"; tipo: "primario"; onClicked: z.salvar() }
    }
}
