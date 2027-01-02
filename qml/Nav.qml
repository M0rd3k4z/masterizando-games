pragma Singleton
import QtQuick

// Navegação entre as telas e pedidos que qualquer tela pode fazer à janela.
QtObject {
    id: nav
    property string page: "home"        // home, library, game, add, diary, stats, favorites, settings
    property var params: ({})
    property var history: []
    property string libraryAno: ""       // "": o ano de agora; "2026"; ou "todos"
    property var libraryArgs: ({})       // filtros e ordem da Biblioteca (também usados no Anterior/Próximo)
    property real libraryScroll: 0       // onde a Biblioteca estava rolada (para voltar no mesmo lugar)
    property int libraryFoco: 0          // o jogo que estava escolhido pelo teclado na Biblioteca
    property string inicio: "home"       // tela inicial escolhida em Ajustes

    signal toast(string kind, string text)
    signal focusSearch()
    signal askFinish(int id)             // abrir a janela "Zerei"
    signal askDrop(int id)               // abrir a janela "Abandonei"
    signal askEnd(int id)                // abrir a janela "Finalizar" de um jogo infinito
    signal askTime(int id)               // abrir "Quanto você jogou?" para anotar um tempo
    signal askStop()                     // parar o cronômetro e conferir o tempo
    signal askSuggest()                  // abrir "O que jogar agora"
    signal pasteCover()                  // Ctrl+V com uma imagem copiada, vindo de um campo de texto

    function go(page, params) {
        var h = history.slice()
        h.push({ page: nav.page, params: nav.params })
        if (h.length > 30) h.shift()
        history = h
        nav.params = params || {}
        nav.page = page
    }
    function replace(page, params) {
        nav.params = params || {}
        nav.page = page
    }
    function back() {
        if (history.length === 0) { replace(inicio, {}); return }
        var h = history.slice()
        var last = h.pop()
        history = h
        nav.params = last.params
        nav.page = last.page
    }
    // Acabou dezembro com o app aberto: sai da Retrospectiva, e o "voltar" também não leva mais a ela.
    function closeRetrospective() {
        history = history.filter(function(h) { return h.page !== "retro" })
        if (page === "retro") back()
    }
    // Mostra o erro de uma resposta do app, se houver. Fica aqui porque a ação pode refazer a tela e levar junto o botão.
    function showError(r) { if (r && r.error) toast("error", r.error) }
    // os filtros com o ano junto, do jeito que o app entende
    function comAno() { return Object.assign({ ano: libraryAno || "este" }, libraryArgs) }
    function openGame(id) { go("game", { id: id }) }
    function setLibraryArg(name, value) {
        var a = Object.assign({}, libraryArgs)
        if (value === undefined || value === null || value === "") delete a[name]; else a[name] = value
        if (name === "genre") delete a.sub
        libraryScroll = 0
        libraryArgs = a
    }
    // abre a Biblioteca já filtrada (ex.: "Ver todos" dos zerados)
    function openLibrary(args) {
        libraryScroll = 0
        var a = Object.assign({}, args || {})
        libraryAno = a.ano || ""
        delete a.ano
        libraryArgs = a
        go("library", {})
    }
}
