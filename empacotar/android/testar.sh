#!/usr/bin/env bash
# Roda a bateria de testes dentro do Android (pacote feito com --testes). Uso: testar.sh ARQUIVO.apk PASTA_DO_RESULTADO
set -uo pipefail
APK=$1; SAIDA=$2; ID=io.github.m0rd3k4z.masterizandogamestestes; mkdir -p "$SAIDA"
adb() { "$ANDROID_HOME/platform-tools/adb" "$@"; }
adb root; sleep 3; adb wait-for-device
adb install --no-incremental -r "$APK" || exit 1
sleep 15      # depois de instalar, o Android ainda refaz a tela dos aplicativos
adb logcat -c
adb shell am start -W -n "$ID/org.kivy.android.PythonActivity"
for _ in $(seq 200); do adb shell cat /data/data/$ID/files/testes.txt 2>/dev/null | grep -q "^FIM" && break; sleep 3; done
adb shell cat /data/data/$ID/files/testes.txt | tee "$SAIDA/testes.txt" | tail -60
adb logcat -d > "$SAIDA/registro.txt"
grep -iE "python|AndroidRuntime|Fatal" "$SAIDA/registro.txt" | tail -25
grep -q "^FIM 0" "$SAIDA/testes.txt"
