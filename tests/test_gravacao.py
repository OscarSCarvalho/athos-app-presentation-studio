"""Gravação real no aplicativo de demonstração."""
import pytest

from studio.comum import ErroStudio, ler_json, sondar
from studio.explorar import explorar_apk, explorar_pasta, explorar_url
from studio.gravar import gravar_cena

MUDO = {"duracao": 0.0, "frases": []}


def cena(**k):
    return {"id": "c", "tipo": "tela", "objetivo": "x", "duracao": 2, "url": "#/eventos", **k}


def gravar(proj, c, dur=2.0):
    gravar_cena(proj, proj.roteiro, c, MUDO, dur, 0.0)
    return ler_json(proj / "gravacoes" / "c.json")


def test_grava_com_nitidez_e_eventos(criar):
    c = cena(acoes=[{"digitar": {"em": "Buscar evento", "texto": "horta"}}, {"clicar": "Participar"},
                    {"destacar": "Presença confirmada!", "segundos": 1}])
    p = criar([c])
    ev = gravar(p, c)
    v = sondar(p / "gravacoes" / "c.mp4")["streams"][0]
    assert (v["width"], v["height"], v["avg_frame_rate"]) == (2560, 1440, "30/1")
    assert float(v["duration"]) == pytest.approx(ev["duracao"], abs=0.05)
    assert [e["tipo"] for e in ev["eventos"]] == ["cursor", "clique", "cursor", "clique", "destacar"]
    assert ev["quadros"] > 20 and not ev["problemas"]


def test_celular(criar):
    c = cena(moldura="celular", acoes=[{"rolar": 300, "segundos": 1}])
    p = criar([c])
    gravar(p, c)
    v = sondar(p / "gravacoes" / "c.mp4")["streams"][0]
    assert v["height"] > v["width"] and v["height"] >= 2100


@pytest.mark.parametrize("c,app,erro", [
    (dict(url="#/perfil"), {}, "dados pessoais"),
    (dict(acoes=[{"clicar": "Campanhas"}, {"clicar": "Meu perfil"}]), {}, "dados pessoais"),
    (dict(url="#/perfil", acoes=[{"clicar": "css=#del"}]), {"desfocar": ["#mail"]}, "recusado"),
    (dict(acoes=[{"clicar": "Botão que não existe"}]), {}, "não encontrei"),
    (dict(url="nada.html"), {}, "404"),
])
def test_recusas(criar, monkeypatch, c, app, erro):
    from studio import gravar as g
    cfg = g.config()
    cfg["gravacao"]["limite_acao"] = 1.5
    monkeypatch.setattr(g, "config", lambda: cfg)
    c = cena(**c)
    p = criar([c], app=app)
    with pytest.raises(ErroStudio, match=erro):
        gravar(p, c)
    assert not (p / "gravacoes" / "c.mp4").exists()


def test_desfoque_libera_a_gravacao(criar):
    c = cena(url="#/perfil", duracao=1)
    p = criar([c], app={"desfocar": ["#mail"]})
    gravar(p, c, 1.0)


def test_explorar(criar, tmp_path):
    p = criar([cena()])
    r = explorar_url(p, p.roteiro)
    assert {t["titulos"][0] for t in r["telas"]} >= {"Eventos", "Campanhas", "Meu perfil"}
    assert "#0f766e" in r["cores"] and (p / "analise" / "tela-01.png").exists()
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "package.json").write_text('{"dependencies":{"next":"1","react":"1"},"scripts":{"dev":"next dev"}}')
    assert explorar_pasta(tmp_path / "s")["tipo"] == ["Next.js", "React"]
    import zipfile
    with zipfile.ZipFile(tmp_path / "a.apk", "w") as z:
        z.writestr("lib/arm64-v8a/libflutter.so", "")
    assert explorar_apk(tmp_path / "a.apk")["tecnologias"] == ["Flutter"]
