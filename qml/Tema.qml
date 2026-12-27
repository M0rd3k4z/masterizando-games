pragma Singleton
import QtQuick

// Cores, letras e medidas do app. Existem duas caras, que a pessoa troca pelo botão do topo ou em
// Ajustes › Personalizar: "retro" (pixel art, fim de tarde) e "futurista" (preto, amarelo e vermelho).
QtObject {
    id: t
    // definidos pela janela (Main.qml) a partir dos Ajustes
    property string cara: "retro"
    property string capas: "m"
    property real larguraJanela: 1320
    readonly property bool retro: true      // só no teste: a Futurista fica de fora

    readonly property var paletaRetro: ({ bg: "#000000", bgDeep: "#000000", surface: "#050505", surface2: "#0f0e0d", surface3: "#2b2926", line: "#2b2926", line2: "#5a5650", text: "#f4efe4", text2: "#e2dccf", muted: "#b8b2a6", faint: "#a8a296", apagado: "#5a5650" })
    readonly property var paletaFuturista: ({ bg: "#0b0a0d", bgDeep: "#060508", surface: "#160e13", surface2: "#23131b", surface3: "#3b1b26",
        line: "#4d2230", line2: "#a0324a", text: "#f6f2e4", text2: "#dfd0cc", muted: "#e08f9b", faint: "#cf8b97", apagado: "#7c4c57" })
    readonly property var p: retro ? paletaRetro : paletaFuturista

    // fundo e superfícies
    readonly property color bg: p.bg
    readonly property color bgDeep: p.bgDeep
    readonly property color surface: p.surface
    readonly property color surface2: p.surface2
    readonly property color surface3: p.surface3
    readonly property color line: p.line
    readonly property color line2: p.line2
    // texto
    readonly property color text: p.text
    readonly property color text2: p.text2
    readonly property color muted: p.muted
    readonly property color faint: p.faint
    readonly property color apagado: p.apagado      // só para o que está desligado
    // destaque e avisos
    readonly property color accent: retro ? "#f4efe4" : "#fcee0a"
    // o coral é só para o que está acontecendo agora: o jogo em andamento, o cronômetro e o botão que cuida dele
    readonly property color agora: "#ff7a66"
    readonly property color agoraInk: "#1c0805"
    readonly property color accentStrong: Qt.lighter(accent, retro ? 1.12 : 1.3)
    readonly property color accentInk: retro ? "#000000" : "#0b0a0d"
    readonly property color accentSoft: alfa(accent, .14)
    readonly property color titulo: retro ? "#f4efe4" : "#ff4a66"        // títulos das seções
    readonly property color principal: retro ? "#f4efe4" : "#fcee0a"      // o botão mais importante da tela
    readonly property color principalInk: retro ? "#000000" : "#0b0a0d"
    readonly property color dado: retro ? "#f4efe4" : "#3df2e4"           // números e barras de progresso
    readonly property color contexto: "#7d776c"      // num gráfico, o que só acompanha o que está em destaque
    readonly property color danger: retro ? "#e5677a" : "#ff5c75"
    readonly property color dangerSoft: alfa(danger, .14)
    readonly property color ok: retro ? "#f4efe4" : "#3df2e4"
    readonly property color warn: retro ? "#e3bd76" : "#ffb02e"
    // dourado do 100%
    readonly property color goldHi: "#f4efe4"
    readonly property color gold: "#000000"
    readonly property color goldLo: "#c98f2a"
    readonly property color goldInk: "#f4efe4"
    readonly property color goldText: "#f4efe4"
    // ícone de nota
    readonly property color star: "#f4efe4"

    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    // Garante que uma cor (de console, por exemplo) apareça sobre o fundo dos painéis.
    function destacar(cor: color): color {
        var fundo = 0.2126 * surface.r + 0.7152 * surface.g + 0.0722 * surface.b
        var l = 0.2126 * cor.r + 0.7152 * cor.g + 0.0722 * cor.b
        if (Math.abs(l - fundo) >= 0.1) return cor
        return Qt.tint(cor, Qt.rgba(1, 1, 1, .34))
    }

    function statusColor(s) {
        switch (s) {
        case "played": return retro ? "#f4efe4" : "#3df2e4"
        case "playing": return retro ? "#ff7a66" : "#fcee0a"
        case "dropped": return retro ? "#6e6960" : "#ff5c75"
        case "backlog": return retro ? "#a8a296" : "#c9b2b8"
        case "wishlist": return retro ? "#a8a296" : "#ff8cf0"
        }
        return muted
    }
    // mapa de atividade: 0 (nada) a 4 (muita coisa no dia)
    function corAtividade(nivel) {
        if (nivel <= 0) return surface2
        return alfa(accent, [0, .28, .5, .75, 1][Math.min(nivel, 4)])
    }

    readonly property int fino: Font.Light      // nomes grandes
    // tipografia: as letras das duas caras são menores que o normal, por isso os tamanhos passam por px()
    readonly property string fonte: retro ? "Adwaita Sans" : "Rajdhani"
    readonly property string fonteTitulo: retro ? "Adwaita Sans" : "Oxanium"
    readonly property var eixosTitulo: retro ? ({}) : ({ "wght": 800 })
    function px(n) {
        if (retro) return Math.round(n * (n >= 20 ? 1.02 : 1.1))
        return Math.round(n * (n >= 20 ? 1 : 1.16))
    }
    // a letra de pixel só tem um peso; engrossar por conta própria borra os quadradinhos
    function peso(w) { return retro ? (w <= Font.Medium ? Font.Normal : (w === Font.DemiBold ? Font.Medium : Font.DemiBold)) : (w <= Font.Medium ? Font.Medium : (w === Font.DemiBold ? Font.DemiBold : Font.Bold)) }
    readonly property int tTexto: px(15)
    readonly property int tTitulo: px(30)

    // medidas
    readonly property int raio: 12
    readonly property int raioG: 18
    readonly property int margem: 28
    readonly property int larguraMax: 1280
    // Os "raios" das telas viram o recorte de cada cara: degrau de pixel no retrô, canto cortado no futurista.
    function corte(raio, largura, altura) {
        var menor = Math.min(largura, altura)
        if (retro) return menor < 14 ? 2 : (raio >= 12 && menor > 60 ? 4 : 3)
        return Math.round(Math.min(menor * .42, raio >= 12 ? raio * 1.25 : raio))
    }
    // largura mínima de cada capa na grade da Biblioteca (P, M ou G)
    readonly property int larguraCapa: capas === "p" ? 158 : capas === "g" ? 248 : 200
}
