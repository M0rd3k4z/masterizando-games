#!/usr/bin/env bash
# Alinha e assina o pacote. Uso: assinar.sh ENTRADA.apk SAIDA.apk
# Com CHAVE_ANDROID (o arquivo da chave, em base64) e SENHA_CHAVE_ANDROID, usa a chave de verdade: só com ela o Android aceita uma
# versão nova por cima da antiga. Sem elas, cria uma chave descartável, que serve só para testar.
set -euo pipefail
FERRAMENTAS=$ANDROID_HOME/build-tools/35.0.0
TRABALHO=$(mktemp -d); trap 'rm -rf "$TRABALHO"' EXIT
if [ -n "${CHAVE_ANDROID:-}" ]; then
  base64 -d <<<"$CHAVE_ANDROID" > "$TRABALHO/chave.p12"; export SENHA=$SENHA_CHAVE_ANDROID; echo "Assinando com a chave do projeto"
else
  export SENHA=provisoria; echo "Assinando com uma chave descartável, só para testes"
  keytool -genkeypair -keystore "$TRABALHO/chave.p12" -storetype PKCS12 -storepass "$SENHA" -alias masterizando-games -keyalg RSA -keysize 2048 -validity 30 -dname "CN=Teste" 2>/dev/null
fi
"$FERRAMENTAS/zipalign" -P 16 -f 4 "$1" "$TRABALHO/alinhado.apk"
"$FERRAMENTAS/apksigner" sign --ks "$TRABALHO/chave.p12" --ks-type PKCS12 --ks-pass env:SENHA --ks-key-alias masterizando-games --out "$2" "$TRABALHO/alinhado.apk"
"$FERRAMENTAS/apksigner" verify --min-sdk-version 28 --print-certs "$2" | head -3
