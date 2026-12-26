"""Leitura e validação do roteiro.yaml, a fonte única de cada produção."""
import re
import shutil
from datetime import datetime
from pathlib import Path

from .comum import ErroStudio, digital, perfis_video

TIPOS = {"abertura", "texto", "tela", "encerramento"}
ACOES = {"ir", "clicar", "digitar", "rolar", "rolar_ate", "mover", "destacar", "zoom", "esperar", "tecla", "voltar_zoom"}
TRANSICOES = {"suave", "subir", "lado", "aproximar", "corte"}
MOLDURAS = {"navegador", "celular", "cheia"}
PALAVRAS_POR_SEGUNDO = 2.4


def estimar(cena):
    if cena.get("narracao"):
        return max(float(cena.get("duracao", 0)), len(cena["narracao"].split()) / PALAVRAS_POR_SEGUNDO + 1.3)
    return float(cena.get("duracao", 4))


def validar(roteiro, pasta=None):
    """Devolve (erros, avisos). Com erros, nada é produzido."""
    erros, avisos = [], []
    perfis = perfis_video()
    perfil = roteiro.get("perfil")
    if perfil not in perfis:
        erros.append(f"perfil '{perfil}' inválido. Opções: {', '.join(perfis)}")
    marca = roteiro.get("marca") or {}
    if not marca.get("nome"):
        erros.append("marca.nome é obrigatório")
    for k in ("cor_primaria", "cor_secundaria", "cor_texto"):
        if marca.get(k) and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(marca[k])):
            erros.append(f"marca.{k} deve ser uma cor como \"#1d4ed8\"")
    for k in ("logo",):
        if marca.get(k) and pasta and not (Path(pasta) / marca[k]).exists():
            erros.append(f"marca.{k}: arquivo não encontrado ({marca[k]})")
    cenas = roteiro.get("cenas") or []
    if not cenas:
        erros.append("o roteiro não tem cenas")
    vistos = set()
    for i, c in enumerate(cenas, 1):
        cid = str(c.get("id", ""))
        onde = f"cena {cid or i}"
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", cid):
            erros.append(f"{onde}: id deve usar só letras minúsculas, números e hífen")
        if cid in vistos:
            erros.append(f"{onde}: id repetido")
        vistos.add(cid)
        if c.get("tipo") not in TIPOS:
            erros.append(f"{onde}: tipo inválido. Opções: {', '.join(sorted(TIPOS))}")
        if not c.get("objetivo"):
            erros.append(f"{onde}: falta o objetivo")
        if not c.get("narracao") and not c.get("duracao"):
            erros.append(f"{onde}: sem narração, informe a duracao")
        if c.get("transicao", "suave") not in TRANSICOES:
            erros.append(f"{onde}: transicao inválida. Opções: {', '.join(sorted(TRANSICOES))}")
        if c.get("tipo") in ("abertura", "texto", "encerramento") and not c.get("titulo"):
            erros.append(f"{onde}: falta o titulo")
        if len(str(c.get("titulo", ""))) > 60:
            avisos.append(f"{onde}: título longo, difícil de ler ({len(c['titulo'])} caracteres; ideal até 60)")
        if len(c.get("topicos") or []) > 4:
            avisos.append(f"{onde}: mais de 4 tópicos na mesma tela")
        if c.get("tipo") == "tela":
            if bool(c.get("url")) == bool(c.get("arquivo")):
                erros.append(f"{onde}: informe url (gravar) ou arquivo (vídeo pronto), um dos dois")
            if c.get("arquivo") and pasta and not (Path(pasta) / c["arquivo"]).exists():
                erros.append(f"{onde}: vídeo não encontrado ({c['arquivo']})")
            if c.get("moldura", "navegador") not in MOLDURAS:
                erros.append(f"{onde}: moldura inválida. Opções: {', '.join(sorted(MOLDURAS))}")
        for a in (c.get("acoes") or []) + (c.get("preparar") or []):
            nomes = set(a) & ACOES
            if len(nomes) != 1:
                erros.append(f"{onde}: ação não reconhecida: {a}")
        d = estimar(c)
        if d > 30:
            avisos.append(f"{onde}: cerca de {d:.0f} s é longa; divida em duas")
    if not erros:
        total = sum(estimar(c) for c in cenas)
        mi, ma = perfis[perfil]["duracao"]
        if not mi <= total <= ma:
            avisos.append(f"duração estimada de {total:.0f} s, fora da faixa sugerida para o perfil ({mi} a {ma} s)")
        if cenas[-1].get("tipo") != "encerramento":
            avisos.append("a última cena não é um encerramento com chamada para ação")
    return erros, avisos


def carregar_valido(proj):
    r = proj.roteiro
    erros, _ = validar(r, proj.pasta)
    if erros:
        raise ErroStudio("O roteiro precisa de correção:\n- " + "\n- ".join(erros))
    guardar_versao(proj)
    return r


def guardar_versao(proj):
    """Copia o roteiro para historico/ sempre que ele muda."""
    f = proj / "roteiro.yaml"
    atual = digital(f)
    if proj.estado().get("roteiro") != atual:
        n = len(list((proj / "historico").glob("roteiro-v*.yaml"))) + 1
        shutil.copy2(f, proj / "historico" / f"roteiro-v{n:03}-{datetime.now():%Y%m%d-%H%M}.yaml")
        proj.salvar_estado(roteiro=atual, versao=n)


def escolher(roteiro, ids):
    cenas = roteiro["cenas"]
    if not ids:
        return cenas
    faltam = set(ids) - {c["id"] for c in cenas}
    if faltam:
        raise ErroStudio(f"Cena não encontrada: {', '.join(sorted(faltam))}. Existentes: {', '.join(c['id'] for c in cenas)}")
    return [c for c in cenas if c["id"] in ids]


def storyboard(roteiro):
    """Roteiro em Markdown, para o usuário ler e aprovar."""
    m = roteiro["marca"]["nome"]
    total = sum(estimar(c) for c in roteiro["cenas"])
    s = [f"# Roteiro: {m}", "", f"Perfil: {perfis_video()[roteiro['perfil']]['nome']}. "
         f"Duração estimada: {total // 60:.0f} min {total % 60:.0f} s. Cenas: {len(roteiro['cenas'])}.", ""]
    for i, c in enumerate(roteiro["cenas"], 1):
        s += [f"## {i}. {c['id']} ({estimar(c):.0f} s)", "", f"- **Objetivo:** {c['objetivo']}",
              f"- **Na tela:** {c.get('na_tela') or c.get('url') or c.get('arquivo') or c['tipo']}"]
        if c.get("acoes"):
            s.append("- **Ações:** " + "; ".join(" ".join(f"{k} {v}" for k, v in a.items()) for a in c["acoes"]))
        textos = [c.get("titulo"), c.get("subtitulo"), *(c.get("topicos") or [])]
        if any(textos):
            s.append("- **Texto na tela:** " + " / ".join(str(t) for t in textos if t))
        s += [f"- **Transição:** {c.get('transicao', 'suave')}", "", f"> {(c.get('narracao') or '(sem narração)').strip()}", ""]
    return "\n".join(s)
