<p align="center">
  <img src="docs/imagens/faixa.webp" alt="Masterizando Games: o diário dos jogos que você masterizou. Para Linux e Windows, sem internet, em português. De um lado, a cara retrô em pixel art; do outro, a futurista." width="100%">
</p>

<p align="center">
  <b>Anote o que você joga, dê nota, cronometre cada jogatina e veja o seu ano em jogos.</b><br>
  Um programa de verdade, com janela própria, para Linux, Windows e Android.<br>
  100% sem internet, sem coletar nenhum dado seu e de código aberto.
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇ Baixar</b></a> &nbsp;·&nbsp;
  <a href="#como-instalar">Como instalar</a> &nbsp;·&nbsp;
  <a href="#o-que-ele-faz">O que ele faz</a> &nbsp;·&nbsp;
  <a href="#seus-dados-são-seus">Seus dados</a> &nbsp;·&nbsp;
  <a href="#achou-um-defeito-ou-teve-uma-ideia">Defeitos e ideias</a> &nbsp;·&nbsp;
  <a href="NOVIDADES.md">Novidades</a>
</p>

## Duas caras, um botão

Escolha entre **Retrô** e **Futurista** e troque quando quiser, em qualquer tela, pelo botão do topo ou com
<kbd>Ctrl</kbd>+<kbd>T</kbd>. O Masterizando Games lembra a sua escolha.

<img src="docs/imagens/inicio.webp" alt="Início na cara Retrô: o jogo do momento com o cronômetro, uma cena em pixel art com o jogo na TV, a meta do ano e os últimos zerados" width="100%">

**Retrô.** Pixel art, com o seu jogo passando na TV. De dia é fim de tarde, das 19h às 6h é noite, e o gato só acorda
quando o cronômetro está contando.

<img src="docs/imagens/inicio-futurista.webp" alt="Início na cara Futurista: o jogo do momento com a capa e o cronômetro, e a meta do ano num painel amarelo" width="100%">

**Futurista.** Preto, amarelo e vermelho, com cantos cortados e falhas de sinal na capa.

## No computador e no celular

<img src="docs/imagens/celular.webp" alt="O aplicativo no celular: Início e Biblioteca na cara Retrô, Início e Diário na cara Futurista" width="100%">

As mesmas telas, arrumadas para a mão: o menu desce para o rodapé e os botões crescem. Para levar os jogos de um para o
outro, use a cópia de segurança.

## Por dentro

<table>
  <tr>
    <td width="50%"><img src="docs/imagens/biblioteca.webp" alt="Biblioteca com as capas dos jogos"><br><b>Biblioteca</b><br>Todas as suas capas, com busca, filtros e ordem.</td>
    <td width="50%"><img src="docs/imagens/jogo.webp" alt="Página de um jogo, com nota, tempo jogado e opinião"><br><b>Página do jogo</b><br>Nota, tempo, opinião e histórico de jogatinas.</td>
  </tr>
  <tr>
    <td><img src="docs/imagens/retrospectiva.webp" alt="Retrospectiva do ano com gráfico por mês e os cinco melhores jogos"><br><b>Retrospectiva</b><br>O seu ano em jogos, pronto para salvar como imagem. Aparece em dezembro.</td>
    <td><img src="docs/imagens/diario.webp" alt="Diário com o que foi jogado em cada dia"><br><b>Diário</b><br>O que você começou, jogou e zerou, dia a dia.</td>
  </tr>
  <tr>
    <td><img src="docs/imagens/estatisticas.webp" alt="Estatísticas com totais e notas"><br><b>Estatísticas</b><br>Notas, gêneros, consoles e fila.</td>
    <td><img src="docs/imagens/personalizar.webp" alt="Ajustes, com a escolha entre as caras Retrô e Futurista"><br><b>Do seu jeito</b><br>A cara, o tamanho das capas e das letras e o que aparece no Início.</td>
  </tr>
</table>

<sub>As notas, os tempos e as opiniões das imagens são inventados. As capas são dos donos de cada jogo e aparecem só como
exemplo: o Masterizando Games não vem com capas, você põe as suas.</sub>

## O que ele faz

