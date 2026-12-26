"""Legendas a partir do tempo real de cada frase, sem transcrição."""
import textwrap

from .comum import config


def _quebrar(texto, limite):
    """Divide a frase no menor número de blocos, com tamanhos equilibrados (sem palavra solta no fim)."""
    n = len(textwrap.wrap(texto, limite, break_long_words=False))
    for largura in range(max(len(texto) // max(n, 1), 1), limite + 1):
        partes = textwrap.wrap(texto, largura, break_long_words=False)
        if len(partes) <= n:
            return partes
    return textwrap.wrap(texto, limite, break_long_words=False)


def blocos(voz, inicio_fala=0.0):
    c = config()["legenda"]
    saida = []
    for f in voz["frases"]:
        partes = _quebrar(f["texto"], c["max_caracteres_linha"] * c["max_linhas"])
        total = sum(len(p) for p in partes)
        t = f["inicio"]
        for p in partes:
            d = (f["fim"] - f["inicio"]) * len(p) / total
            saida.append({"inicio": round(inicio_fala + t, 3), "fim": round(inicio_fala + t + d, 3),
                          "linhas": _quebrar(p, c["max_caracteres_linha"])})
            t += d
    # Segura a legenda até a próxima quando a pausa é curta, para não piscar.
    for a, b in zip(saida, saida[1:]):
        if b["inicio"] - a["fim"] < 0.5:
            a["fim"] = b["inicio"]
    if saida:
        saida[-1]["fim"] = round(saida[-1]["fim"] + 0.3, 3)
    return saida


def cps(bloco):
    return len(" ".join(bloco["linhas"])) / max(bloco["fim"] - bloco["inicio"], 0.01)


def _tempo(s):
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def srt(itens):
    return "\n".join(f"{i}\n{_tempo(b['inicio'])} --> {_tempo(b['fim'])}\n" + "\n".join(b["linhas"]) + "\n"
                     for i, b in enumerate(itens, 1))
