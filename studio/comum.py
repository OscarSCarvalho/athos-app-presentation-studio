"""Base compartilhada: caminhos, configuração, logs, erros e reaproveitamento."""
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTAS = ["analise", "gravacoes", "audio", "legendas", "graficos", "renders", "historico", "final"]
log = logging.getLogger("athos")


class ErroStudio(Exception):
    """Problema explicado em linguagem simples, com o que fazer a seguir."""


def ler_yaml(caminho):
    try:
        return yaml.safe_load(Path(caminho).read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise ErroStudio(f"Arquivo não encontrado: {caminho}")
    except yaml.YAMLError as e:
        raise ErroStudio(f"O arquivo {caminho} tem um erro de escrita: {e}")


def config():
    return ler_yaml(RAIZ / "config" / "settings.yaml")


def perfis_video():
    return ler_yaml(RAIZ / "config" / "perfis_video.yaml")


def pasta_producoes():
    p = os.environ.get("ATHOS_PRODUCOES") or config().get("pasta_producoes")
    return Path(p).expanduser() if p else Path.home() / "athos-producoes"


class Projeto:
    def __init__(self, nome):
        direto = Path(nome)
        self.pasta = direto.resolve() if (direto / "roteiro.yaml").exists() else pasta_producoes() / nome
        self.nome = self.pasta.name
        if not self.pasta.exists():
            raise ErroStudio(f"A produção '{nome}' não existe em {pasta_producoes()}. Crie com: novo {nome}")
        for p in PASTAS:
            (self.pasta / p).mkdir(exist_ok=True)
        self._logs()

    def _logs(self):
        h = logging.FileHandler(self.pasta / "execucao.log", encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        for antigo in [x for x in log.handlers if isinstance(x, logging.FileHandler)]:
            log.removeHandler(antigo)
            antigo.close()
        log.addHandler(h)

    def __truediv__(self, outro):
        return self.pasta / outro

    @property
    def roteiro(self):
        return ler_yaml(self / "roteiro.yaml")

    def estado(self):
        f = self / "estado.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def salvar_estado(self, **novo):
        e = {**self.estado(), **novo}
        gravar_json(self / "estado.json", e)
        return e


def gravar_json(caminho, dados):
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def ler_json(caminho):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def digital(*partes):
    """Impressão digital de textos, dados e arquivos, para saber se algo mudou."""
    h = hashlib.sha256()
    for p in partes:
        if isinstance(p, Path):
            h.update(p.read_bytes() if p.exists() else b"ausente")
        else:
            h.update(json.dumps(p, sort_keys=True, ensure_ascii=False, default=str).encode())
        h.update(b"|")
    return h.hexdigest()[:16]


def em_dia(saida, marca):
    """True se o arquivo já foi gerado a partir exatamente da mesma entrada."""
    m = Path(str(saida) + ".marca")
    return Path(saida).exists() and m.exists() and m.read_text() == marca


def marcar(saida, marca):
    Path(str(saida) + ".marca").write_text(marca)


def programa(nome):
    p = shutil.which(nome)
    if not p:
        raise ErroStudio(f"O programa '{nome}' não foi encontrado. Rode o instalador novamente e abra um novo terminal.")
    return p


def executar(cmd, oque, timeout=3600, cwd=None, env=None):
    cmd = [str(c) for c in cmd]
    log.debug("executando: %s", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, cwd=cwd, env=env)
    if r.returncode:
        log.error("%s falhou:\n%s\n%s", oque, r.stdout[-4000:], r.stderr[-4000:])
        raise ErroStudio(f"{oque} falhou. Final da mensagem: {(r.stderr or r.stdout).strip()[-600:]}")
    return r


def ffmpeg(*args, oque="FFmpeg"):
    return executar([programa("ffmpeg"), "-hide_banner", "-nostdin", "-y", *args], oque)


def sondar(arquivo):
    r = executar([programa("ffprobe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", arquivo],
                 f"Leitura de {Path(arquivo).name}")
    return json.loads(r.stdout)


def duracao(arquivo):
    return float(sondar(arquivo)["format"]["duration"])


def navegador():
    """Caminho do Chromium instalado pelo Playwright (ATHOS_CHROME substitui)."""
    if os.environ.get("ATHOS_CHROME"):
        return os.environ["ATHOS_CHROME"]
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if base:
        base = Path(base)
    elif sys.platform == "win32":
        base = Path(os.environ["LOCALAPPDATA"]) / "ms-playwright"
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Caches/ms-playwright"
    else:
        base = Path.home() / ".cache/ms-playwright"
    achados = [p for p in base.glob("chromium_headless_shell-*/*/*headless*shell*")
               if p.is_file() and p.suffix in ("", ".exe") and "LICENSE" not in p.name]
    if not achados:
        raise ErroStudio("O navegador de gravação não está instalado. Rode o instalador novamente.")
    return str(max(achados, key=lambda p: int(p.parts[-3].rsplit("-", 1)[1])))
