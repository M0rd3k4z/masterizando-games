import QtQuick
import QtQuick.Layouts

// Perfil: nome, foto, recado e a imagem da faixa do Início.
Janela {
    id: p
    fechaFora: false
    property var perfil: ({ name: "", note: "", avatar: "", banner: "", bannerMode: "auto", bannerGame: 0, hasBannerImage: false })
    largura: 600
    titulo: "Seu perfil"
    subtitulo: "Aparece no topo do Início e no resumo do ano. Fica só neste computador."
    function abrir() {
        var r = app.profile()
        if (r.error) { Nav.toast("error", r.error); return }
        perfil = r
        nome.text = r.name
        recado.text = r.note
        open()
    }
    function aplicar(r) {
        if (!r || r.cancelled) return
        if (r.error) { Nav.toast("error", r.error); return }
        perfil = r
    }
    function salvar() {
        var r = app.saveProfile(nome.text, recado.text)
        if (r.error) { Nav.toast("error", r.error); return }
        close()
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 18
        Avatar { url: p.perfil.avatar; nome: nome.text.trim(); tamanho: 84 }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            Rotulo { text: "Nome"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
            Campo { nomeLeitor: "Nome"; id: nome; Layout.fillWidth: true; maximumLength: 40; placeholderText: "Como você quer ser chamado" }
            RowLayout {
                spacing: 8
                Layout.topMargin: 2
                Botao { compacto: true; text: p.perfil.avatar ? "Trocar a foto" : "Escolher uma foto"; icone: "camera"
                        onClicked: p.aplicar(app.setProfileImage("avatar", "arquivo")) }
                Botao { visible: p.perfil.avatar !== ""; compacto: true; tipo: "fantasma"; text: "Tirar a foto"
                        onClicked: p.aplicar(app.setProfileImage("avatar", "")) }
            }
        }
    }
    Rotulo { text: "Recado"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
    AreaTexto { nomeLeitor: "Recado"; id: recado; Layout.fillWidth: true; alturaMinima: 76; placeholderText: "Uma frase sua, um lembrete, o que você quiser." }

    Rotulo { text: "Imagem da faixa do Início"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.topMargin: 4 }
    Flow {
        Layout.fillWidth: true
        spacing: 10
        Segmentos {
            compacto: true
            atual: p.perfil.bannerMode
            opcoes: [{ key: "auto", label: "Automática", dica: "A capa do seu favorito nº 1" }, { key: "game", label: "Capa de um jogo" },
                     { key: "image", label: "Minha imagem" }, { key: "none", label: "Sem imagem" }]
            onEscolhido: function(k) {
                if (k === "game") { escolher.abrir(); return }
                if (k === "image") {
                    if (p.perfil.hasBannerImage) p.aplicar(app.setBanner("image", 0))
                    else p.aplicar(app.setProfileImage("banner", "arquivo"))
                    return
                }
                p.aplicar(app.setBanner(k, 0))
            }
        }
        Botao { visible: p.perfil.bannerMode === "game"; compacto: true; text: "Escolher outro jogo"; onClicked: escolher.abrir() }
        Botao { visible: p.perfil.bannerMode === "image"; compacto: true; text: "Trocar a imagem"; icone: "image"
                onClicked: p.aplicar(app.setProfileImage("banner", "arquivo")) }
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 6
        Item { Layout.fillWidth: true }
        Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: p.close() }
        Botao { text: "Salvar perfil"; tipo: "primario"; onClicked: p.salvar() }
    }
    EscolherJogo {
        id: escolher
        titulo: "Qual capa vai na faixa?"
        escopo: "all"
        onEscolhido: function(id, nomeJogo) { p.aplicar(app.setBanner("game", id)) }
    }
}
