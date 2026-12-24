"""Cópia de segurança e restauração: o que protege os dados da pessoa."""
import errno
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pytest

import backup
import servico
import store
from apoio import capas_que_faltam, consulta, jogo, nomes, png

TABELAS = ("games", "top10", "achievements", "up_next", "replays", "activity", "trash")


def sem_espaco(*_args, **_kwargs):
    raise OSError(errno.ENOSPC, "No space left on device")


def biblioteca_completa(s):
    a = jogo(s, "Aurora de Teste", "played", capa=1, score="9", hundred="1", started_on="01/02/2026",
             finished_on="10/02/2026", playtime="12h34", review="Primeiro parágrafo.\n\nSegundo, com ç e ã.")
    b = jogo(s, "Bruma", "backlog", capa=2, estimate="20h", interest="high")
    jogo(s, "Castelo", "dropped", drop_reason="Repetitivo", finished_on="03/03/2026")
    apagado = jogo(s, "Apagado", capa=3)
    s.queue_add(b)
    s.add_favorite(a)
    s.add_replay(a, {"started_on": "01/04/2026", "finished_on": "05/04/2026", "playtime": "8h", "note": "de novo"})
    s.add_achievement("Marco inventado", "01/01/2026", a)
    s.delete_game(apagado)
    s.save_profile("Pessoa Inventada", "Recado inventado")
    s.set_profile_image("avatar", s.save_cover_bytes(png(4)))
    s.set_goal("30")


def retrato(s) -> dict:
    """Tudo o que uma cópia precisa trazer de volta."""
    dados = {tabela: consulta(s, f"SELECT * FROM {tabela} ORDER BY 1") for tabela in TABELAS}
    with s.db() as db:
        capas = store.covers_in_use(db)
    dados["perfil"] = s.profile() | {"avatar": "", "banner": ""}     # os endereços mudam com a pasta
    dados["meta"] = s.goal()
    dados["imagens"] = {nome: (s.covers_dir / nome).read_bytes() for nome in sorted(capas)}
    return dados


# ---------------------------------------------------------------- ida e volta
def test_ida_e_volta_traz_tudo(novo, tmp_path):
    origem, destino = novo("origem"), novo("destino")
    biblioteca_completa(origem)
    info = origem.make_backup(tmp_path / "copia.zip")
    assert (info["games"], info["covers"]) == (3, 4)

    resultado = destino.restore(tmp_path / "copia.zip")

    assert resultado["undo"] == ""                  # não havia jogos: nada para desfazer
    assert retrato(destino) == retrato(origem)


def test_copia_diz_quantas_imagens_sumiram(s, tmp_path):
    jogo(s, "Aurora", capa=1)
    jogo(s, "Bruma", capa=2)
    assert s.make_backup(tmp_path / "a.zip")["missing"] == 0
    next(s.covers_dir.iterdir()).unlink()
    info = s.make_backup(tmp_path / "b.zip")
    assert (info["games"], info["covers"], info["missing"]) == (2, 1, 1)


def test_copia_nao_leva_arquivos_alheios(s, tmp_path):
    jogo(s, "Aurora", capa=1)
    (s.covers_dir / "sobra.png").write_bytes(png(9))
    (s.data_dir / "backlog.log").write_text("registro")
    s.make_backup(tmp_path / "copia.zip")
    conteudo = zipfile.ZipFile(tmp_path / "copia.zip").namelist()
    capa = consulta(s, "SELECT cover FROM games")[0][0]
    assert sorted(conteudo) == sorted(["backlog.db", "LEIA-ME.txt", f"capas/{capa}"])


def test_desfazer_devolve_a_biblioteca_de_antes(novo, tmp_path):
    outra, minha = novo("outra"), novo("minha")
    jogo(outra, "Da Cópia", capa=5)
    outra.make_backup(tmp_path / "copia.zip")
    biblioteca_completa(minha)
    antes = retrato(minha)

    resultado = minha.restore(tmp_path / "copia.zip")
    assert nomes(minha) == ["Da Cópia"]
    minha.undo_restore(resultado["undo"])

    assert retrato(minha) == antes


