"""Kokoro-82M local, em CPU."""
from functools import lru_cache

from ..comum import RAIZ, ErroStudio

PASTA = RAIZ / "recursos" / "kokoro"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
ARQUIVOS = {"kokoro-v1.0.onnx": 325532387, "voices-v1.0.bin": 28214398}


def instalado():
    return all((PASTA / n).exists() and (PASTA / n).stat().st_size == t for n, t in ARQUIVOS.items())


@lru_cache(1)
def _modelo():
    if not instalado():
        raise ErroStudio("O modelo do Kokoro não está completo. Rode o instalador novamente.")
    from kokoro_onnx import Kokoro
    return Kokoro(*(str(PASTA / n) for n in ARQUIVOS))


def vozes():
    return [v for v in _modelo().get_voices() if v.startswith("p")]


def sintetizar(texto, voz, velocidade):
    if voz not in vozes():
        raise ErroStudio(f"A voz '{voz}' não existe. Vozes brasileiras: {', '.join(vozes())}")
    return _modelo().create(texto, voice=voz, speed=velocidade, lang="pt-br")
