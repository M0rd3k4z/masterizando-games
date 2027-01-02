# Masterizando Games: regras para trabalhar neste projeto

App pessoal de Linux, Windows e Android para acervo de jogos. No computador: Python 3.13, PySide6 6.8.2.1, Qt Quick/QML, SQLite e openpyxl (em `vendor/`). No Android: Kotlin e Jetpack Compose.

## Como falar com a pessoa
- Ela não é programadora: português do Brasil simples, explicando cada termo técnico no primeiro uso.
- Uma etapa por vez. No fim: o que mudou, como testar, qual é a próxima. Depois, esperar o "ok".
- Quando ela precisar fazer algo, dar o passo a passo.
- Dizer o que foi testado e o que não foi. Se um documento e o código discordarem, vale o código; avisar.

## Regras que não podem ser quebradas
1. Nunca usar os dados reais (`~/.local/share/backlog-local` e `~/.local/share/estante-local`). Só dados inventados ou uma cópia, com `BACKLOG_DATA_DIR` apontando para outra pasta.
2. Nunca enviar ao GitHub bancos, cópias `.zip`, capas, planilhas, vídeos ou registros da pessoa. Apagar depois não resolve.
3. Não expor o e-mail dela: nos commits, só o endereço `noreply` do GitHub.
4. O repositório `masterizando-games` é público (decisão dela, na 1.5), com a licença GPL-3.0: tudo o que for enviado qualquer pessoa vê, inclusive o histórico, os pedidos de junção e as issues.
5. Cópia e restauração em `.zip` não podem ser removidas, e cópias antigas precisam continuar abrindo.
6. O app é 100% sem internet.
7. App nativo, sem navegador embutido, distribuído como AppImage no Linux, como instalador no Windows e como APK no Android.
8. Interface toda em pt-BR.
9. Não trocar `servico.VERSION` ("2.1") nem `store.SCHEMA_VERSION` (7) sem falar com ela.
10. Não apagar arquivos nem reescrever o histórico do Git sem autorização.

## Onde fica cada coisa
- `servico.py` abre os dados e junta as regras; cada assunto é um arquivo em `regras/` (uma classe por arquivo, todas somadas em `Servico`). O que mais de um assunto usa fica em `regras/comum.py`, inclusive `VERSION`.
- O app já se chamou Backlog Local (até a 7.1) e Zerei (da 1.0 à 1.4). O repositório antigo, `zerei`, continua privado: não abrir nem trazer nada de lá sem conferir. "Zerei" nos botões é o verbo e fica. A pasta `backlog-local`, o `backlog.db`, as variáveis `BACKLOG_*` e o identificador do atalho mantêm o nome antigo de propósito: trocar faria o app não achar os dados.
- Pasta nova com código do app precisa entrar na cópia de `empacotar/montar-appimage.sh` e de `empacotar/windows/montar.py`.
- Só uma janela por vez em cada pasta de dados: quem garante é `desktop.DataLock`, que vale também com o Flatpak das versões 1.3 a 1.5, que alguém ainda pode ter. Nunca abrir mesmo com a trava ocupada.
- O Flatpak existiu da 1.3 à 1.5 e saiu na 1.6, por decisão dela. Está no histórico do Git.
- O que muda no Windows fica em `desktop.py` (`desktop.WINDOWS`). O `AppId` de `empacotar/windows/instalador.iss` não pode mudar: a versão nova deixaria de substituir a antiga.
- O Android é outro aplicativo, em Kotlin e Compose, na pasta `android/` (na 1.6 era o mesmo código em Qt, e travava). As regras existem duas vezes, em `regras/` e em `android/nucleo`: mudou uma, mudar a outra; `android/ferramentas/prova.py` compara as duas. Depois de mexer nas listas ou em `VERSION`, rodar `android/ferramentas/gerar_listas.py`. Os dados e as cópias `.zip` têm de continuar no mesmo formato nos dois.
- No Android, o nome do pacote (`io.github.m0rd3k4z.masterizandogames`) e a chave de assinatura não podem mudar: a versão nova não instalaria por cima, e desinstalar apaga os jogos da pessoa. Nenhuma permissão, nem a de internet (regra 6).
- A chave do Android fica fora do projeto, no computador dela (`~/.local/share/masterizando-games-chave`), e nos segredos do GitHub (`CHAVE_ANDROID` e `SENHA_CHAVE_ANDROID`). O `android.yml` só a usa na `main`; nos outros ramos, assina com uma descartável. Nunca mostrar, copiar para o projeto nem criar outra.
- Juntar pull request: no computador (`git merge --no-ff`) com o `noreply`. A junção pelo GitHub grava o e-mail da conta.

## Visual (um só, desde a 2.0)
- Fundo preto, texto creme, letra Adwaita Sans. O coral é só para o que está acontecendo agora. Nunca uma versão clara. A Retrô e a Futurista saíram por decisão dela.
- Nenhum desenho é só enfeite: toda linha mostra um dado e diz qual é, e nunca passa atrás de texto.
- Tela de dados conta uma história: uma frase com a conclusão e o gráfico que a sustenta, com o que a frase diz aceso e o resto apagado. As frases saem de `regras/historia.py`.
- Cada ano fica com o que é dele (`regras/linhas.py`, `abrir_o_ano`). Os recordes das Estatísticas Perpétuas não dependem do ano.

## Parece erro, mas não é
- A nota vai de 1 a 10, 11 é "Jogo da vida" e 0 significa "sem nota".
- A situação interna `backlog` aparece como "Na fila", e `endless`, como "Infinito".
- Os jogos infinitos não entram em conta nenhuma dos outros: `Servico._everything` (e `Tudo.comFim`, no Android) já vem sem eles, e os números deles saem de `regras/infinitos.py`. Ficam em aberto de um ano para o outro; só a pessoa finaliza (aí ganham `finished_on`).
- A jogatina com `sessions.post = 1` é pós-zeramento: conta nas horas do ano, mas não está somada em `playtime_seconds`, que é o tempo para zerar.

## Testes
```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install pytest==9.2.0
.venv/bin/python -m pytest
```
- Isso usa o PySide6 do sistema. No GitHub, os testes rodam com as versões oficiais (`requirements-testes.txt`).
- `testes/conftest.py` cria uma casa falsa e barra as pastas reais e a internet. Não contornar.
- `@bug(n)` marca um defeito conhecido (issue n): o teste falha hoje e isso é esperado. Ao corrigir, o teste passa, a suíte acusa e a marca deve ser retirada na mesma mudança.

## Correções
- Um problema por ramo e por pull request; primeiro o teste que mostra o erro, depois a correção.
- No pull request: o que mudou, por quê, como testar e qual é o risco. Atualizar `NOVIDADES.md` junto.
- `main` deve sempre funcionar.