def test_restaura_tambem_o_banco_solto(novo):
    origem, destino = novo("origem"), novo("destino")
    jogo(origem, "Aurora", "played")
    destino.restore(origem.db_path)
    assert nomes(destino) == ["Aurora"]


def test_copia_de_versao_antiga_continua_abrindo(novo, tmp_path):
    """Regra 5: cópias antigas precisam abrir. Aqui, uma do esquema 2, com nomes de pasta antigos."""
    banco = tmp_path / "antigo.db"
    db = sqlite3.connect(banco)
    db.execute("CREATE TABLE games (id INTEGER PRIMARY KEY, name TEXT NOT NULL, cover TEXT, status TEXT, "
               "rating REAL, created_at TEXT, updated_at TEXT)")
    db.execute("INSERT INTO games VALUES (1, 'Relíquia', 'velha.png', 'played', 4.5, '2024-01-01', '2024-01-01')")
    db.execute("PRAGMA user_version = 2")
    db.commit()
    db.close()
    with zipfile.ZipFile(tmp_path / "antiga.zip", "w") as zf:
        zf.write(banco, "backlog-local/backlog.db")
        zf.writestr("backlog-local/covers/velha.png", png(7))
    s = novo()
    s.restore(tmp_path / "antiga.zip")
    assert consulta(s, "SELECT name, score FROM games") == [("Relíquia", 9)]
    assert capas_que_faltam(s) == 0
    assert store.schema_version(s.db_path) == store.SCHEMA_VERSION


