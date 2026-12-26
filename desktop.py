"""Integração com o computador: pasta de dados, atalho no menu e abrir pastas.

Nada aqui usa a internet. No Linux segue as pastas padrão (XDG). No Windows quem cria os atalhos é o instalador;
no Flatpak (o aplicativo numa área isolada do sistema), é o próprio Flatpak.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = sys.platform.startswith("win")
ANDROID = sys.platform == "android"
MOBILE = ANDROID or os.environ.get("BACKLOG_CELULAR") == "1"      # a variável é só para os testes no computador
FLATPAK = os.environ.get("FLATPAK_ID", "") if Path("/.flatpak-info").exists() else ""      # o nome do aplicativo lá

# O aplicativo já se chamou Backlog Local. APP_ID e WM_CLASS ficam: são a pasta dos dados e o atalho que já existem.
APP_ID = "backlog-local"
APP_NAME = "Masterizando Games"
WM_CLASS = "BacklogLocal"
WINDOWS_APP_ID = "BacklogLocal.MasterizandoGames"        # o mesmo do atalho criado em empacotar/windows/instalador.iss


def default_data_dir() -> Path:
    if WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "BacklogLocal"
    if ANDROID:
        # a pasta particular do aplicativo. Fora de "app", que é trocada inteira a cada atualização
        return Path(os.environ["ANDROID_PRIVATE"]) / "dados"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "BacklogLocal"
    # No Flatpak, XDG_DATA_HOME é uma pasta só dele. O Masterizando Games usa a de sempre, a mesma do AppImage.
    base = os.environ.get("HOST_XDG_DATA_HOME" if FLATPAK else "XDG_DATA_HOME") or ""
    return (Path(base) if base.startswith("/") else Path.home() / ".local" / "share") / APP_ID


def data_would_vanish(data_dir, mounts=Path("/proc/self/mountinfo")) -> bool:
    """No Flatpak, sem a permissão de usar a pasta dos dados, ela existiria só na memória e sumiria ao fechar."""
    if not FLATPAK:
        return False
    best, kind = "", ""
    for line in mounts.read_text("utf-8").splitlines():
        left, _, right = line.partition(" - ")
        point = left.split(" ")[4].replace("\\040", " ").rstrip("/")
        if (f"{data_dir}/").startswith(f"{point}/") and len(point) >= len(best):
            best, kind = point, right.split(" ")[0]
    return kind == "tmpfs"


def appimage_path():
    """Caminho do arquivo .AppImage quando o app roda a partir dele."""
    if FLATPAK:
        return None
    path = os.environ.get("APPIMAGE")
    return Path(path) if path and Path(path).is_file() else None


def can_integrate() -> bool:
    return sys.platform.startswith("linux") and appimage_path() is not None


# --------------------------------------------------------------------------
# Atalho no menu de aplicativos (arquivo .desktop do usuário)
# --------------------------------------------------------------------------
def _xdg_data_home() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or ""
    return Path(base) if base.startswith("/") else Path.home() / ".local" / "share"


def desktop_file() -> Path:
    return _xdg_data_home() / "applications" / f"{APP_ID}.desktop"


def icon_file() -> Path:
    return _xdg_data_home() / "icons" / "hicolor" / "256x256" / "apps" / f"{APP_ID}.png"


def _quote_exec(path) -> str:
    """Aspas no formato da especificação .desktop (espaços, $, `, \\ e aspas)."""
    text = str(path)
    for char in ("\\", '"', "`", "$"):
        text = text.replace(char, "\\" + char)
    return f'"{text}"'


def menu_entry_installed() -> bool:
    return desktop_file().is_file() and f"X-{WM_CLASS}=1" in desktop_file().read_text("utf-8", "replace")


def install_menu_entry(icon_source: Path) -> Path:
    target = appimage_path()
    if target is None:
        raise RuntimeError("O atalho só pode ser criado quando o app é aberto pelo arquivo .AppImage.")
    icon = icon_file()
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(icon_source, icon)
    entry = desktop_file()
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text("\n".join([
        "[Desktop Entry]",
        "Type=Application",
        f"Name={APP_NAME}",
        "GenericName=Diário de jogos",
        "Comment=Seu diário de jogos, sem internet",
        f"Exec={_quote_exec(target)}",
        f"Icon={icon}",
        "Terminal=false",
        "Categories=Game;",
        "Keywords=jogos;backlog;zerados;games;",
        "StartupNotify=true",
        f"StartupWMClass={WM_CLASS}",
        f"X-{WM_CLASS}=1",
        "",
    ]), encoding="utf-8")
    entry.chmod(0o755)
    _refresh_menus(entry.parent)
    return entry


def remove_menu_entry() -> None:
    if menu_entry_installed():
        desktop_file().unlink(missing_ok=True)
        icon_file().unlink(missing_ok=True)
        _refresh_menus(desktop_file().parent)


def refresh_menu_entry(icon_source: Path) -> None:
    """Se o .AppImage mudou de lugar, ou o aplicativo mudou de nome ou de ícone, o atalho acompanha."""
    target = appimage_path()
    if target is None or not menu_entry_installed():
        return
    icon = icon_file()
    if not icon.is_file() or icon.read_bytes() != icon_source.read_bytes():
        icon.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(icon_source, icon)
    text = desktop_file().read_text("utf-8", "replace")
    wanted = {"Exec=": f"Exec={_quote_exec(target)}", "Name=": f"Name={APP_NAME}"}
    lines = [wanted.get(line[:5], line) for line in text.splitlines()]
    if lines != text.splitlines():
        desktop_file().write_text("\n".join(lines) + "\n", encoding="utf-8")
        _refresh_menus(desktop_file().parent)


def _refresh_menus(folder: Path) -> None:
    tool = shutil.which("update-desktop-database")
    if tool:
        subprocess.run([tool, str(folder)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=10, check=False)


# --------------------------------------------------------------------------
# Abrir coisas (janela do app, pasta de dados) e avisos sem terminal
# --------------------------------------------------------------------------
# O que o próprio app liga para si (no AppRun e no nativo.py) e que não deve valer para os programas que ele abre.
OWN_QT_VARS = {"QT_QUICK_CONTROLS_STYLE": "Basic", "QML_DISABLE_DISK_CACHE": "1", "QT_QPA_PLATFORM": "wayland;xcb"}


def clean_env() -> dict:
    """Ambiente para programas externos, sem as variáveis do AppImage, do Python embutido e do Qt deste app."""
    env = dict(os.environ)
    for name in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH", "LD_PRELOAD", "APPDIR", "APPIMAGE",
                 "ARGV0", "OWD", "BACKLOG_DATA_DIR", "BACKLOG_INSTANCE_ID", "BACKLOG_MODE",
                 "BACKLOG_ESCALA_CONFERIDA", "BACKLOG_ESCALA_REDUZIDA", "BACKLOG_RENDER"):
        env.pop(name, None)
    for name, value in OWN_QT_VARS.items():
        if env.get(name) == value:
            env.pop(name)
    # O tamanho da interface escolhido em Ajustes é só deste app: o gerenciador de arquivos não herda.
    own_scale = env.pop("BACKLOG_ESCALA", None)
    if own_scale and env.get("QT_SCALE_FACTOR") == own_scale:
        env.pop("QT_SCALE_FACTOR")
    return env


def awake_clock() -> float:
    """Segundos que só andam com o computador ligado: suspenso não conta, e mudar a hora do sistema não mexe nele.

    No Linux, time.monotonic já é assim. No Windows ele conta também o tempo suspenso.
    No Android é o contrário: a pessoa joga em outro aparelho com a tela do celular apagada, e esse tempo tem de contar.
    """
    if ANDROID:
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    if not WINDOWS:
        return time.monotonic()
    import ctypes
    ticks = ctypes.c_ulonglong()                 # em décimos de milionésimo de segundo
    ctypes.windll.kernel32.QueryUnbiasedInterruptTime(ctypes.byref(ticks))
    return ticks.value / 10_000_000


def user_key() -> str:
    """Distingue as pessoas que usam o mesmo computador ao mesmo tempo."""
    if hasattr(os, "getuid"):
        return str(os.getuid())
    import hashlib
    return hashlib.sha256(str(Path.home()).lower().encode()).hexdigest()[:12]


class DataLock:
    """Só um Masterizando Games por vez em cada pasta de dados.

    Quem segura a trava é o sistema, e não o conteúdo do arquivo: ela vale também entre o Masterizando Games comum e o do
    Flatpak (que não enxergam os processos um do outro) e some sozinha se o aplicativo cair. As versões até a 1.2
    seguram este mesmo arquivo enquanto estão abertas, então também são percebidas.
    """

    def __init__(self, path):
        self.path, self._file = Path(path), None

    def acquire(self) -> bool:
        """False quando outro Masterizando Games está usando os dados. Num disco que não sabe travar, segue sem a trava."""
        for _ in range(5):
            try:
                file = open(self.path, "ab")
            except PermissionError:
                return not WINDOWS   # até a 1.2, o arquivo ficava preso no Windows. No Linux, a pasta não deixa gravar:
            except OSError:          # quem abre os dados logo depois explica o problema na tela
                return True
            try:
                if WINDOWS:
                    import msvcrt
                    file.seek(0)
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except (BlockingIOError, PermissionError):
                file.close()
                return False
            except OSError:
                pass
            if self._same_file(file):
                self._file = file
                return True
            file.close()             # quem estava saindo apagou o arquivo neste instante: tenta com o novo
        return False

    def _same_file(self, file) -> bool:
        try:
            return os.path.samestat(os.fstat(file.fileno()), os.stat(self.path))
        except FileNotFoundError:
            return False

    def release(self) -> None:
        if self._file is None:
            return
        file, self._file = self._file, None
        if WINDOWS:
            file.close()             # o Windows não apaga um arquivo aberto
        try:
            self.path.unlink()
        except OSError:
            pass
        file.close()


def socket_names(data_dir) -> list:
    """Onde o Masterizando Games aberto escuta quem é aberto depois dele.

    O primeiro é o de todas as versões. O segundo fica junto dos dados, para o Masterizando Games comum e o do Flatpak se
    acharem: cada um tem a sua pasta temporária.
    """
    names = [f"{APP_ID}-{user_key()}"]
    beside = str(Path(data_dir) / ".janela.soquete")
    if not WINDOWS and len(os.fsencode(beside)) < 108:       # o Linux não aceita endereços maiores que isso
        names.append(beside)
    return names


def prepare_windows() -> None:
    """A barra de tarefas junta a janela com o atalho do Masterizando Games e usa o ícone dele."""
    if WINDOWS:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(WINDOWS_APP_ID))


