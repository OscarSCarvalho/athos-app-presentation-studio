"""Testes rápidos: texto, legendas, roteiro, segurança e geometria."""
import re

import pytest
import yaml

from studio import montar, roteiro
from studio.comum import RAIZ, ErroStudio, digital, em_dia, marcar
from studio.legendas import blocos, srt
from studio.pronuncia import falar, frases
from studio.seguranca import conferir_clique, procurar


@pytest.mark.parametrize("escrito,falado", [
    ("Custa R$ 49,90", "Custa quarenta e nove reais e noventa centavos"),
    ("R$ 1", "um real"),
    ("R$ 0,50", "cinquenta centavos"),
    ("R$ 1.000.000,00", "um milhão de reais"),
    ("em 01/03/2026", "em primeiro de março de dois mil e vinte e seis"),
    ("às 19h30", "às dezenove horas e trinta"),
    ("às 21h", "às vinte e uma horas"),
    ("12,05%", "doze vírgula zero cinco por cento"),
    ("1.250 usuários", "mil duzentos e cinquenta usuários"),
    ("1º lugar", "primeiro lugar"),
    ("2ª edição", "segunda edição"),
    ("feedback no app", "fídbéqui no épi"),
    ("nossa API", "nossa á pê i"),
    ("aplicativo NOVO", "aplicativo NOVO"),
    ("aparelho", "aparelho"),
])
def test_falar(escrito, falado):
    assert falar(escrito) == falado


def test_pronuncia_do_projeto_tem_prioridade():
    assert falar("O Athos no app", {"Athos": "átus", "app": "aplicativo"}) == "O átus no aplicativo"


def test_frases_preservam_abreviacoes_e_numeros():
    assert frases("Olá, Sr. João. Custa R$ 1.250,00? Sim!") == ["Olá, Sr. João.", "Custa R$ 1.250,00?", "Sim!"]


def test_legendas_cobrem_todo_o_texto_no_tempo_certo():
    f = ("Logo na entrada, você vê os eventos da semana, as campanhas abertas e quantos vizinhos já estão participando.")
    b = blocos({"frases": [{"texto": f, "inicio": 0.0, "fim": 7.0}, {"texto": "Simples.", "inicio": 7.35, "fim": 8.0}]}, 0.6)
    assert " ".join(" ".join(x["linhas"]) for x in b) == f + " Simples."
    assert all(len(linha) <= 50 for x in b for linha in x["linhas"])
    assert b[0]["inicio"] == 0.6 and b[-1]["inicio"] == pytest.approx(7.95)
    assert all(x["fim"] <= y["inicio"] + 1e-6 for x, y in zip(b, b[1:]))
    assert min(len(x["linhas"][0]) for x in b[:-1]) > 20, "sem palavra solta"
    assert re.match(r"1\n00:00:00,600 --> 00:00:0", srt(b))


@pytest.mark.parametrize("arq", sorted((RAIZ / "modelos" / "roteiros").glob("*.yaml")), ids=lambda p: p.stem)
def test_modelos_de_roteiro_sao_validos(arq):
    assert roteiro.validar(yaml.safe_load(arq.read_text(encoding="utf-8")))[0] == []


def test_roteiro_com_erros_e_recusado():
    r = {"perfil": "x", "marca": {"cor_primaria": "azul"}, "cenas": [
        {"id": "A b", "tipo": "tela", "acoes": [{"pular": 1}]}, {"id": "ok", "tipo": "nada"}, {"id": "ok", "tipo": "texto"}]}
    e = "\n".join(roteiro.validar(r)[0])
    for trecho in ("perfil", "marca.nome", "cor_primaria", "id deve usar", "url", "ação não reconhecida", "tipo inválido", "id repetido", "falta o titulo"):
        assert trecho in e


def test_dados_pessoais():
    achados = dict(procurar("CPF 529.982.247-25, ana@x.com.br, (11) 98765-4321, 4111 1111 1111 1111"))
    assert set(achados) == {"CPF", "e-mail", "telefone", "cartão"}
    assert procurar("pedido 111.111.111-11 e código 123.456.789-00") == [], "CPF inválido não é dado pessoal"
    assert procurar("ana@exemplo.com", ["ana@exemplo.com"]) == []


def test_clique_destrutivo():
    with pytest.raises(ErroStudio, match="recusado"):
        conferir_clique("Excluir conta", False)
    conferir_clique("Excluir conta", True)
    conferir_clique("Participar", False)


@pytest.mark.parametrize("area", [[0, 0, 50, 20], [1200, 690, 80, 30], [600, 300, 100, 100], [0, 0, 1280, 720]])
def test_zoom_nunca_mostra_fora_da_janela(area):
    j = {"w": 1492, "h": 840}
    z = montar._zoom(area, j, 1492 / 1280, 0)
    for eixo, tam in (("x", j["w"]), ("y", j["h"])):
        assert tam - tam * z["s"] - 0.2 <= z[eixo] <= 0


@pytest.mark.parametrize("p", ["#0f766e", "#ffeb3b", "#111111", "#ffffff", "#dc2626"])
@pytest.mark.parametrize("tema", ["claro", "escuro"])
def test_contraste_do_texto(p, tema):
    c = montar.cores({"cor_primaria": p, "tema": tema})
    for a, b in ((c["texto"], c["fundo1"]), (c["texto"], c["fundo2"]), (c["sobre_primaria"], c["primaria"]), (c["sobre_secundaria"], c["secundaria"])):
        x, y = sorted((montar.luminancia(a), montar.luminancia(b)))
        assert (y + 0.05) / (x + 0.05) >= 3, (a, b)


def test_reaproveitamento(tmp_path):
    f = tmp_path / "x.mp4"
    m = digital({"a": 1})
    assert not em_dia(f, m)
    f.write_text("x")
    marcar(f, m)
    assert em_dia(f, m) and not em_dia(f, digital({"a": 2}))
