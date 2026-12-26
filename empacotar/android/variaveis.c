// Num celular, a atividade (PythonActivity e QtLoader) já deixou estas variáveis prontas e nada aqui acontece. No celular virtual do
// computador, o pacote ARM roda por um tradutor que não as repassa: sem isto, ele cai antes de o Python começar.
static void variaveis_que_faltam(void) {
  if (getenv("ANDROID_ARGUMENT")) return;
  char pacote[128] = "", pasta[256], valor[600];
  FILE *f = fopen("/proc/self/cmdline", "r");
  if (f) { size_t n = fread(pacote, 1, sizeof(pacote) - 1, f); pacote[n] = 0; fclose(f); }
  snprintf(pasta, sizeof(pasta), "/data/user/0/%s/files", pacote);
  setenv("ANDROID_PRIVATE", pasta, 1);
  setenv("HOME", pasta, 1);
  snprintf(valor, sizeof(valor), "%s/app", pasta);
  setenv("ANDROID_ARGUMENT", valor, 1);
  setenv("ANDROID_APP_PATH", valor, 1);
  setenv("ANDROID_UNPACK", valor, 1);
  setenv("PYTHONHOME", valor, 1);
  snprintf(valor, sizeof(valor), "%s/app:%s/app/lib", pasta, pasta);
  setenv("PYTHONPATH", valor, 1);
  setenv("PYTHONOPTIMIZE", "2", 1);
  setenv("ANDROID_ENTRYPOINT", "main.py", 1);
  Dl_info eu;
  if (dladdr((void *)variaveis_que_faltam, &eu) && eu.dli_fname) {
    snprintf(valor, sizeof(valor), "%s", eu.dli_fname);
    char *bibliotecas = dirname(valor);
    setenv("QT_PLUGIN_PATH", bibliotecas, 1);
    setenv("QML_PLUGIN_PATH", bibliotecas, 1);
  }
}
