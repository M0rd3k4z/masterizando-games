# Backlog Local 7.1

Seu diário de jogos, no estilo do Backloggd, feito a partir da planilha "Jogos Zerados".
É um programa de verdade: abre na própria janela, sem navegador, sem servidor, sem terminal
e 100% sem internet.

## Como abrir

1. Feche a versão antiga, se ela estiver aberta.
2. Extraia o `BacklogLocal-Linux.zip`.
3. Dê dois cliques em `BacklogLocal-x86_64.AppImage`.
   Se não abrir, clique com o botão direito no arquivo › Propriedades › Permissões ›
   marque "Permitir executar como programa".
4. Para ter o ícone no menu de aplicativos: Ajustes › O aplicativo › Colocar no menu.

Se o aplicativo já estiver aberto, abrir de novo só traz a janela para a frente.

## Seus dados

Ficam em `~/.local/share/backlog-local`, a mesma pasta de todas as versões anteriores.
Trocar a versão não copia nem apaga nada. Na primeira vez que a 7.1 abre dados de uma
versão mais antiga, ela guarda uma cópia do banco na pasta `backups` antes de atualizar.

- **Cópia de segurança (.zip):** Ajustes › Seus dados. Leva jogos, notas, opiniões, favoritos,
  próximos, rejogadas, jogatinas, conquistas, selos de 100%, perfil e capas. Restaura cópias de qualquer versão.
- **Cópia automática toda semana:** escolha uma pasta (outro HD, pen drive, pasta sincronizada)
  e o aplicativo guarda lá um .zip completo a cada 7 dias (ficam os últimos 5). Se a cópia não puder
  ser feita, um aviso diz o motivo.
- **Restaurar com volta:** antes de restaurar, a biblioteca atual inteira (com capas) é guardada,
  e o aviso traz o botão "Desfazer".
- **Cópias do banco:** uma por dia (as últimas 14) e antes de importar, de restaurar e de renomear em
  todos os jogos.
- **Removidos recentemente:** jogos removidos ficam 30 dias e dá para devolver à biblioteca.
- **Planilha:** exportar em Ajustes › Seus dados; importar (com prévia) em Avançado.
  O "Histórico de jogatinas" não vai na planilha (o tempo total vai); ele está na cópia .zip.

## O que tem

- **Início:** seu perfil (nome, foto, recado e faixa), o que você está jogando com o botão "Zerei",
  a fila **Próximos** (até 5 jogos, em ordem), jogos parados há mais de dois meses, favoritos,
  últimos zerados, vitrine do 100%, últimas opiniões, o ano com a meta, suas notas, os gêneros
  que você mais zera, medalhas e o mapa de atividade. Começa com quatro seções; as outras se ligam em Ajustes.
- **Biblioteca:** capas (pequenas, médias ou grandes) ou tabela, abas por situação, filtros com
  etiquetas, busca que ignora acento, ordem por vários campos e o botão ⋯ na capa para mudar
  situação, nota, 100% e próximos sem abrir o jogo.
- **Página do jogo:** abre para leitura; "Editar" mostra os campos, e tudo se salva sozinho. Capa por arquivo, arrastando ou colando (Ctrl+V).
  Para jogos na fila: duração estimada, vontade de jogar e lugar nos Próximos. Rejogadas e
  histórico do jogo ficam ali também.
- **Cronômetro e tempo exato:** em "Jogando agora" e na página do jogo, "Iniciar" liga o cronômetro
  (um de cada vez), que aparece no topo em qualquer tela. "Concluir" mostra as horas, os minutos
  e os segundos para conferir antes de somar. "Anotar tempo" (o relógio) serve para digitar. Cada
  jogatina fica no histórico da página do jogo e no diário, soma no total e pode ser corrigida ou apagada. O tempo é
  gravado a cada 10 segundos; se o aplicativo fechar no meio, ele pergunta na próxima abertura. O tempo
  com o computador suspenso não conta.
- **O que jogar agora** (o dado no topo, ou Ctrl+J): sorteia entre a fila, o que você está jogando
  e a lista de desejos, conforme o tempo que você tem e o gênero que quer.