| | |
|:--:|---|
| ⏱️ | **Cronômetro.** Inicie, pause, continue e conclua a jogatina. O tempo soma no jogo e fica no histórico. Ele aparece no topo em qualquer tela, é gravado a cada 10 segundos e não conta o computador suspenso. |
| 🕹️ | **Duas caras,** Retrô e Futurista, com um botão para trocar. |
| 🏆 | **Zerei!** Um botão para guardar nota, tempo, data e 100% numa janela só. |
| 💙 | **Notas de 1 a 10, e a 11.** A 11 é do Jogo da vida. |
| 🎲 | **O que jogar agora.** Um sorteio que respeita o tempo que você tem e o gênero que quer. |
| 📋 | **Próximos.** Uma fila de até 5 jogos, em ordem, para decidir de antemão. |
| 🎯 | **Meta do ano e rejogadas,** tudo no diário. |
| 🖼️ | **Capas** por arquivo, arrastando, colando com Ctrl+V ou várias de uma vez. |
| ⌨️ | **Tudo pelo teclado,** com nomes para leitor de tela. |

## Como instalar

### No Linux, com o AppImage

1. Baixe o `Masterizando-Games-x86_64.AppImage` na [página de versões](../../releases/latest).
2. Clique nele com o botão direito › **Propriedades** › **Permissões** › marque **Permitir executar como programa**.
3. Dê dois cliques.
4. Para ter o ícone no menu: **Ajustes** › **O aplicativo** › **Colocar no menu**.

### No Linux, com o Flatpak

O Flatpak instala aplicativos numa área separada do sistema. Nele, o próprio Linux bloqueia a internet do Masterizando Games.

1. Baixe o `Masterizando-Games.flatpak` na [página de versões](../../releases/latest).
2. Dê dois cliques, para abrir na loja de aplicativos, ou use o terminal: `flatpak install --user ./Masterizando-Games.flatpak`.
3. Abra pelo menu de aplicativos. Para atualizar, instale o arquivo novo do mesmo jeito.

Na primeira vez, o Flatpak pode baixar a base que os aplicativos dele dividem (uns 700 MB).

> **AppImage ou Flatpak?** Os dois usam a mesma biblioteca de jogos e só um abre por vez. Se for usar os dois, atualize
> também o AppImage: a 1.2 e as anteriores não percebem o Flatpak aberto. Remover um deles não apaga os jogos.

### No Windows 10 ou 11 (64 bits)

1. Baixe o `Masterizando-Games-Instalador.exe` na [página de versões](../../releases/latest) e dê dois cliques.
2. O Windows pode mostrar o aviso azul "O Windows protegeu o computador", porque o instalador não tem assinatura digital
   (um certificado pago que identifica o autor). Clique em **Mais informações** › **Executar assim mesmo**.
3. Siga o instalador. Ele não pede senha de administrador e põe o Masterizando Games no menu Iniciar.

Para atualizar, instale a versão nova por cima. Remover o Masterizando Games não apaga os seus jogos.

### No Android 10 ou mais novo

1. No celular, baixe o `Masterizando-Games-Android.apk` na [página de versões](../../releases/latest) e toque nele.
2. O Android pergunta se pode instalar aplicativos vindos do navegador ou do gerenciador de arquivos, porque este não vem
   da loja. Permita só para instalar e, se quiser, desligue depois.
3. O Play Protect (a proteção do Google) pode avisar que não conhece o aplicativo. Toque em **Mais detalhes** ›
   **Instalar assim mesmo**.

Para atualizar, instale a versão nova por cima. Serve para celulares de 64 bits, que são quase todos desde 2017.

O cronômetro continua contando com a tela apagada ou o aplicativo fechado. O Masterizando Games do celular não pede nenhuma
permissão, nem a de internet: o próprio Android bloqueia a rede dele.

> **No Android, desinstalar apaga os seus jogos.** Antes, faça uma cópia de segurança em Ajustes › Seus dados. O celular e o
> computador não se atualizam sozinhos um pelo outro: cada um tem a sua biblioteca.

> **Para levar os jogos de um aparelho para o outro,** faça uma cópia de segurança (.zip) num e restaure no outro.
> Vale entre Linux, Windows e Android, em qualquer sentido.

