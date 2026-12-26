#!/usr/bin/env bash
# Liga um celular virtual e espera ele ficar pronto. Uso: ligar_celular.sh VERSAO_DA_API IMAGEM [MODO_DE_DESENHO]
set -euo pipefail
export ANDROID_AVD_HOME=${ANDROID_AVD_HOME:-$HOME/.android/avd}; mkdir -p "$ANDROID_AVD_HOME"      # as duas ferramentas têm de olhar a mesma pasta
REGISTRO=${RUNNER_TEMP:-/tmp}/celular.txt; trap 's=$?; [ $s = 0 ] || tail -40 "$REGISTRO"' EXIT
SDK=$ANDROID_HOME; F=$SDK/cmdline-tools/latest/bin; IMAGEM="system-images;android-$1;$2;x86_64"
"$F/sdkmanager" emulator platform-tools "$IMAGEM" >"$REGISTRO"
echo no | "$F/avdmanager" create avd --force -n celular -k "$IMAGEM" -d pixel_5 >/dev/null
nohup "$SDK/emulator/emulator" -avd celular -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics -gpu "${3:-swiftshader_indirect}" -memory 3072 >"$REGISTRO" 2>&1 &
timeout 240 "$SDK/platform-tools/adb" wait-for-device
for _ in $(seq 140); do
  [ "$("$SDK/platform-tools/adb" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
  sleep 3
done
"$SDK/platform-tools/adb" shell 'getprop ro.build.version.release; getprop ro.product.cpu.abilist'
