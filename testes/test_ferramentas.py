"""O roteiro que baixa as ferramentas de montagem (sem internet: o site é de mentira)."""
import hashlib
import importlib.util
import io
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

import nativo

RAIZ = Path(nativo.__file__).parent
_spec = importlib.util.spec_from_file_location("baixar_ferramentas", RAIZ / "empacotar" / "baixar_ferramentas.py")
bf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bf)


def pacote(biblioteca, conteudo, compressao="xz"):
    """Um .deb de mentira, com a biblioteca atrás de um atalho, como nos de verdade."""
    dados = io.BytesIO()
    with tarfile.open(fileobj=dados, mode="w:xz" if compressao == "xz" else "w") as tar:
        real = tarfile.TarInfo(f"./usr/lib/x86_64-linux-gnu/{biblioteca}.0.0")
        real.size = len(conteudo)
        tar.addfile(real, io.BytesIO(conteudo))
        atalho = tarfile.TarInfo(f"./usr/lib/x86_64-linux-gnu/{biblioteca}")
        atalho.type, atalho.linkname = tarfile.SYMTYPE, f"{biblioteca}.0.0"
        tar.addfile(atalho)
    dados = dados.getvalue()
    if compressao == "zst":
        dados = subprocess.run(["zstd", "-qc"], input=dados, capture_output=True, check=True).stdout
    saida = b"!<arch>\n"
    for nome, parte in (("debian-binary", b"2.0\n"), ("control.tar.xz", b"abc"), (f"data.tar.{compressao}", dados)):
        saida += f"{nome:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(parte):<10}`\n".encode() + parte + b"\n" * (len(parte) % 2)
    return saida


def ferramenta(caminho, conteudo, biblioteca=""):
    return bf.Ferramenta(caminho, "teste", f"https://exemplo.test/{caminho}", len(conteudo),
                         hashlib.sha256(conteudo).hexdigest(), biblioteca)


@pytest.fixture
def site(monkeypatch):
    """Troca a lista e a internet: `site[url]` é o que o site entrega."""
    arquivos = {bf.APPIMAGETOOL: b"ferramenta" * 50, "rodas/qt.whl": b"qt" * 900,
                "pacotes/a.deb": pacote("liba.so.0", b"biblioteca a")}
    lista = [ferramenta(c, d, "liba.so.0" if c.endswith(".deb") else "") for c, d in arquivos.items()]
    entrega = {f.url: arquivos[f.caminho] for f in lista}
    entrega["pedidos"] = []

    def abrir(url):
        entrega["pedidos"].append(url)
        if isinstance(entrega[url], Exception):
            raise entrega[url]
        return io.BytesIO(entrega[url])
    monkeypatch.setattr(bf, "FERRAMENTAS", tuple(lista))
    monkeypatch.setattr(bf, "abrir", abrir)
    monkeypatch.setattr(bf.shutil, "which", lambda nome: f"/usr/bin/{nome}")
    return entrega


def arquivos(pasta):
    return sorted(str(p.relative_to(pasta)) for p in pasta.rglob("*") if p.is_file())


COMPLETA = sorted([bf.APPIMAGETOOL, "pacotes/a.deb", "rodas/qt.whl", "xcb/liba.so.0"])


def test_baixa_confere_e_nao_baixa_de_novo(site, tmp_path, capsys):
    assert bf.main([str(tmp_path / "f")]) == 0
    assert arquivos(tmp_path / "f") == COMPLETA
    assert (tmp_path / "f/xcb/liba.so.0").read_bytes() == b"biblioteca a"
    assert (tmp_path / "f" / bf.APPIMAGETOOL).stat().st_mode & 0o100
    assert len(site["pedidos"]) == 3
    assert bf.main([str(tmp_path / "f")]) == 0
    assert len(site["pedidos"]) == 3


def test_arquivo_estragado_na_pasta_e_baixado_de_novo(site, tmp_path):
    bf.main([str(tmp_path)])
    (tmp_path / "rodas/qt.whl").write_bytes(b"xx" * 900)        # mesmo tamanho, outro conteúdo
    assert bf.main([str(tmp_path)]) == 0
    assert (tmp_path / "rodas/qt.whl").read_bytes() == b"qt" * 900 and len(site["pedidos"]) == 4


@pytest.mark.parametrize("entregue, erro", [
    (b"xx" * 900, "SHA-256 diferente"), (b"qt" * 899, "incompleto"), (b"qt" * 901, "maior que o esperado"),
    (OSError("sem rede"), "não consegui baixar")], ids=["trocado", "cortado", "maior", "sem rede"])
def test_arquivo_errado_nunca_fica_na_pasta(site, tmp_path, capsys, entregue, erro):
    site["https://exemplo.test/rodas/qt.whl"] = entregue
    assert bf.main([str(tmp_path)]) == 1
    assert erro in capsys.readouterr().err
    assert arquivos(tmp_path) == [bf.APPIMAGETOOL]


def test_sem_espaco_avisa_antes_de_baixar(site, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(bf.shutil, "disk_usage", lambda _: shutil._ntuple_diskusage(10, 9, 1))
    assert bf.main([str(tmp_path)]) == 1
    assert "falta espaço" in capsys.readouterr().err and site["pedidos"] == []


@pytest.mark.skipif(not shutil.which("zstd"), reason="precisa do programa zstd")
def test_pacote_em_zstd(tmp_path):
    f = ferramenta("b.deb", b"", "libb.so.1")
    (tmp_path / "b.deb").write_bytes(pacote("libb.so.1", b"biblioteca b", "zst"))
    bf.tirar_biblioteca(f, tmp_path)
    assert (tmp_path / "xcb/libb.so.1").read_bytes() == b"biblioteca b"


def test_redirecionamento_sem_protecao_e_recusado():
    with pytest.raises(bf.Erro, match="sem proteção"):
        bf._SoHttps().redirect_request(None, None, 302, "", {}, "http://exemplo.test/x")


def test_lista_nao_usa_a_internet(site, capsys):
    assert bf.main(["--lista"]) == 0
    assert "Total: 3 arquivos" in capsys.readouterr().out and site["pedidos"] == []


def test_a_lista_de_verdade_tem_versoes_fixas():
    for f in bf.FERRAMENTAS:
        assert f.url.startswith("https://") and re.fullmatch("[0-9a-f]{64}", f.sha256) and f.tamanho > 0
        assert not re.search("continuous|latest|nightly", f.url)
        assert f.url.endswith("/" + f.nome.replace("+", "%2B"))
    assert len({f.caminho for f in bf.FERRAMENTAS}) == len({f.sha256 for f in bf.FERRAMENTAS}) == 11


def test_a_lista_combina_com_o_resto_do_projeto():
    fixas = dict(re.findall(r"^([\w-]+)==(\S+)$", (RAIZ / "requirements.txt").read_text(encoding="utf-8"), re.M))
    assert f"-{fixas['PySide6-Essentials']}-" in bf.QT and f"-{fixas['shiboken6']}-" in bf.SHIBOKEN
    montagem = (RAIZ / "empacotar/montar-appimage.sh").read_text(encoding="utf-8")
    pedidas = set(re.findall(r"libxcb-[a-z-]+\.so\.\d", montagem))
    assert pedidas == {f.biblioteca for f in bf.FERRAMENTAS if f.biblioteca}
