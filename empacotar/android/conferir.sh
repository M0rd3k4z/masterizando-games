#!/usr/bin/env bash
# Instala e usa o aplicativo no celular virtual que já está ligado. Uso: conferir.sh ARQUIVO.apk PASTA_DAS_FOTOS
set -uo pipefail
APK=$1; FOTOS=$2; ID=io.github.m0rd3k4z.masterizandogames; mkdir -p "$FOTOS"
DADOS=/data/data/$ID/files
adb() { "$ANDROID_HOME/platform-tools/adb" "$@"; }
adb root; sleep 3; adb wait-for-device
adb shell settings put global window_animation_scale 0
adb install -r "$APK" || exit 1
adb logcat -c
adb shell am start -W -n "$ID/org.kivy.android.PythonActivity"
for i in $(seq 40); do adb shell cat $DADOS/dados/backlog.log 2>/dev/null | grep -q "aberto (dados em" && break; sleep 3; done
echo "abriu depois de uns $((i * 3)) segundos"
sleep 6; adb exec-out screencap -p > "$FOTOS/abriu.png"
adb logcat -d > "$FOTOS/registro.txt"
adb shell ls -la $DADOS $DADOS/dados
adb shell cat $DADOS/dados/backlog.log | tee "$FOTOS/backlog.txt"
adb shell dumpsys package "$ID" | grep -A12 -i "permission"
grep -iE "python|AndroidRuntime|Fatal|qt " "$FOTOS/registro.txt" | tail -80
grep -q "aberto (dados em" "$FOTOS/backlog.txt"
