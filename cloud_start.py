"""Inicializa o painel em hospedagem com disco persistente e inicia o servidor."""
import os
import runpy
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORE = Path(os.environ.get("PORTAL_STORAGE", "/var/data"))
STORE.mkdir(parents=True, exist_ok=True)


def persistir(nome):
    origem = ROOT / nome
    destino = STORE / nome
    if not destino.exists():
        if origem.is_dir():
            shutil.copytree(origem, destino)
        elif origem.is_file():
            shutil.copy2(origem, destino)
        else:
            destino.mkdir(parents=True, exist_ok=True)
    if origem.is_symlink():
        origem.unlink()
    elif origem.is_dir():
        shutil.rmtree(origem)
    elif origem.exists():
        origem.unlink()
    origem.symlink_to(destino, target_is_directory=destino.is_dir())


# O painel, o gerador e os módulos existentes passam a usar o mesmo armazenamento.
for item in ("dados", "publico", "config.json"):
    persistir(item)

host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if not host:
    raise SystemExit("Falta RENDER_EXTERNAL_HOSTNAME; não é seguro iniciar o painel público.")
os.environ["PORTAL_CLOUD"] = "1"
os.environ["PORTAL_ALLOWED_HOSTS"] = host
os.environ["PORTAL_ALLOWED_ORIGINS"] = "https://" + host
os.environ["PORTAL_TESTE_DADOS"] = str(STORE / "dados")
os.environ["PORTAL_PORTA"] = os.environ.get("PORT", "10000")

runpy.run_path(str(ROOT / "painel.py"), run_name="__main__")