> **Já usava o Zerei ou o Backlog Local?** É o mesmo aplicativo, com nome novo. Feche o antigo e abra este: seus jogos
> aparecem sozinhos, e as cópias de segurança antigas continuam abrindo.

## Seus dados são seus

**O Masterizando Games não coleta nenhum dado.** Não tem conta, anúncio, estatística de uso nem rastreador, e funciona
**100% sem internet**: não existe nele nenhuma parte que envie ou baixe alguma coisa. Um teste automático confere isso a
cada mudança no código, e no Flatpak e no Android o próprio sistema bloqueia a internet do aplicativo.

Ele guarda um registro de erros (`backlog.log`) só no seu computador. Ninguém recebe esse arquivo, a não ser que você
mesmo resolva mostrar. Tudo o que você escreve fica no seu computador, na pasta `~/.local/share/backlog-local`
(o nome antigo ficou para nada se perder na troca). No Windows, a pasta é `%LOCALAPPDATA%\BacklogLocal`.
No Android, é a área particular do aplicativo, onde nenhum outro entra.

- **Cópia de segurança (.zip):** em Ajustes › Seus dados. Leva jogos, capas, notas, opiniões e jogatinas.
- **Cópia automática toda semana** na pasta que você escolher, como um pen drive ou outro HD (só no computador).
- **Restaurar tem volta:** a biblioteca atual é guardada antes, e o aviso traz o botão "Desfazer".
- **Removeu sem querer?** O jogo fica 30 dias em "Removidos recentemente".
- **Começar do zero:** em Ajustes › Seus dados, "Limpar tudo" esvazia o Masterizando Games. Ele pede que você escreva LIMPAR e
  guarda uma cópia de tudo antes; o botão "Trazer de volta" desfaz.
- **Planilha:** dá para exportar e importar. O histórico de jogatinas vai só na cópia .zip.

## Achou um defeito ou teve uma ideia?

Conte na aba [**Issues**](../../issues) desta página ("issue" é como o GitHub chama cada recado). Não precisa entender de
programação.

1. Entre no GitHub. Se não tiver conta, crie uma, é de graça: <https://github.com/signup>.
2. Veja na [lista](../../issues?q=is%3Aissue) se alguém já contou o mesmo. Se sim, reaja com 👍 ou comente lá.
3. Clique em [**New issue**](../../issues/new/choose) (novo recado) e escolha:
   - **🐞 Achei um defeito**, para algo que não funciona ou aparece errado;
   - **💡 Tenho uma ideia**, para sugerir uma função ou uma melhoria.
4. Preencha o formulário com as suas palavras e clique em **Create** (criar). Fotos da tela ajudam: é só arrastar para
   dentro do campo.

A resposta aparece no mesmo recado, e o GitHub avisa você por e-mail.

> **Os recados são públicos.** Não envie a sua cópia de segurança (.zip), o banco (.db) nem dados pessoais.

## Código aberto

O Masterizando Games é um programa livre, com a licença [GPL-3.0](LICENSE): você pode usar, estudar, mudar e passar adiante. Quem
distribuir uma versão modificada precisa deixar o código dela aberto também. As capas dos jogos nas imagens desta página são
dos seus donos e não fazem parte da licença.

<details>
<summary><b>Atalhos de teclado</b></summary>
<br>

| Tecla | Faz |
|-------|-----|
| <kbd>/</kbd> ou <kbd>Ctrl</kbd>+<kbd>F</kbd> | Procurar jogo |
| <kbd>N</kbd> ou <kbd>Ctrl</kbd>+<kbd>N</kbd> | Adicionar jogo |
| <kbd>Ctrl</kbd>+<kbd>J</kbd> | O que jogar agora |
| <kbd>Ctrl</kbd>+<kbd>T</kbd> | Trocar a cara: retrô ou futurista |
| <kbd>Ctrl</kbd>+<kbd>1</kbd> a <kbd>5</kbd> | Início, Biblioteca, Diário, Estatísticas e Ajustes |
| <kbd>Tab</kbd>, setas e <kbd>Enter</kbd> | Andar pela tela, escolher e abrir |
| <kbd>M</kbd> | Ações rápidas do jogo escolhido na Biblioteca |
| <kbd>Espaço</kbd> | Escolher vários jogos na Biblioteca |
| <kbd>E</kbd> | Editar o jogo aberto |
| <kbd>←</kbd> <kbd>→</kbd> | Jogo anterior e próximo (na página do jogo) |
| <kbd>Esc</kbd> ou <kbd>Alt</kbd>+<kbd>←</kbd> | Voltar |
| <kbd>Ctrl</kbd>+<kbd>V</kbd> | Colar a capa copiada |
| <kbd>?</kbd> ou <kbd>F1</kbd> | Mostrar os atalhos |

