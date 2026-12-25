#!/usr/bin/env python3
"""Baixa as ferramentas que montam o AppImage, sempre nas mesmas versões, e confere cada arquivo.

Uso:
    python3 empacotar/baixar_ferramentas.py --lista     só mostra a lista, sem usar a internet
    python3 empacotar/baixar_ferramentas.py [PASTA]     baixa (padrão: build/ferramentas, fora do Git)

Só entra na pasta o arquivo com o tamanho e o SHA-256 escritos aqui (o SHA-256 é uma "impressão digital":
muda se um único byte mudar). O que já está certo na pasta não é baixado de novo. Nada é executado.
O aplicativo em si nunca usa a internet: este roteiro é só para quem monta.

Para trocar uma versão: mude a linha inteira (nome, endereço, tamanho e SHA-256), com os dados da página oficial.
"""
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path
from typing import NamedTuple

PADRAO = Path(__file__).resolve().parent.parent / "build" / "ferramentas"
GITHUB = "https://github.com"
PYPI = "https://files.pythonhosted.org/packages"
UBUNTU = "https://launchpad.net/ubuntu/+archive/primary/+files"


class Erro(Exception):
    """Problema já explicado em português."""


class Ferramenta(NamedTuple):
    caminho: str        # onde fica, dentro da pasta
    para_que: str
    url: str
    tamanho: int
    sha256: str
    biblioteca: str = ""        # só nos pacotes .deb: a biblioteca que sai de dentro deles

    @property
    def nome(self):
        return self.caminho.rpartition("/")[2]


PYTHON = "cpython-3.13.18+20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
APPIMAGETOOL = "appimagetool-x86_64.AppImage"
RUNTIME = "runtime-x86_64"
QT = "PySide6_Essentials-6.8.2.1-cp39-abi3-manylinux_2_28_x86_64.whl"
SHIBOKEN = "shiboken6-6.8.2.1-cp39-abi3-manylinux_2_28_x86_64.whl"


def _pacote(nome, tamanho, sha256, biblioteca):
    """Pacote do Ubuntu 22.04. As versões mais novas exigem sistemas mais novos."""
    return Ferramenta(f"pacotes/{nome}", f"biblioteca de janelas {biblioteca}", f"{UBUNTU}/{nome}", tamanho, sha256,
                      biblioteca)


FERRAMENTAS = (
    Ferramenta(PYTHON, "Python 3.13.18, que vai dentro do aplicativo",
               f"{GITHUB}/astral-sh/python-build-standalone/releases/download/20261215/{PYTHON.replace('+', '%2B')}",
               31647691, "ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7"),
    Ferramenta(f"rodas/{QT}", "Qt 6.8.2.1, que desenha as telas",
               f"{PYPI}/d2/f9/aa4ff511ff1f3dd177f7e8f5a635e03fe578fa2045c8d6be4577e7db3b28/{QT}",
               95331575, "5ab31e5395a4724102edd6e8ff980fa3f7cde2aa79050763a1dcc30bb914195a"),
    Ferramenta(f"rodas/{SHIBOKEN}", "ligação entre o Python e o Qt",
               f"{PYPI}/7b/ff/ab4f287b9573e50b5a47c10e2af8feb5abecc3c7431bd5deec135efc969e/{SHIBOKEN}",
               204273, "c83e90056f13d0872cc4d2b7bf60b6d6e3b1b172f1f91910c0ba5b641af01758"),
    Ferramenta(APPIMAGETOOL, "appimagetool 1.9.1, que gera o AppImage",
               f"{GITHUB}/AppImage/appimagetool/releases/download/1.9.1/{APPIMAGETOOL}",
               15092216, "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"),
    Ferramenta(RUNTIME, "começo do AppImage, que faz o arquivo abrir com dois cliques (20251108)",
               f"{GITHUB}/AppImage/type2-runtime/releases/download/20251108/{RUNTIME}",
               944632, "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d"),
    _pacote("libxcb-cursor0_0.1.1-4ubuntu1_amd64.deb", 10538,
            "c9b5d1ad4af57397b1bd77e0a92750e34419def134c0282a0836ae9efc07cf64", "libxcb-cursor.so.0"),
    _pacote("libxcb-icccm4_0.4.1-1.1build2_amd64.deb", 11460,
            "4dfe14a0ce681b823b740dabb3de84b3ce0958c9a404af61823b11f64047b0ef", "libxcb-icccm.so.4"),
    _pacote("libxcb-image0_0.4.0-2_amd64.deb", 11502,
            "b52babc3b4f2aa5241cac3a7888ce3b37d25a7f18867cae180e8cd11ec945cb9", "libxcb-image.so.0"),
    _pacote("libxcb-keysyms1_0.4.0-1build3_amd64.deb", 8746,
            "1d62f96a793cc1aa0df860de3f7d83edea2fa461d97e2b3d4d7f7e7a10e55f42", "libxcb-keysyms.so.1"),
    _pacote("libxcb-render-util0_0.3.9-1build3_amd64.deb", 10272,
            "f87659a2369430ed2acb1cdae54a06fa9d60727a6545594e213173ddb4377727", "libxcb-render-util.so.0"),
    _pacote("libxcb-util1_0.4.0-1build2_amd64.deb", 11448,
            "237d51a378b93c1669ff193084ebeb6422fe1e2ea96c2e9a0099eac40992a345", "libxcb-util.so.1"),
)


