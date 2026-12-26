"""Gera a narração por frase. O tempo de cada frase comanda a gravação e as legendas."""
import numpy as np
import soundfile as sf

from . import motores_voz
from .comum import RAIZ, ErroStudio, config, digital, em_dia, gravar_json, ler_yaml, log, marcar
from .pronuncia import dicionario, falar, frases


def perfil_voz(roteiro, cena=None):
    perfis = ler_yaml(RAIZ / "config" / "perfis_voz.yaml")
    escolha = (cena or {}).get("voz") or roteiro.get("voz", "feminina")
    ajuste = {}
    if isinstance(escolha, dict):
        ajuste, escolha = {k: v for k, v in escolha.items() if k != "perfil"}, escolha.get("perfil", "feminina")
    if escolha not in perfis:
        raise ErroStudio(f"Voz '{escolha}' desconhecida. Opções: {', '.join(perfis)}")
    p = {**perfis[escolha], **ajuste}
    if cena and cena.get("velocidade"):
        p["velocidade"] = float(cena["velocidade"])
    return p


def _aparar(a, taxa, limiar=0.004):
    forte = np.flatnonzero(np.abs(a) > limiar)
    if not len(forte):
        raise ErroStudio("O motor de voz devolveu áudio em silêncio.")
    folga = int(taxa * 0.03)
    return a[max(0, forte[0] - folga): forte[-1] + folga]


def gerar_cena(proj, roteiro, cena):
    """Devolve {'duracao', 'frases': [{'texto','inicio','fim'}]} e salva audio/<id>.wav."""
    saida, tempos = proj / "audio" / f"{cena['id']}.wav", proj / "audio" / f"{cena['id']}.json"
    if not (cena.get("narracao") or "").strip():
        saida.unlink(missing_ok=True)
        dados = {"duracao": 0.0, "frases": []}
        gravar_json(tempos, dados)
        return dados
    p = perfil_voz(roteiro, cena)
    extra = ler_yaml(proj / "pronuncia.yaml") if (proj / "pronuncia.yaml").exists() else {}
    marca = digital(cena["narracao"], p, dicionario(extra))
    if em_dia(saida, marca) and tempos.exists():
        from .comum import ler_json
        log.info("  %s: narração reaproveitada", cena["id"])
        return ler_json(tempos)
    motor = motores_voz.carregar(p["motor"])
    pedacos, linhas, t, taxa = [], [], 0.0, None
    lista = frases(cena["narracao"])
    for i, frase in enumerate(lista):
        a, taxa = motor.sintetizar(falar(frase, extra), p["voz"], float(p["velocidade"]))
        a = _aparar(np.asarray(a, dtype="float32").reshape(-1), taxa)
        linhas.append({"texto": frase, "inicio": round(t, 3), "fim": round(t + len(a) / taxa, 3)})
        pedacos.append(a)
        t += len(a) / taxa
        if i < len(lista) - 1:
            pausa = np.zeros(int(taxa * float(p["pausa"])), "float32")
            pedacos.append(pausa)
            t += len(pausa) / taxa
    sf.write(saida, np.concatenate(pedacos), taxa)
    dados = {"duracao": round(t, 3), "frases": linhas}
    gravar_json(tempos, dados)
    marcar(saida, marca)
    log.info("  %s: narração de %.1f s", cena["id"], t)
    return dados


def tempos_cena(cena, voz):
    """Duração total da cena e o instante em que a fala começa."""
    c = config()["cena"]
    if not voz["duracao"]:
        return float(cena.get("duracao", 4)), 0.0
    return max(float(cena.get("duracao", 0)), c["entrada"] + voz["duracao"] + c["saida"]), c["entrada"]
