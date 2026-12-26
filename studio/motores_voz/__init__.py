"""Motores de voz.

Para adicionar um motor, crie studio/motores_voz/<nome>.py com a função:

    sintetizar(texto, voz, velocidade) -> (amostras float32 mono, taxa)

e use motor: <nome> em config/perfis_voz.yaml.
"""
import importlib

from ..comum import ErroStudio


def carregar(nome):
    try:
        m = importlib.import_module(f"{__name__}.{nome}")
    except ModuleNotFoundError as e:
        raise ErroStudio(f"Motor de voz '{nome}' indisponível: {e}")
    if not hasattr(m, "sintetizar"):
        raise ErroStudio(f"O motor de voz '{nome}' não tem a função sintetizar.")
    return m
