/* MasterizandoGames.exe: abre o aplicativo com o Python que vem na mesma pasta, sem janela preta de terminal.
   Equivale a "python -I app\nativo.py", mas aparece no Windows com o nome e o icone do Masterizando Games. */
#include <windows.h>
#include <shellapi.h>
#include <stdlib.h>
#include <wchar.h>

__declspec(dllimport) int Py_Main(int argc, wchar_t **argv);

static wchar_t programa[32768], roteiro[32768];

int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, LPWSTR c, int d)
{
    int recebidos = 0, total = 0;
    wchar_t **linha = CommandLineToArgvW(GetCommandLineW(), &recebidos);
    wchar_t **argumentos = calloc((size_t)recebidos + 4, sizeof(wchar_t *));
    DWORD tamanho = GetModuleFileNameW(NULL, programa, 32768);
    (void)a; (void)b; (void)c; (void)d;
    if (!argumentos || !tamanho || tamanho > 32000)
        return 1;
    wcscpy(roteiro, programa);
    wcscpy(wcsrchr(roteiro, L'\\') + 1, L"app\\nativo.py");
    argumentos[total++] = programa;
    argumentos[total++] = L"-I";
    argumentos[total++] = roteiro;
    for (int i = 1; linha && i < recebidos; i++)
        argumentos[total++] = linha[i];
    return Py_Main(total, argumentos);
}