</details>

<details>
<summary><b>Se algo der errado</b></summary>
<br>

- **A janela pisca ou fica em branco:** Ajustes › O aplicativo › "Usar o modo compatível". O aplicativo também liga
  esse modo sozinho quando a placa de vídeo falha.
- **Quero voltar a como estava antes de atualizar:** quando uma versão muda o formato dos dados, ela guarda antes uma
  cópia na pasta `backups`, com o nome `backlog-antes-da-versao-…`. Restaure por Ajustes › Seus dados.
- **O que aconteceu?** O registro do aplicativo fica no arquivo `backlog.log`, na pasta dos seus dados
  (Ajustes › O aplicativo › "Abrir a pasta").

</details>

<details>
<summary><b>Para quem mexe no código</b></summary>
<br>

- `nativo.py` abre a janela; `ponte.py` liga as telas (pasta `qml/`) às regras em `servico.py`, que junta os assuntos
  da pasta `regras/`.
- `store.py` (banco SQLite, esquema 7), `catalog.py` (notas, gêneros, datas), `library.py` (filtros e ordem),
  `resumos.py` (diário, fila), `spreadsheet.py` (planilha), `backup.py` (cópias .zip) e `erros.py`
  (motivos dos erros em português).
- Rodar sem o AppImage: Python 3.10+, `pip install -r requirements.txt` e depois `python nativo.py`.
- Rodar os testes: `pip install -r requirements-testes.txt` e depois `python -m pytest`.
- Montar o AppImage: primeiro `python3 empacotar/baixar_ferramentas.py`, que baixa as ferramentas em versões fixas para
  `build/ferramentas` e confere cada uma (com `--lista`, só mostra o que seria baixado). Depois, na pasta do projeto:

  ```bash
  F=build/ferramentas; XCB_UTIL_DIR=$F/xcb empacotar/montar-appimage.sh $F/cpython-*.tar.gz $F/appimagetool-x86_64.AppImage $F/runtime-x86_64 $F/rodas $F/xcb/libxcb-cursor.so.0
  ```
- O Flatpak é montado a partir do AppImage, com `empacotar/flatpak/montar.sh`. O GitHub monta e testa os dois
  (`.github/workflows/flatpak.yml`): `testar.sh` roda os testes na área isolada e `conferir.sh` instala, usa e remove.
- O instalador do Windows é montado e testado pelo GitHub (`.github/workflows/windows.yml`), com os roteiros de
  `empacotar/windows/`: `montar.py` junta o Python, o Qt e o aplicativo; `instalador.iss` faz o instalador; e
  `conferir.py` instala, usa, atualiza e remove, com dados inventados.
- O pacote do Android também é montado e testado pelo GitHub (`.github/workflows/android.yml`), com os roteiros de
  `empacotar/android/`: `montar.py` usa o caminho oficial do Qt (pyside6-android-deploy); `testar.sh` roda os testes dentro de
  um Android virtual; e `conferir.sh` instala e usa. O que muda no Android fica em `aparelho.py` (arquivos), em
  `desktop.ANDROID` e, nas telas, em `Tema.celular` (tela estreita) e `Tema.toque` (sem mouse).

</details>

<sub>Feito com Qt e PySide6 (LGPL-3.0), fontes Jersey 10, Rajdhani e Oxanium (SIL OFL, em `fontes/`), ícones Lucide (ISC, em
`recursos/`) e openpyxl (MIT, em `vendor/`).</sub>
