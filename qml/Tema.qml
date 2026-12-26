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
    property bool toque: false                      // o Android: não há mouse, e o dedo pede alvos maiores
    readonly property bool celular: larguraJanela < 700
    readonly property bool apertado: larguraJanela < 400      // celular estreito
    readonly property string aparelho: toque ? "aparelho" : "computador"      // nos textos: "guardado neste…"
    readonly property bool retro: cara !== "futurista"

    readonly property var paletaRetro: ({ bg: "#1a1024", bgDeep: "#120a1a", surface: "#24172f", surface2: "#30203f", surface3: "#45305a",
        line: "#3d2a4f", line2: "#7a5790", text: "#ffeed6", text2: "#ecd0c6", muted: "#c9a6b8", faint: "#bd9bb0", apagado: "#80658c" })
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
    readonly property color accent: retro ? "#6ff0b5" : "#fcee0a"
    readonly property color accentStrong: Qt.lighter(accent, retro ? 1.12 : 1.3)
    readonly property color accentInk: retro ? "#12301f" : "#0b0a0d"
    readonly property color accentSoft: alfa(accent, .14)
    readonly property color titulo: retro ? "#ffc857" : "#ff4a66"        // títulos das seções
    readonly property color principal: retro ? "#ff7d5c" : "#fcee0a"      // o botão mais importante da tela
    readonly property color principalInk: retro ? "#1a1024" : "#0b0a0d"
    readonly property color dado: retro ? "#ffc857" : "#3df2e4"           // números e barras de progresso
    readonly property color danger: retro ? "#ff8a80" : "#ff5c75"
    readonly property color dangerSoft: alfa(danger, .14)
    readonly property color ok: retro ? "#6ff0b5" : "#3df2e4"
    readonly property color warn: retro ? "#ffc857" : "#ffb02e"
    // dourado do 100%
    readonly property color goldHi: "#fff1bf"
    readonly property color gold: "#f2c14e"
    readonly property color goldLo: "#c98f2a"
    readonly property color goldInk: "#3a2604"
    readonly property color goldText: "#f2c14e"
    // ícone de nota
    readonly property color star: "#ffc247"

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
        case "played": return retro ? "#6ff0b5" : "#3df2e4"
        case "playing": return retro ? "#ffc857" : "#fcee0a"
        case "dropped": return retro ? "#ff8a80" : "#ff5c75"
        case "backlog": return retro ? "#c3a8e0" : "#c9b2b8"
        case "wishlist": return retro ? "#ff9ad5" : "#ff8cf0"
        }
        return muted
    }
    // mapa de atividade: 0 (nada) a 4 (muita coisa no dia)
    function corAtividade(nivel) {
        if (nivel <= 0) return surface2
        return alfa(accent, [0, .28, .5, .75, 1][Math.min(nivel, 4)])
    }

    // tipografia: as letras das duas caras são menores que o normal, por isso os tamanhos passam por px()
    readonly property string fonte: retro ? "Jersey 10" : "Rajdhani"
    readonly property string fonteTitulo: retro ? "Jersey 10" : "Oxanium"
    readonly property var eixosTitulo: retro ? ({}) : ({ "wght": 800 })
    function px(n) {
        if (retro) return Math.round(n * (n >= 20 ? 1.34 : 1.48))
        return Math.round(n * (n >= 20 ? 1 : 1.16))
    }
    // a letra de pixel só tem um peso; engrossar por conta própria borra os quadradinhos
    function peso(w) { return retro ? Font.Normal : (w <= Font.Medium ? Font.Medium : (w === Font.DemiBold ? Font.DemiBold : Font.Bold)) }
    readonly property int tTexto: px(15)
    readonly property int tTitulo: px(30)

    // medidas
    readonly property int raio: 12
    readonly property int raioG: 18
    readonly property int margem: celular ? 16 : 28
    readonly property int larguraMax: 1280
    // Os "raios" das telas viram o recorte de cada cara: degrau de pixel no retrô, canto cortado no futurista.
    function corte(raio, largura, altura) {
        var menor = Math.min(largura, altura)
        if (retro) return menor < 14 ? 2 : (raio >= 12 && menor > 60 ? 4 : 3)
        return Math.round(Math.min(menor * .42, raio >= 12 ? raio * 1.25 : raio))
    }
    // largura mínima de cada capa na grade da Biblioteca (P, M ou G)
    // no celular em pé: 4, 3 ou 2 por linha (uma só ficava maior que a tela)
    readonly property int larguraCapa: celular ? (capas === "p" ? 80 : (capas === "g" ? 150 : 106)) : (capas === "p" ? 158 : (capas === "g" ? 248 : 200))
}