# ------------------------------------------------------------- arquivos ruins
def _zip_cortado(bom):
    return bom[:len(bom) // 2]


def _zip_sem_banco(_bom, pasta):
    with zipfile.ZipFile(pasta / "z.zip", "w") as zf:
        zf.writestr("foto.txt", "oi")
    return (pasta / "z.zip").read_bytes()


def _banco_de_outro_app(_bom, pasta):
    db = sqlite3.connect(pasta / "outro.db")
    db.execute("CREATE TABLE coisas (a)")
    db.commit()
    db.close()
    return (pasta / "outro.db").read_bytes()


@pytest.mark.parametrize("estraga", [
    lambda bom, _: _zip_cortado(bom), lambda *_: b"", lambda *_: b"nao sou uma copia",
    _zip_sem_banco, _banco_de_outro_app], ids=["cortado", "vazio", "texto", "sem banco", "outro app"])
def test_arquivo_ruim_nao_mexe_em_nada(novo, tmp_path, estraga):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Da Cópia", capa=5)
    origem.make_backup(tmp_path / "boa.zip")
    biblioteca_completa(minha)
    antes = retrato(minha)
    ruim = tmp_path / "ruim.zip"
    ruim.write_bytes(estraga((tmp_path / "boa.zip").read_bytes(), tmp_path))
    with pytest.raises(ValueError):
        minha.restore(ruim)
    assert retrato(minha) == antes
    # recusado antes de guardar outra cópia: só ficam 3, e uma inútil expulsaria uma boa
    assert not list(minha.backups_dir.glob("backlog-antes-de-restaurar-*"))


def test_zip_malicioso_nao_escreve_fora_da_pasta(novo, tmp_path):
    origem, s = novo("origem"), novo("alvo")
    jogo(origem, "Aurora")
    with zipfile.ZipFile(tmp_path / "m.zip", "w") as zf:
        zf.write(origem.db_path, "backlog.db")
        zf.writestr("capas/../../../fora.png", png(1))
    s.restore(tmp_path / "m.zip")
    assert not list(tmp_path.rglob("fora.png"))


# ------------------------------------------------------------- interrupções
class DiscoCheio:
    """Deixa passar as primeiras gravações na pasta de dados e falha dali em diante (contam as capas e a troca do banco)."""

    def __init__(self, m, pasta, depois_de):
        self.falhou, vezes = False, []

        def vigiar(original):
            def funcao(origem, destino, **kwargs):
                if Path(destino) == pasta / "backlog.db" or Path(destino).parent == pasta / "capas":
                    vezes.append(1)
                    if len(vezes) > depois_de:
                        self.falhou = True
                        sem_espaco()
                return original(origem, destino, **kwargs)
            return funcao
        m.setattr(shutil, "copyfile", vigiar(shutil.copyfile))
        m.setattr(os, "replace", vigiar(os.replace))


@pytest.mark.parametrize("depois_de", range(6))
def test_interrompida_e_tudo_ou_nada(novo, tmp_path, monkeypatch, depois_de):
    """O disco enche em cada ponto possível. A biblioteca fica inteira: a nova ou a de antes."""
    origem, minha = novo("origem"), novo("minha")
    for n in range(4):
        jogo(origem, f"Novo {n}", "played", capa=n)
    origem.make_backup(tmp_path / "copia.zip")
    biblioteca_completa(minha)
    antes, arquivos = retrato(minha), sorted(minha.covers_dir.iterdir())
    with monkeypatch.context() as m:
        disco = DiscoCheio(m, minha.data_dir, depois_de)
        if depois_de < 5:                                      # 4 capas e o banco
            with pytest.raises(ValueError, match="acabou o espaço no disco.*continua como estava"):
                minha.restore(tmp_path / "copia.zip")
        else:
            minha.restore(tmp_path / "copia.zip")
    assert disco.falhou == (depois_de < 5)
    if disco.falhou:
        assert retrato(minha) == antes and sorted(minha.covers_dir.iterdir()) == arquivos
    else:
        assert nomes(minha) == [f"Novo {n}" for n in range(4)] and capas_que_faltam(minha) == 0
    assert not list(minha.data_dir.rglob(".restaurando-*"))


def test_app_encerrado_a_forca_no_meio_da_restauracao(novo, tmp_path):
    """O processo morre sem chance de limpar nada (queda de energia, por exemplo)."""
    origem, minha = novo("origem"), novo("minha")
    for n in range(4):
        jogo(origem, f"Novo {n}", capa=n)
    origem.make_backup(tmp_path / "copia.zip")
    biblioteca_completa(minha)
    antes = retrato(minha)
    codigo = ("import os, sys, shutil; sys.path[:0] = [sys.argv[1], sys.argv[1] + '/vendor']\n"
              "import servico; vezes = []\n"
              "def morrer(original):\n"
              "    def f(a, b, **k):\n"
              "        vezes.append(1) if '/capas/' in str(b) else None\n"
              "        os._exit(9) if len(vezes) > 2 else None\n"
              "        return original(a, b, **k)\n"
              "    return f\n"
              "os.replace, shutil.copyfile = morrer(os.replace), morrer(shutil.copyfile)\n"
              "servico.Servico(sys.argv[2]).restore(sys.argv[3])")
    fim = subprocess.run([sys.executable, "-B", "-c", codigo, str(Path(servico.__file__).parent), str(minha.data_dir),
                          str(tmp_path / "copia.zip")], timeout=30)
    assert fim.returncode == 9
    assert retrato(minha) == antes


def test_capas_em_outro_disco(novo, tmp_path, monkeypatch):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora", capa=1)
    origem.make_backup(tmp_path / "copia.zip")
    trocar = os.replace

    def outro_disco(de, para):
        if Path(de).parent != Path(para).parent:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        trocar(de, para)
    monkeypatch.setattr(os, "replace", outro_disco)
    minha.restore(tmp_path / "copia.zip")
    assert nomes(minha) == ["Aurora"] and capas_que_faltam(minha) == 0


def test_falha_ao_preparar_o_banco_nao_muda_nada(novo, tmp_path, monkeypatch):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Da Cópia")
    origem.make_backup(tmp_path / "copia.zip")
    biblioteca_completa(minha)
    antes = retrato(minha)
    with monkeypatch.context() as m:
        m.setattr(backup.store, "init_db", sem_espaco)
        with pytest.raises(ValueError, match="continua como estava"):
            minha.restore(tmp_path / "copia.zip")
    assert retrato(minha) == antes


def test_disco_cheio_nao_culpa_a_copia(novo, tmp_path, monkeypatch):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Da Cópia", capa=1)
    origem.make_backup(tmp_path / "copia.zip")
    with monkeypatch.context() as m:
        m.setattr(shutil, "copyfileobj", sem_espaco)
        with pytest.raises(Exception) as erro:
            minha.restore(tmp_path / "copia.zip")
    assert "acabou o espaço" in str(erro.value) and "não quer dizer que ela esteja danificada" in str(erro.value)


def test_sem_espaco_para_antes_de_comecar(novo, tmp_path, monkeypatch):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Da Cópia", capa=1)
    origem.make_backup(tmp_path / "copia.zip")
    biblioteca_completa(minha)
    antes, livre = retrato(minha), shutil.disk_usage(tmp_path)
    monkeypatch.setattr(shutil, "disk_usage", lambda _: livre._replace(free=5 * 1024 * 1024))
    with pytest.raises(ValueError, match="faltam cerca de [0-9]+ MB.*não está danificada"):
        minha.restore(tmp_path / "copia.zip")
    assert retrato(minha) == antes
    assert not list(minha.backups_dir.glob("backlog-antes-de-restaurar-*"))


def test_copia_que_falha_nao_estraga_a_anterior(s, tmp_path, monkeypatch):
    """Pen drive (outro disco) que enche no meio da gravação, por cima de uma cópia boa."""
    jogo(s, "Aurora", capa=1)
    pendrive = tmp_path / "pendrive"
    pendrive.mkdir()
    destino = pendrive / "copia.zip"
    s.make_backup(destino)
    renomear = os.rename

    def outro_disco(origem, alvo, **kwargs):
        if Path(alvo).parent == pendrive and Path(origem).parent != pendrive:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return renomear(origem, alvo, **kwargs)

    def grava_metade(origem, alvo, **_kwargs):
        dados = Path(origem).read_bytes()
        Path(alvo).write_bytes(dados[:len(dados) // 2])
        sem_espaco()

    with monkeypatch.context() as m:
        m.setattr(os, "rename", outro_disco)
        m.setattr(shutil, "copyfile", grava_metade)
        try:
            s.make_backup(destino)
        except OSError:
            pass
    assert zipfile.is_zipfile(destino)
    assert [p.name for p in pendrive.iterdir()] == ["copia.zip"]        # nem sobra pela metade
    assert not list(s.tmp_dir.iterdir())


def test_copia_gravada_errado_nao_substitui_a_boa(s, tmp_path, monkeypatch):
    """O disco diz que gravou, mas o arquivo chegou estragado."""
    jogo(s, "Aurora", capa=1)
    destino = tmp_path / "copia.zip"
    s.make_backup(destino)
    boa = destino.read_bytes()

    def estragar(origem, alvo):
        dados = bytearray(Path(origem).read_bytes())
        dados[len(dados) // 2] ^= 255
        Path(alvo).write_bytes(dados)
    monkeypatch.setattr(shutil, "move", estragar)
    with pytest.raises(ValueError, match="não foi gravada direito"):
        s.make_backup(destino)
    assert destino.read_bytes() == boa


# --------------------------------------------------------- cópia automática
def ligar_automatica(s, pasta):
    pasta.mkdir()
    s.set_auto_backup(str(pasta), True)
    return pasta


def test_automatica_vem_desligada(s):
    jogo(s, "Aurora")
    assert s.auto_backup_if_due() is None


def test_automatica_respeita_a_semana_e_guarda_cinco(s, tmp_path):
    jogo(s, "Aurora")
    pasta = ligar_automatica(s, tmp_path / "hd")
    s.make_backup(tmp_path / "boa.zip")
    for dia in range(1, 8):
        shutil.copy(tmp_path / "boa.zip", pasta / f"{servico.AUTO_BACKUP_PREFIX}2020-01-0{dia}.zip")
    (pasta / "foto-da-familia.zip").write_bytes(b"nao e do app")

    assert s.auto_backup_if_due()
    assert s.auto_backup_if_due() is None                                    # já foi feita hoje
    feitas = sorted(pasta.glob(servico.AUTO_BACKUP_PREFIX + "*.zip"))
    assert len(feitas) == servico.AUTO_BACKUP_KEEP == 5
    assert feitas[-1].name.endswith(f"{date.today().isoformat()}.zip")
    assert (pasta / "foto-da-familia.zip").exists()                          # arquivo alheio fica

    s.set_setting("auto_backup_last", (date.today() - timedelta(days=6)).isoformat())
    assert s.auto_backup_if_due() is None
    s.set_setting("auto_backup_last", (date.today() - timedelta(days=7)).isoformat())
    assert s.auto_backup_if_due()


def test_copias_estragadas_nao_expulsam_as_boas(s, tmp_path):
    jogo(s, "Aurora")
    pasta = ligar_automatica(s, tmp_path / "hd")
    s.make_backup(tmp_path / "boa.zip")
    boa = (tmp_path / "boa.zip").read_bytes()
    for dia in range(1, 6):
        (pasta / f"{servico.AUTO_BACKUP_PREFIX}2020-01-0{dia}.zip").write_bytes(boa)
    for dia in range(1, 5):
        (pasta / f"{servico.AUTO_BACKUP_PREFIX}2020-02-0{dia}.zip").write_bytes(boa[:200])
    s.auto_backup_if_due()
    assert sum(zipfile.is_zipfile(p) for p in pasta.iterdir()) >= 5


def test_restaurar_nao_desliga_a_automatica(s, tmp_path):
    jogo(s, "Aurora")
    s.make_backup(tmp_path / "antes-de-ligar.zip")
    pasta = ligar_automatica(s, tmp_path / "hd")
    s.restore(tmp_path / "antes-de-ligar.zip")
    assert (s.setting("auto_backup_on"), s.setting("auto_backup_dir")) == ("1", str(pasta))


def test_restaurar_nao_liga_a_automatica_que_estava_desligada(s, tmp_path):
    jogo(s, "Aurora")
    pasta = ligar_automatica(s, tmp_path / "hd")
    s.make_backup(tmp_path / "ligada.zip")
    s.set_auto_backup(enabled=False)
    s.restore(tmp_path / "ligada.zip")
    assert (s.setting("auto_backup_on"), s.setting("auto_backup_dir")) == (None, str(pasta))


def test_restaurar_separa_o_que_e_do_computador_e_o_que_e_da_biblioteca(novo, tmp_path):
    origem, minha, instalada_agora = novo("origem"), novo("minha"), novo("instalada")
    for s, valor in ((origem, "origem"), (minha, "minha")):
        jogo(s, valor)
        for ajuste in ("ui_window", "dir_backup", "note", "ui_accent"):
            s.set_setting(ajuste, valor)
    ligar_automatica(origem, tmp_path / "hd")
    origem.make_backup(tmp_path / "copia.zip")
    minha.restore(tmp_path / "copia.zip")
    assert [minha.setting(a) for a in ("ui_window", "dir_backup", "note", "ui_accent")] == [
        "minha", "minha", "origem", "origem"]
    instalada_agora.restore(tmp_path / "copia.zip")          # computador novo: aproveita o que veio
    assert instalada_agora.setting("auto_backup_on") == "1"


# ------------------------------------------------------------- cópia diária
def test_copia_diaria_abre_e_guarda_quatorze(s):
    jogo(s, "Aurora")
    for dia in range(1, 21):
        shutil.copy(s.db_path, s.backups_dir / f"backlog-diario-2020-01-{dia:02d}.db")
    for hoje in s.backups_dir.glob(f"backlog-diario-{date.today().isoformat()}.db"):
        hoje.unlink()
    servico.Servico(s.data_dir)
    diarias = sorted(s.backups_dir.glob("backlog-diario-*.db"))
    assert len(diarias) == 14
    assert backup.check_db(diarias[-1]) == 1


def test_copia_diaria_vazia_e_refeita(s):
    jogo(s, "Aurora")
    hoje = next(s.backups_dir.glob("backlog-diario-*.db"))
    hoje.write_bytes(b"")
    servico.Servico(s.data_dir)
    assert backup.check_db(hoje) == 1


def test_copia_diaria_que_falha_nao_deixa_arquivo(s, monkeypatch):
    for copia in s.backups_dir.iterdir():
        copia.unlink()
    monkeypatch.setattr(store.os, "replace", sem_espaco)
    with pytest.raises(OSError):
        store.daily_backup(s.db_path, s.backups_dir)
    assert not list(s.backups_dir.iterdir())


def test_app_abre_mesmo_sem_espaco_para_a_copia_diaria(s, monkeypatch):
    jogo(s, "Aurora")
    for copia in s.backups_dir.iterdir():
        copia.unlink()
    monkeypatch.setattr(store, "backup_to", lambda *_: (_ for _ in ()).throw(
        sqlite3.OperationalError("database or disk is full")))
    reaberto = servico.Servico(s.data_dir)
    assert nomes(reaberto) == ["Aurora"]
    assert reaberto.daily_problem == "acabou o espaço no disco"


# ------------------------------------------------------------------- sobras
def envelhecer(caminho, horas):
    quando = time.time() - horas * 3600
    os.utime(caminho, (quando, quando))


def test_sobras_antigas_somem_ao_abrir(s, tmp_path):
    jogo(s, "Aurora", capa=1)
    pasta = s.tmp_dir / "tmpabc"
    (pasta / "capas").mkdir(parents=True)
    (pasta / "capas" / "x.png").write_bytes(png(1))
    fora = tmp_path / "pasta-da-pessoa"
    fora.mkdir()
    (fora / "importante.txt").write_text("oi")
    (s.tmp_dir / "atalho").symlink_to(fora)
    sobras = [pasta, s.data_dir / ".restaurando-x1.db", s.covers_dir / ".restaurando-capa.png",
              s.backups_dir / ".backlog-diario-2020-01-01.db.parte"]
    recentes = [s.data_dir / ".restaurando-novo.db", s.tmp_dir / "tmpnova"]
    recentes[1].mkdir()
    for arquivo in sobras[1:] + recentes[:1]:
        arquivo.write_bytes(b"x")
    for sobra in sobras:
        envelhecer(sobra, 2)
    antes = retrato(s)
    servico.Servico(s.data_dir)
    assert not any(p.exists() for p in sobras)
    assert all(p.exists() for p in recentes)            # pode ser uma operação em andamento
    assert (fora / "importante.txt").exists()
    assert retrato(s) == antes


def test_sobras_na_pasta_da_copia_automatica(s, tmp_path):
    jogo(s, "Aurora")
    pasta = ligar_automatica(s, tmp_path / "hd")
    sobra, da_pessoa = pasta / f".{'a1' * 16}.parte", pasta / ".meu-arquivo.parte"
    for arquivo in (sobra, da_pessoa):
        arquivo.write_bytes(b"x")
        envelhecer(arquivo, 48)
    s.auto_backup_if_due()
    assert not sobra.exists() and da_pessoa.exists()


def test_versoes_combinadas():
    """Regra 9: nomes de cópias e migração dependem destes valores. Não trocar sem combinar com a pessoa."""
    assert servico.VERSION == "7.0"
    assert store.SCHEMA_VERSION == 6
