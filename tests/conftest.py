import functools
import http.server
import threading
from pathlib import Path

import pytest
import yaml

AQUI = Path(__file__).parent


@pytest.fixture(scope="session")
def servidor():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=AQUI / "app_demo"))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/index.html"
    s.shutdown()


@pytest.fixture
def criar(tmp_path, monkeypatch, servidor):
    """Cria uma produção temporária com as cenas informadas."""
    from studio.comum import Projeto
    monkeypatch.setenv("ATHOS_PRODUCOES", str(tmp_path))

    def f(cenas, **extra):
        (tmp_path / "t").mkdir(exist_ok=True)
        r = {"perfil": "lancamento", "voz": "feminina", "marca": {"nome": "Teste", "cor_primaria": "#0f766e"},
             "app": {"url": servidor, **extra.pop("app", {})}, "cenas": cenas, **extra}
        (tmp_path / "t" / "roteiro.yaml").write_text(yaml.safe_dump(r, allow_unicode=True), encoding="utf-8")
        return Projeto("t")
    return f