def tamanho_legivel(n):
    return f"{n / 1e6:.1f} MB".replace(".", ",") if n >= 1e5 else f"{n / 1e3:.0f} KB"


def confere(caminho, ferramenta):
    """O arquivo é exatamente o da lista?"""
    if not caminho.is_file() or caminho.stat().st_size != ferramenta.tamanho:
        return False
    with caminho.open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest() == ferramenta.sha256


class _SoHttps(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise Erro("o site mandou para um endereço sem proteção (http)")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def abrir(url):
    return urllib.request.build_opener(_SoHttps).open(url, timeout=30)


def baixar(ferramenta, pasta):
    """Baixa com nome provisório e só dá o nome certo depois de conferir."""
    destino = pasta / ferramenta.caminho
    destino.parent.mkdir(parents=True, exist_ok=True)
    parte = destino.with_name(destino.name + ".parte")
    soma, lidos = hashlib.sha256(), 0
    try:
        with abrir(ferramenta.url) as origem, parte.open("wb") as saida:
            while bloco := origem.read(1 << 20):
                lidos += len(bloco)
                if lidos > ferramenta.tamanho:
                    raise Erro(f"{ferramenta.nome} é maior que o esperado; não guardei")
                soma.update(bloco)
                saida.write(bloco)
        if lidos < ferramenta.tamanho:
            raise Erro(f"{ferramenta.nome} chegou incompleto; tente de novo")
        if soma.hexdigest() != ferramenta.sha256:
            raise Erro(f"{ferramenta.nome} não é o arquivo esperado (SHA-256 diferente); não guardei")
        os.replace(parte, destino)
    except OSError as exc:
        raise Erro(f"não consegui baixar {ferramenta.nome}: {exc}") from exc
    finally:
        parte.unlink(missing_ok=True)


def _dados_do_pacote(conteudo):
    """O .deb é um arquivo "ar" com três partes; devolve a que tem os arquivos do programa, já aberta."""
    if not conteudo.startswith(b"!<arch>\n"):
        raise Erro("o pacote .deb não tem o formato esperado")
    pos = 8
    while pos + 60 <= len(conteudo):
        cabecalho = conteudo[pos:pos + 60]
        nome, tamanho = cabecalho[:16].decode("ascii").strip().rstrip("/"), int(cabecalho[48:58])
        dados = conteudo[pos + 60:pos + 60 + tamanho]
        if nome.startswith("data.tar"):
            if nome.endswith(".zst"):
                dados = subprocess.run(["zstd", "-dc"], input=dados, capture_output=True, check=True).stdout
            return tarfile.open(fileobj=io.BytesIO(dados))
        pos += 60 + tamanho + tamanho % 2
    raise Erro("o pacote .deb não tem a parte dos arquivos")


def tirar_biblioteca(ferramenta, pasta, para="xcb"):
    """Copia só a biblioteca pedida para a pasta "xcb" (ou outra). O resto do pacote não é aberto nem instalado."""
    with _dados_do_pacote((pasta / ferramenta.caminho).read_bytes()) as pacote:
        arquivos = {Path(m.name).name: m for m in pacote.getmembers() if m.isfile() or m.issym()}
        membro = arquivos.get(ferramenta.biblioteca)
        if membro is not None and membro.issym():
            membro = arquivos.get(Path(membro.linkname).name)
        if membro is None or not membro.isfile():
            raise Erro(f"não achei {ferramenta.biblioteca} dentro de {ferramenta.nome}")
        conteudo = pacote.extractfile(membro).read()
    destino = pasta / para / ferramenta.biblioteca
    destino.parent.mkdir(exist_ok=True)
    destino.write_bytes(conteudo)


def mostrar_lista():
    for f in FERRAMENTAS:
        print(f"{f.nome}\n    {f.para_que}\n    {tamanho_legivel(f.tamanho)}  {f.url}\n    SHA-256 {f.sha256}")
    print(f"\nTotal: {len(FERRAMENTAS)} arquivos, {tamanho_legivel(sum(f.tamanho for f in FERRAMENTAS))}")


def preparar(pasta):
    if not shutil.which("zstd"):
        raise Erro("falta o programa zstd (pacote zstd), que abre os pacotes do Ubuntu")
    pasta.mkdir(parents=True, exist_ok=True)
    falta = [f for f in FERRAMENTAS if not confere(pasta / f.caminho, f)]
    precisa, livre = sum(f.tamanho for f in falta), shutil.disk_usage(pasta).free
    if livre < precisa * 1.1:
        raise Erro(f"falta espaço no disco: preciso de {tamanho_legivel(precisa)}")
    for f in FERRAMENTAS:
        if f in falta:
            print(f"baixando   {f.nome} ({tamanho_legivel(f.tamanho)})", flush=True)
            baixar(f, pasta)
        print(f"conferido  {f.nome}", flush=True)
        if f.biblioteca:
            tirar_biblioteca(f, pasta)
    (pasta / APPIMAGETOOL).chmod(0o755)


def main(argumentos):
    if argumentos == ["--lista"]:
        mostrar_lista()
        return 0
    if len(argumentos) > 1 or argumentos and argumentos[0].startswith("-"):
        print(__doc__)
        return 0 if argumentos[0] in ("-h", "--help", "--ajuda") else 2
    pasta = Path(argumentos[0]).resolve() if argumentos else PADRAO
    try:
        preparar(pasta)
    except (Erro, OSError, subprocess.CalledProcessError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    print(f"\nTudo pronto em {pasta}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
