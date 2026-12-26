"""Começo do aplicativo no Android (entra no pacote com o nome main.py, que é o que a montagem exige)."""
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PARTICULAR = Path(os.environ["ANDROID_PRIVATE"])
provisoria = PARTICULAR.parent / "cache"
provisoria.mkdir(exist_ok=True)
os.environ["TMPDIR"] = str(provisoria)          # o Android não tem uma pasta /tmp


def testar() -> int:
    """No pacote de testes: roda aqui dentro os testes que não dependem do tamanho da tela nem do computador."""
    sys.path[:0] = [str(AQUI), str(AQUI / "vendor"), str(AQUI / "testes")]
    import pytest
    fora = {"abertura", "cronometro_telas", "ferramentas", "flatpak", "molduras", "montagem", "nome", "teclado", "telas", "windows"}
    arquivos = [str(p) for p in sorted((AQUI / "testes").glob("test_*.py")) if p.stem[5:] not in fora]
    with open(PARTICULAR / "testes.txt", "w", encoding="utf-8", buffering=1) as saida:
        sys.stdout = sys.stderr = saida
        codigo = pytest.main(["-q", "-rs", "-p", "no:cacheprovider", "--rootdir", str(AQUI), *arquivos])
        print(f"FIM {int(codigo)}")
    os._exit(int(codigo))


if (AQUI / "testes").is_dir():
    testar()
import nativo  # noqa: E402

sys.exit(nativo.main())
