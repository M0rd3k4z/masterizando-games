#!/usr/bin/env python3
"""Monta o aplicativo para Android (arquivo .apk). Roda no computador do GitHub (.github/workflows/android.yml).

Uso: python empacotar/android/montar.py ARQUITETURA PASTA_DA_OBRA SAIDA.apk [--testes]
     ARQUITETURA: aarch64 (celulares) ou x86_64 (celular virtual do computador)
     --testes: em vez do aplicativo, um pacote separado que roda a bateria de testes dentro do Android
O pacote sai sem assinatura. Quem assina é o assinar.sh.

O caminho é o oficial do Qt: o pyside6-android-deploy prepara as peças e o buildozer (com o python-for-android) junta
tudo. Aqui ficam só as nossas escolhas: o que entra, o nome, as permissões (nenhuma) e os consertos na atividade.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
QT = "6.12.1"
PACOTE = "io.github.m0rd3k4z", "masterizandogames"      # não pode mudar: viraria outro aplicativo
P4A = "https://github.com/kivy/python-for-android", "58d21141f17c889bf8585f5665921d72028f8831"      # 2026.05.09, o mesmo do Qt
ARQUIVOS = ("*.py", "LICENSE", "qml", "recursos", "fontes", "regras", "vendor")
RODAS = {      # o SHA-256 publicado ao lado de cada arquivo em download.qt.io
    ("pyside6", "aarch64"): "c6bc0410f327d26508e5ed906ae73b5d0bd665824237a79e7e83eff9da20dae5",
    ("shiboken6", "aarch64"): "4ebb902c62b73b24785f250b307130061b33af685c461a9c087f170af1c29fce",
    ("pyside6", "x86_64"): "2cb2d808a7c9de5dfe265b569201734ae2ecb7da247f68fb502ef37da7a3daa1",
    ("shiboken6", "x86_64"): "203c7cddf05cf5fbd6605140269b159a9344c0e6a178fa0b95fcb8c4247bfc77",
}


def rodar(*comando, **opcoes):
    print("+", *comando, flush=True)
    subprocess.run([str(c) for c in comando], check=True, **opcoes)


def trocar(arquivo, antigo, novo):
    """Troca um trecho que tem de existir uma vez só: se a peça mudar, a montagem para em vez de sair errada."""
    texto = arquivo.read_text("utf-8")
    if texto.count(antigo) != 1:
        raise SystemExit(f"{arquivo}: esperava uma vez {antigo!r}")
    arquivo.write_text(texto.replace(antigo, novo), "utf-8")


def baixar_roda(peca, arquitetura, pasta) -> Path:
    nome = f"{peca}-{QT}-{QT}-cp310-abi3-android_{arquitetura}.whl"
    destino = pasta / nome
    if not destino.is_file():
        urllib.request.urlretrieve(f"https://download.qt.io/official_releases/QtForPython/{peca}/{nome}", destino)
    soma = hashlib.sha256(destino.read_bytes()).hexdigest()
    if soma != RODAS.get((peca, arquitetura)):
        destino.unlink()
        raise SystemExit(f"{nome} veio diferente do esperado: {soma}")
    return destino


# O que fica do Qt. As bibliotecas (pasta lib) são as que essas peças pedem, calculadas em enxugar().
LIGACOES = {"QtCore", "QtGui", "QtWidgets", "QtQml", "QtQuick", "QtSvg", "QtNetwork", "QtOpenGL"}
PLUGINS = {"platforms": {"qtforandroid"}, "imageformats": {"qgif", "qjpeg", "qwebp"}}
TELAS = ("QtQml", "QtQuick/Controls/Basic", "QtQuick/Controls/impl", "QtQuick/Templates", "QtQuick/Layouts", "QtQuick/Window")
FORA = ("QtQml/XmlListModel", "QtQml/StateMachine", "QtQml/DesignSupport", "QtQuick/Controls/Basic/designer")


def fica(caminho, testes) -> bool:
    """O arquivo da roda do PySide6 vai para o aplicativo? As bibliotecas são decididas depois."""
    partes = caminho.split("/")
    if partes[0] != "PySide6" or len(partes) == 2:
        nome = partes[-1].split(".")[0]
        return not caminho.endswith(".pyi") and not (caminho.endswith(".abi3.so") and nome.startswith("Qt")
                                                     and nome not in LIGACOES | ({"QtTest"} if testes else set()))
    if partes[1] != "Qt":
        return partes[1] in ("jar", "support")
    if partes[2] == "lib":
        return caminho.endswith(".xml")
    if partes[2] == "plugins":
        return any(f"_{nome}_" in partes[-1] for nome in PLUGINS.get(partes[3], ()))
    if partes[2] == "qml":
        pasta = "/".join(partes[3:-1])
        return pasta in ("QtQuick", "QtQuick/Controls") or (any(f"{pasta}/".startswith(f"{tela}/") for tela in TELAS)
                                                            and not any(f"{pasta}/".startswith(f"{tela}/") for tela in FORA))
    if partes[2] == "translations":
        return partes[-1] == "qtbase_pt_BR.qm"
    return partes[2] == "jar"


def enxugar(roda, pasta, ndk, testes) -> Path:
    """Uma cópia da roda do PySide6 só com o que o aplicativo usa: o Qt inteiro deixaria o pacote umas dez vezes maior."""
    leitor = next(Path(ndk).glob("toolchains/llvm/prebuilt/*/bin/llvm-readelf"))
    nova = pasta / roda.name
    with tempfile.TemporaryDirectory(dir=pasta) as provisoria, zipfile.ZipFile(roda) as origem:
        raiz = Path(provisoria)
        origem.extractall(raiz)
        nomes = [n for n in origem.namelist() if not n.endswith("/")]
        ficam = {n for n in nomes if fica(n, testes)}
        libs = {n.rpartition("/")[2]: n for n in nomes if n.startswith("PySide6/Qt/lib/") and n.endswith(".so")}
        fila = [n for n in ficam if n.endswith(".so")]
        while fila:
            saida = subprocess.run([str(leitor), "-d", str(raiz / fila.pop())], capture_output=True, text=True, check=True).stdout
            for pedida in re.findall(r"\(NEEDED\).*\[(.+?)\]", saida):
                if pedida in libs and libs[pedida] not in ficam:
                    ficam.add(libs[pedida])
                    fila.append(libs[pedida])
        with zipfile.ZipFile(nova, "w", zipfile.ZIP_STORED) as destino:
            for n in sorted(ficam):
                destino.write(raiz / n, n)
    print("Bibliotecas do Qt que ficam:", ", ".join(sorted(n for n in libs if libs[n] in ficam)))
    print(f"Roda do Qt: {roda.stat().st_size >> 20} MB comprimida, {nova.stat().st_size >> 20} MB só com o que se usa")
    return nova


def versao() -> str:
    return re.search(r'^VERSION = "([\d.]+)"', (RAIZ / "regras" / "comum.py").read_text("utf-8"), re.M).group(1)


def numero(texto) -> int:
    """1.6 -> 10600, 1.6.1 -> 10601: o Android só atualiza para um número maior."""
    a, b, c = (texto.split(".") + ["0", "0"])[:3]
    return int(a) * 10000 + int(b) * 100 + int(c)


def copiar_app(destino, testes):
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    for molde in ARQUIVOS:
        for origem in RAIZ.glob(molde):
            if origem.is_dir():
                shutil.copytree(origem, destino / origem.name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(origem, destino)
    shutil.copy2(AQUI / "principal.py", destino / "main.py")
    for camada in ("fundo", "letras"):
        shutil.copy2(AQUI / f"icone-{camada}.png", destino.parent)
    if testes:
        shutil.copytree(RAIZ / "testes", destino / "testes", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(RAIZ / "pytest.ini", destino)
        rodar(sys.executable, "-m", "pip", "install", "-q", "--target", destino / "vendor", "--no-compile", "pytest==9.2.0")


def preparar_p4a(pasta, testes):
    if not (pasta / ".git").is_dir():
        rodar("git", "init", "-q", pasta)
        rodar("git", "-C", pasta, "fetch", "-q", "--depth=1", P4A[0], P4A[1])
    rodar("git", "-C", pasta, "checkout", "-qf", P4A[1])
    qt = pasta / "pythonforandroid" / "bootstraps" / "qt" / "build"
    atividade = qt / "src/main/java/org/kivy/android/PythonActivity.java"
    # sem isto, qualquer tecla (até a do volume) mostra um aviso em inglês e é engolida
    texto = atividade.read_text("utf-8")
    inicio, fim = texto.index("    long lastBackClick"), texto.index("    // ----", texto.index("    long lastBackClick"))
    atividade.write_text(texto[:inicio] + texto[fim:], "utf-8")
    # o que a pessoa escolhe na janela de arquivos do Android tem de chegar ao Qt
    trocar(atividade, "        if (this.activityResultListeners == null) return;\n        this.onResume();",
           "        super.onActivityResult(requestCode, resultCode, intent);\n        if (this.activityResultListeners == null) return;\n        this.onResume();")
    trocar(atividade, "        if (this.newIntentListeners == null) return;\n        this.onResume();",
           "        super.onNewIntent(intent);\n        if (this.newIntentListeners == null) return;\n        this.onResume();")
    # quando o Android só vai redesenhar a tela (mudou o papel de parede, por exemplo), o aplicativo não pode ser encerrado
    trocar(atividade, '        Log.i("Destroy", "end of app");\n        super.onDestroy();\n',
           '        boolean volta = isChangingConfigurations();\n        super.onDestroy();\n        if (volta) return;\n')
    (qt / "src/main/res/mipmap-anydpi-v26").mkdir(exist_ok=True)        # o molde do Qt não tem a pasta do ícone recortável
    (qt / "src/main/res/mipmap-anydpi-v26/.gitkeep").touch()
    if testes:
        trocar(atividade, '"PYTHONOPTIMIZE", "2"', '"PYTHONOPTIMIZE", "0"')        # senão o Python pula as verificações
    # As ligações do Python (QtCore.abi3.so...) já vão na pasta do Python, que é de onde ele as carrega. A segunda cópia, na pasta de
    # bibliotecas, não tem o nome começado por "lib": o Android 10 não a instala, e o aplicativo não abria.
    trocar(qt / "templates/libs.tmpl.xml", "        <item>{{ arch }};Qt{{ qt_lib }}.abi3.so</item>\n", "")
    # O tradutor de ARM dos computadores não repassa ao Python as variáveis que a atividade define; num celular isto não muda nada.
    inicio_c = pasta / "pythonforandroid/bootstraps/common/build/jni/application/src/start.c"
    trocar(inicio_c, "int main(int argc, char *argv[]) {", (AQUI / "variaveis.c").read_text("utf-8") + "\nint main(int argc, char *argv[]) {\n  variaveis_que_faltam();")
    # as peças do Java vêm primeiro da cópia do Google: o endereço principal às vezes recusa os computadores do GitHub
    gradle = pasta / "pythonforandroid/bootstraps/common/build/templates/build.tmpl.gradle"
    texto = gradle.read_text("utf-8")
    if texto.count("mavenCentral()") != 2:
        raise SystemExit(f"{gradle}: esperava dois mavenCentral()")
    gradle.write_text(texto.replace("mavenCentral()", 'maven { url "https://maven-central.storage-download.googleapis.com/maven2/" }\n        mavenCentral()'), "utf-8")
    # a tela já nasce escura, da cor do aplicativo, e as janelas do próprio Android combinam
    trocar(qt / "templates/strings.tmpl.xml", '<style name="KivySupportCutout">\n',
           '<style name="KivySupportCutout" parent="android:Theme.Material.NoActionBar">\n'
           '        <item name="android:windowBackground">#1a1024</item>\n')


def libcpp_nova(sdk, arquitetura) -> Path:
    """A biblioteca de C++ que o PySide6 pede. A do NDK 28c, que o p4a usa, é velha para ele: falta __hash_memory."""
    achadas = Path(sdk).glob(f"ndk/*/toolchains/llvm/prebuilt/*/sysroot/usr/lib/{arquitetura}-linux-android/libc++_shared.so")
    for lib in sorted(achadas, key=lambda p: [int(n) for n in re.findall(r"\d+", p.relative_to(sdk).parts[1])]):
        if b"__hash_memory" in lib.read_bytes():
            print("Biblioteca de C++:", lib.relative_to(sdk))
            return lib
    raise SystemExit("Nenhum NDK deste computador tem a biblioteca de C++ que o PySide6 pede.")


def ajustar(spec, valores):
    """Escreve cada opção na seção [app] do buildozer.spec. Com None, tira a opção."""
    linhas = [l for l in spec.read_text("utf-8").splitlines() if l.split("=")[0].strip() not in valores]
    onde = linhas.index("[app]") + 1
    linhas[onde:onde] = [f"{nome} = {valor}" for nome, valor in valores.items() if valor is not None]
    spec.write_text("\n".join(linhas) + "\n", "utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("arquitetura", choices=("aarch64", "x86_64"))
    p.add_argument("obra", type=Path)
    p.add_argument("saida", type=Path)
    p.add_argument("--testes", action="store_true")
    op = p.parse_args()
    obra = op.obra.resolve()
    app, rodas, p4a = obra / "app", obra / "rodas", obra / "p4a"
    rodas.mkdir(parents=True, exist_ok=True)
    copiar_app(app, op.testes)
    preparar_p4a(p4a, op.testes)
    nome = PACOTE[1] + ("testes" if op.testes else "")
    os.environ["PATH"] = f"{Path(sys.executable).parent}:{os.environ['PATH']}"      # as peças chamam umas às outras pelo nome
    os.environ["VIRTUAL_ENV"] = str(Path(sys.executable).parents[1])                 # e instalam o que falta aqui, não na conta
    ndk, sdk = os.environ["NDK_28C"], os.environ["ANDROID_HOME"]
    rodar(Path(sys.executable).with_name("pyside6-android-deploy"), "--init", "--keep-deployment-files", "--force", "--verbose",
          "--name", nome, "--wheel-pyside", enxugar(baixar_roda("pyside6", op.arquitetura, rodas), obra, ndk, op.testes),
          "--wheel-shiboken", baixar_roda("shiboken6", op.arquitetura, rodas), "--ndk-path", ndk, "--sdk-path", sdk,
          "--extra-ignore-dirs", "vendor,testes", cwd=app)
    receita = app / "deployment/recipes/PySide6/__init__.py"
    receita.write_text(re.sub(r'shutil\.copyfile\(lib_dir\.parent\.parent / f"Qt\w+\.abi3\.so",\s+Path\(self\.ctx\.get_libs_dir\(arch\.arch\)\) / "Qt\w+\.abi3\.so"\)', "",
                              receita.read_text("utf-8")), "utf-8")
    # O Android só acha as peças que leem JPG, WebP e GIF na pasta de bibliotecas. Sem isto, essas capas não aparecem.
    copia_das_libs = "        shutil.copytree(lib_dir, self.ctx.get_libs_dir(arch.arch), dirs_exist_ok=True)\n"
    trocar(receita, copia_das_libs, copia_das_libs +
           '        for peca in (lib_dir.parent / "plugins").rglob("*.so"):\n'
           '            shutil.copyfile(peca, Path(self.ctx.get_libs_dir(arch.arch)) / peca.name)\n')
    print(receita.read_text("utf-8")[1800:])
    trocar(receita,
           'libcpp_path = f"{self.ctx.ndk.sysroot_lib_dir}/{arch.command_prefix}/libc++_shared.so"',
           f'libcpp_path = "{libcpp_nova(sdk, op.arquitetura)}"')
    spec = app / "buildozer.spec"
    ajustar(spec, {
        "title": "Testes do MG" if op.testes else "Masterizando Games", "package.name": nome, "package.domain": PACOTE[0],
        "version": versao(), "android.numeric_version": numero(versao()),
        "source.include_exts": None,                        # entram todos os tipos de arquivo
        "source.exclude_exts": "spec",
        "android.minapi": 29, "android.ndk_api": 29,        # Android 10: o PySide6 de hoje não carrega nos anteriores
        "android.permissions": "",                          # sem a de internet, o próprio Android bloqueia a rede
        "android.allow_backup": "False",                    # senão os dados iriam para a conta do Google
        "icon.filename": "%(source.dir)s/recursos/icon-256.png",
        "icon.adaptive_foreground.filename": obra / "icone-letras.png", "icon.adaptive_background.filename": obra / "icone-fundo.png",
        "orientation": "portrait, landscape, portrait-reverse, landscape-reverse",
        "p4a.source_dir": p4a, "android.accept_sdk_license": "False", "android.skip_update": "True",
        "android.debug_artifact": "apk", "android.release_artifact": "apk",
    })
    print(spec.read_text("utf-8")[:3500])
    # O Python e as bibliotecas dele levam minutos para compilar e não mudam: ficam guardados entre uma montagem e outra.
    compilado = app / ".buildozer/android/platform" / f"build-{'arm64-v8a' if op.arquitetura == 'aarch64' else 'x86_64'}"
    partes = [("packages", compilado / "packages"), ("other_builds", compilado / "build/other_builds")]
    for nome_parte, lugar in partes:
        if (obra / "compilado" / nome_parte).is_dir():
            shutil.copytree(obra / "compilado" / nome_parte, lugar, symlinks=True)
    try:
        for tentativa in (1, 2, 3):                # a internet pode falhar no meio; o que já foi compilado não se perde
            try:
                rodar(sys.executable, "-m", "buildozer", "-v", "android", "release", cwd=app)
                break
            except subprocess.CalledProcessError:
                if tentativa == 3:
                    raise
                print(f"A montagem parou. Tentando de novo em 45 segundos ({tentativa + 1} de 3)", flush=True)
                time.sleep(45)
    finally:
        inteiro = any((compilado / "build/other_builds").glob("python3/**/libpython3.*.so"))
        for nome_parte, lugar in partes:
            if inteiro and lugar.is_dir() and not (obra / "compilado" / nome_parte).exists():
                shutil.copytree(lugar, obra / "compilado" / nome_parte, symlinks=True)
    prontos = [a for a in app.rglob("*.apk") if ".buildozer" not in a.parts]
    print(prontos)
    with zipfile.ZipFile(prontos[0]) as pacote:
        dentro = " ".join(pacote.namelist())
    if faltam := [f for f in PLUGINS["imageformats"] if f"libplugins_imageformats_{f}_" not in dentro]:
        raise SystemExit(f"O pacote saiu sem as peças de imagem {faltam}: as capas não apareceriam.")
    op.saida.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(prontos[0], op.saida)


if __name__ == "__main__":
    main()