def let_other_window_come_forward() -> None:
    """O Windows só deixa a janela já aberta vir para a frente se quem foi aberto agora permitir."""
    if WINDOWS:
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)


def reopen() -> None:
    """Fecha este processo e abre o aplicativo de novo, com o ambiente atual. Só volta se não conseguir."""
    if not WINDOWS:
        os.execv(sys.executable, list(getattr(sys, "orig_argv", None) or [sys.executable, *sys.argv]))
    # No Windows o execv não trata espaços no caminho. O MasterizandoGames.exe já sabe qual é o seu programa.
    own = Path(sys.executable).stem.lower() == APP_NAME.replace(" ", "").lower()
    subprocess.Popen([sys.executable, *(sys.argv[1:] if own else sys.orig_argv[1:])])
    os._exit(0)


# --------------------------------------------------------------------------
# Tamanho da interface (Ajustes › Personalizar): só vale se a janela mínima couber na tela
# --------------------------------------------------------------------------
MIN_WINDOW = (980, 620)                     # o mesmo mínimo da janela em qml/Main.qml
TITLE_BAR = 40                              # folga para a moldura da janela
UI_SCALES = ("1.5", "1.25", "1.1", "1")     # do maior para o menor


def scale_fits(screens, option) -> bool:
    """A janela mínima cabe em alguma tela com a interface nesse tamanho?

    screens: [(largura, altura)] da área livre de cada tela, medida com a interface em 100%.
    """
    factor = float(option)
    return any(w / factor >= MIN_WINDOW[0] and h / factor >= MIN_WINDOW[1] + TITLE_BAR for w, h in screens)


