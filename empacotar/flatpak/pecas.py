"""Baixa as bibliotecas que o Qt usa e que a base do Flatpak não traz (krb5), em versões fixas e conferidas.

Uso: python3 empacotar/flatpak/pecas.py [PASTA]     (padrão: build/ferramentas/flatpak)
Saem PASTA/lib, com as bibliotecas, e PASTA/licencas, com a licença de cada uma. Nada é executado.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import baixar_ferramentas as bf  # noqa: E402

# Ubuntu 22.04, como as outras bibliotecas do projeto. A peça de rede do Qt não abre sem elas, mesmo sem internet.
PECAS = tuple(bf._pacote(*p) for p in (
    ("libgssapi-krb5-2_1.19.2-2ubuntu0.13_amd64.deb", 143976,
     "e6046b05a47c4a0a052b4a186d163a195b274cc7e18884868c0c10c8cac7f89a", "libgssapi_krb5.so.2"),
    ("libkrb5-3_1.19.2-2ubuntu0.13_amd64.deb", 355774,
     "b0839fbdc8ba52b961401d2cdcbbcc428cccd84e28564c4e013af8f3c2ff6c3a", "libkrb5.so.3"),
    ("libk5crypto3_1.19.2-2ubuntu0.13_amd64.deb", 86508,
     "a71527b693defa094b0b8f4e66cfe4885dfe6b42f940883928719ec96a02cb1a", "libk5crypto.so.3"),
    ("libkrb5support0_1.19.2-2ubuntu0.13_amd64.deb", 33984,
     "e2b5740c523005c9cc32b5e8721d8b43785aeae1e21cbe9f0c050d078d57f476", "libkrb5support.so.0"),
    ("libcom-err2_1.46.5-2ubuntu1.2_amd64.deb", 9304,
     "552bc8169451cfdcf174a8da845b13ced0a55777149af5cf47491193161ed791", "libcom_err.so.2"),
    ("libkeyutils1_1.6.1-2ubuntu3_amd64.deb", 10376,
     "940daf78ee0229549b4eabc92ffd79dd038ed96a44e2e912305a23540cf22a0a", "libkeyutils.so.1"),
))


def main(argumentos):
    pasta = Path(argumentos[0]).resolve() if argumentos else bf.PADRAO / "flatpak"
    (pasta / "licencas").mkdir(parents=True, exist_ok=True)
    try:
        for peca in PECAS:
            if not bf.confere(pasta / peca.caminho, peca):
                bf.baixar(peca, pasta)
            bf.tirar_biblioteca(peca, pasta, "lib")
            with bf._dados_do_pacote((pasta / peca.caminho).read_bytes()) as pacote:
                for membro in pacote.getmembers():
                    if membro.isfile() and membro.name.endswith("/copyright"):
                        nome = Path(membro.name).parent.name
                        (pasta / "licencas" / f"{nome}.txt").write_bytes(pacote.extractfile(membro).read())
            print("conferido", peca.nome, flush=True)
    except (bf.Erro, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