- **Diário:** mês a mês, e as conquistas.
- **Estatísticas:** visão geral, gêneros, consoles e anos, a fila (entradas e saídas, tempo
  estimado) e as 12 medalhas em bronze, prata e ouro.
- **Retrospectiva do ano** (botão no Início e em Estatísticas; dá para salvar como imagem): o que você zerou, as horas, a nota média, os meses
  mais intensos, o melhor do ano, o top 5 e trechos das suas opiniões, com a troca de ano no topo.
- **Capas em lote** (Ajustes › Seus dados › Avançado): escolha várias imagens de uma vez, e o nome de cada
  arquivo diz de qual jogo é a capa. Se o jogo não existe, ele entra na fila.
- **Personalizar:** tema escuro, claro ou igual ao sistema; cor de destaque; fundo do tema escuro;
  tamanho das capas e de tudo; qual tela abre primeiro; o que aparece no Início.

## Atalhos de teclado

| Tecla | Faz |
|-------|-----|
| / ou Ctrl+F | Procurar jogo |
| N ou Ctrl+N | Adicionar jogo |
| Ctrl+J | O que jogar agora |
| Ctrl+1 a Ctrl+5 | Início, Biblioteca, Diário, Estatísticas e Ajustes |
| Tab, setas e Enter | Andar pela tela, escolher e abrir |
| M | Ações rápidas do jogo escolhido na Biblioteca |
| Espaço | Escolher vários jogos na Biblioteca |
| E | Editar o jogo aberto |
| ← → | Jogo anterior e próximo (na página do jogo) |
| Esc ou Alt+← | Voltar |
| Ctrl+V | Colar a capa copiada |
| ? ou F1 | Mostrar os atalhos |

## Se algo der errado

- O registro do aplicativo fica em `~/.local/share/backlog-local/backlog.log`.
- Se a janela piscar ou ficar em branco: Ajustes › O aplicativo › "Usar o modo compatível"
  (o aplicativo também liga esse modo sozinho quando a placa de vídeo falha).
- Para voltar à versão 7.0: é só abrir o AppImage antigo. Os jogos e o tempo total continuam lá; só o
  "Histórico de jogatinas" não aparece (e se perde o de um jogo que for removido por ele).
- Para voltar à versão 6.0: abra o AppImage antigo e, nele, vá em Ajustes › Seus dados ›
  Restaurar cópia de segurança e escolha, na pasta `backups`, o arquivo `backlog-antes-da-versao-7.0-*.db`
  (ou `7.1`, se você passou da 6.0 direto para ela), guardado antes de atualizar os dados.

## Para quem mexe no código

- `nativo.py` abre a janela; `ponte.py` liga as telas (pasta `qml/`) às regras em `servico.py`, que
  junta os assuntos da pasta `regras/` (biblioteca, jogos, início, diário, estatísticas, ajustes, importação e
  cópias).
- `store.py` (banco SQLite, esquema 7), `catalog.py` (notas, gêneros, datas), `library.py`
  (filtros e ordem), `resumos.py` (diário, resumo do ano, medalhas, fila), `spreadsheet.py`
  (planilha), `backup.py` (cópias .zip) e `erros.py` (motivos dos erros em português).
- Para rodar sem o AppImage: Python 3.10+ com `pip install -r requirements.txt`
  e depois `python nativo.py`.
- Para rodar os testes: `pip install -r requirements-testes.txt` e depois `python -m pytest`.
- Para montar o AppImage: primeiro `python3 empacotar/baixar_ferramentas.py`, que baixa as ferramentas em
  versões fixas para `build/ferramentas` e confere cada uma (com `--lista`, só mostra o que seria baixado).
  Depois, na pasta do projeto:

  ```bash
  F=build/ferramentas; XCB_UTIL_DIR=$F/xcb empacotar/montar-appimage.sh $F/cpython-*.tar.gz $F/appimagetool-x86_64.AppImage $F/runtime-x86_64 $F/rodas $F/xcb/libxcb-cursor.so.0
  ```

## Licenças

Qt e PySide6 (LGPL-3.0), fontes Figtree e Bricolage Grotesque (SIL OFL, em `fontes/`),
ícones Lucide (ISC, em `recursos/`) e openpyxl (MIT, em `vendor/`).