def best_scale(screens, wanted) -> str:
    """O tamanho pedido, ou o maior abaixo dele que cabe na tela. Sem telas para medir, fica o pedido."""
    wanted = wanted if wanted in UI_SCALES else "1"
    if not screens:
        return wanted
    for option in UI_SCALES:
        if float(option) <= float(wanted) and scale_fits(screens, option):
            return option
    return "1"


def _spawn(cmd, **kwargs):
    return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=clean_env(), start_new_session=True, **kwargs)


def open_path(path) -> bool:
    """Abre uma pasta no gerenciador de arquivos."""
    path = str(path)
    try:
        if WINDOWS:
            os.startfile(path)  # noqa: S606 - só pastas do próprio app
        elif sys.platform == "darwin":
            _spawn(["open", path])
        else:
            opener = shutil.which("xdg-open") or shutil.which("gio")
            if not opener:
                return False
            _spawn([opener, path] if opener.endswith("xdg-open") else [opener, "open", path])
        return True
    except OSError:
        return False


def show_error(title: str, message: str) -> None:
    """Mostra um aviso na tela (o app não tem terminal)."""
    if WINDOWS:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, title, 0x10 | 0x10000)      # ícone de erro, na frente das outras
        return
    print(f"{title}: {message}", file=sys.stderr)
    for cmd in (["zenity", "--error", "--no-wrap", f"--title={title}", f"--text={message}"],
                ["kdialog", "--title", title, "--error", message],
                ["notify-send", "-u", "critical", "-a", APP_NAME, title, message],
                ["xmessage", "-center", f"{title}\n\n{message}"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, env=clean_env(), timeout=600, check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except (OSError, subprocess.SubprocessError):
                continue
