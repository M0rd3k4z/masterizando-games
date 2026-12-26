#!/usr/bin/env bash
# Instala e usa o aplicativo no celular virtual que já está ligado. Uso: conferir.sh ARQUIVO.apk PASTA_DAS_FOTOS
set -uo pipefail
APK=$1; FOTOS=$2; ID=io.github.m0rd3k4z.masterizandogames; mkdir -p "$FOTOS"
adb() { "$ANDROID_HOME/platform-tools/adb" "$@"; }
adb shell settings put global window_animation_scale 0
adb install -r "$APK" || exit 1
adb logcat -c
adb shell am start -W -n "$ID/org.kivy.android.PythonActivity"
for i in 10 30 60; do sleep 15; adb exec-out screencap -p > "$FOTOS/abriu-$i.png"; done
adb logcat -d > "$FOTOS/registro.txt"
adb shell run-as "$ID" ls -la files files/dados
adb shell run-as "$ID" cat files/dados/backlog.log | tee "$FOTOS/backlog.txt"
adb shell dumpsys package "$ID" | grep -A12 -i "permission"
grep -iE "python|AndroidRuntime|Fatal|qt " "$FOTOS/registro.txt" | tail -80
grep -q "aberto (dados em" "$FOTOS/backlog.txt"
