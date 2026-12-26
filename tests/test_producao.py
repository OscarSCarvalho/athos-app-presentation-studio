"""Produção de ponta a ponta e detecção de defeitos."""
import pytest

from studio.__main__ import main
from studio.comum import ffmpeg, ler_json
from studio.qualidade import conferir

CENAS = [
    {"id": "a", "tipo": "abertura", "objetivo": "x", "titulo": "Teste", "narracao": "Este é um teste."},
    {"id": "b", "tipo": "tela", "objetivo": "x", "titulo": "Tela", "moldura": "celular", "arquivo": "gravacoes/meu.mp4",
     "narracao": "Vídeo do celular.", "destaques": [{"em": 1, "area": [100, 200, 500, 200], "segundos": 1}]},
    {"id": "c", "tipo": "encerramento", "objetivo": "x", "titulo": "Fim", "link": "https://exemplo.com", "narracao": "Até logo!"},
]


def test_ponta_a_ponta_e_alteracao_de_uma_cena(criar):
    p = criar(CENAS)
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=540x1170:r=30:d=6", "-pix_fmt", "yuv420p", p / "gravacoes" / "meu.mp4")
    assert main(["previa", "t"]) == 1, "sem aprovação, não produz"
    assert main(["aprovar", "t", "roteiro"]) == 0
    assert main(["previa", "t"]) == 0
    assert ler_json(p / "final" / "qualidade-previa.json")["aprovado"]
    assert main(["final", "t"]) == 1, "sem prévia aprovada, não finaliza"
    antes = {c: (p / "renders" / f"{c}-previa.mp4").stat().st_mtime_ns for c in "abc"}
    f = p / "roteiro.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("Até logo!", "Até a próxima, pessoal!"), encoding="utf-8")
    assert main(["previa", "t"]) == 0
    depois = {c: (p / "renders" / f"{c}-previa.mp4").stat().st_mtime_ns for c in "abc"}
    assert depois["a"] == antes["a"] and depois["b"] == antes["b"] and depois["c"] != antes["c"]
    assert len(list((p / "historico").glob("*.yaml"))) == 2
    assert "próxima" in (p / "legendas" / "previa.srt").read_text(encoding="utf-8")


def test_controle_de_qualidade_encontra_defeitos(criar):
    p = criar(CENAS[:1])
    from studio.voz import gerar_cena
    gerar_cena(p, p.roteiro, p.roteiro["cenas"][0])
    ruim = p / "final" / "previa.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=25:d=3", "-f", "lavfi", "-i", "color=black:s=1280x720:r=25:d=7",
           "-f", "lavfi", "-i", "sine=f=300:d=4", "-filter_complex", "[0][1]concat=n=2:v=1[v];[2]volume=20dB,apad=whole_dur=10[a]",
           "-map", "[v]", "-map", "[a]", "-pix_fmt", "yuv420p", ruim)
    r = conferir(p, p.roteiro, ruim)
    res = {i["item"]: i["resultado"] for i in r["itens"]}
    assert not r["aprovado"]
    for item in ("Resolução e proporção", "Cadência", "Telas vazias", "Volume geral", "Sincronia das cenas"):
        assert res[item] == "falha", item
    assert res["Imagem congelada"] == res["Silêncios longos"] == "aviso"


def test_vozes_masculina_e_feminina():
    import numpy as np

    from studio.motores_voz.kokoro import sintetizar
    a, sr = sintetizar("Bem-vindo ao teste.", "pf_dora", 1.0)
    b, _ = sintetizar("Bem-vindo ao teste.", "pm_alex", 1.0)
    lento, _ = sintetizar("Bem-vindo ao teste.", "pf_dora", 0.8)
    assert sr == 24000 and np.abs(a).max() > 0.05 and np.abs(b).max() > 0.05
    assert len(lento) > len(a) * 1.1
