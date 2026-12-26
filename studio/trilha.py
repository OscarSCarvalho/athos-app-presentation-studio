"""Trilha e efeitos próprios, gerados por código e livres de direitos de terceiros."""
import numpy as np
import soundfile as sf

from .comum import RAIZ

T = 48000


def _filtro(x, corte):
    """Passa-baixas suave no domínio da frequência."""
    f = np.fft.rfftfreq(len(x), 1 / T)
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (f / corte) ** 4), len(x))


def _nota(n):
    return 440 * 2 ** ((n - 69) / 12)


def gerar_trilha(saida):
    """32 compassos em 84 bpm: base de acordes, dedilhado e grave. Repete sem emenda."""
    tempo = 60 / 84
    acordes = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 67]] * 2 + \
              [[53, 57, 60, 65], [55, 59, 62, 67], [57, 60, 64, 69], [52, 55, 60, 64]] * 2
    comp = int(T * tempo * 4)
    n = comp * len(acordes)
    esq, dir_ = np.zeros(n), np.zeros(n)
    rng = np.random.default_rng(7)

    def por(canal, ini, onda, ganho):
        idx = (np.arange(len(onda)) + ini) % n
        canal[idx] += onda * ganho

    for c, notas in enumerate(acordes):
        dur = int(comp * 1.35)
        t = np.arange(dur) / T
        env = np.minimum(1, t / 0.9) * np.minimum(1, (dur / T - t) / 1.2)
        for k, nt in enumerate(notas):
            for desv, lado in ((0.997, 0), (1.003, 1)):
                f = _nota(nt) * desv
                o = sum(np.sin(2 * np.pi * f * h * t + rng.random() * 6) / h ** 1.8 for h in (1, 2, 3, 4)) * env
                por(esq if lado == 0 else dir_, c * comp, o, 0.045)
        t = np.arange(int(comp * 0.95)) / T
        baixo = np.sin(2 * np.pi * _nota(notas[0] - 12) * t) * np.minimum(1, t / 0.03) * np.exp(-t * 0.9)
        por(esq, c * comp, baixo, 0.12)
        por(dir_, c * comp, baixo, 0.12)
        padrao = [0, 2, 1, 3, 2, 3, 1, 2]
        for p, q in enumerate(padrao):
            t = np.arange(int(T * 1.4)) / T
            f = _nota(notas[q] + 12)
            o = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 4.2) * np.minimum(1, t / 0.006)
            ini = c * comp + int(p * tempo / 2 * T)
            forca = 0.05 * (1.15 if p % 4 == 0 else 0.85)
            por(esq if p % 2 else dir_, ini, o, forca)
            por(dir_ if p % 2 else esq, ini + int(T * tempo * 0.75), o, forca * 0.38)
    x = np.stack([_filtro(esq, 3800), _filtro(dir_, 3800)], 1)
    sf.write(saida, (x / np.abs(x).max() * 0.7).astype("float32"), T)


def clique():
    t = np.arange(int(T * 0.06)) / T
    return (np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 110) + 0.5 * np.sin(2 * np.pi * 620 * t) * np.exp(-t * 80)).astype("float32")


def passagem():
    n = int(T * 0.75)
    r = np.random.default_rng(3).standard_normal(n)
    x = _filtro(r, 1400) - _filtro(r, 260)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2.4
    x = x * env
    return (x / np.abs(x).max() * 0.6).astype("float32")


def trilha_padrao():
    f = RAIZ / "recursos" / "trilhas" / "padrao.flac"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        gerar_trilha(f)
    return f
