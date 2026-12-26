#!/usr/bin/env bash
# Roda o Gradle na pasta do Android, numa versão fixa e conferida. Uso: gradle.sh TAREFAS...
set -euo pipefail
V=8.14.3; SOMA=bd71102213493060956ec229d946beee57158dbd89d0e62b91bca0fa2c5f3531
CASA=${RUNNER_TEMP:-$HOME/.cache/masterizando-games}/gradle; mkdir -p "$CASA"
if [ ! -x "$CASA/gradle-$V/bin/gradle" ]; then
  curl -sSfL --retry 3 -o "$CASA/gradle.zip" "https://services.gradle.org/distributions/gradle-$V-bin.zip"
  echo "$SOMA  $CASA/gradle.zip" | sha256sum -c >/dev/null
  unzip -q "$CASA/gradle.zip" -d "$CASA"
fi
export JAVA_HOME=${JAVA_HOME_17_X64:-${JAVA_HOME:-}}
cd "$(dirname "$0")/.."
exec "$CASA/gradle-$V/bin/gradle" --no-daemon "$@"
