"""Mede o vídeo pronto e gera o relatório de qualidade."""
import json
import re
from datetime import datetime

from .comum import config, ffmpeg, gravar_json, ler_json, sondar
from .legendas import blocos, cps
from .voz import tempos_cena


def _intervalos(texto, nome):
    ini = [float(x) for x in re.findall(rf"{nome}_start: ?([\d.]+)", texto)]
    fim = [float(x) for x in re.findall(rf"{nome}_end: ?([\d.]+)", texto)]
    return list(zip(ini, fim + [None] * (len(ini) - len(fim))))


def conferir(proj, roteiro, video):
    c, itens = config(), []

    def nota(nome, ok, detalhe, grave=True):
        itens.append({"item": nome, "resultado": "ok" if ok else ("falha" if grave else "aviso"), "detalhe": detalhe})

    info = sondar(video)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    W, H, fps = c["video"]["largura"], c["video"]["altura"], c["video"]["fps"]
    nota("Resolução e proporção", (v.get("width"), v.get("height")) == (W, H), f"{v.get('width')}x{v.get('height')}")
    n, d = map(int, v.get("avg_frame_rate", "0/1").split("/"))
    nota("Cadência", abs(n / max(d, 1) - fps) < 0.05, f"{n / max(d, 1):.2f} quadros por segundo")
    nota("Áudio presente", a is not None, a["codec_name"] if a else "sem faixa de áudio")
    dif = abs(float(v.get("duration", dur)) - float(a["duration"])) if a else 0
    nota("Áudio e vídeo com a mesma duração", dif < 0.15, f"diferença de {dif:.2f} s")

    filtros = ["-i", video, "-vf", "scale=640:-2,blackdetect=d=0.3:pix_th=0.06,freezedetect=n=0.0003:d=4"]
    r = ffmpeg(*filtros, "-af", "silencedetect=n=-50dB:d=2.5,ebur128=peak=true", "-f", "null", "-", oque="Leitura completa do vídeo").stderr
    erros = [x for x in r.splitlines() if re.search(r"error|corrupt|invalid", x, re.I)]
    nota("Integridade do arquivo", not erros, erros[0][:160] if erros else "lido do início ao fim sem erros")
    preto = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r)
    nota("Telas vazias", not preto, ", ".join(f"{float(x):.1f} a {float(y):.1f} s" for x, y in preto) or "nenhuma")
    parado = _intervalos(r, "freeze")
    nota("Imagem congelada", not parado, ", ".join(f"a partir de {x:.1f} s" for x, _ in parado) or "nenhuma", grave=False)
    mudo = [(x, y) for x, y in _intervalos(r, "silence") if x < dur - 3]
    nota("Silêncios longos", not mudo, ", ".join(f"a partir de {x:.1f} s" for x, _ in mudo) or "nenhum", grave=False)
    if a:
        res = r[r.rindex("Summary:"):]
        lufs = float(re.search(r"I:\s+(-?[\d.]+)", res)[1])
        pico = re.search(r"Peak:\s+(-?[\d.]+|-inf)", res)
        pico = float(pico[1]) if pico else -99
        nota("Volume geral", abs(lufs - c["audio"]["lufs"]) <= 1.5, f"{lufs:.1f} LUFS (alvo {c['audio']['lufs']})")
        nota("Som sem estouro", pico <= -0.5, f"pico de {pico:.1f} dB")

    t, rapidas, longas, falhas = 0.0, [], [], []
    momentos = []
    for cena in roteiro["cenas"]:
        voz = ler_json(proj / "audio" / f"{cena['id']}.json")
        for b in blocos(voz, tempos_cena(cena, voz)[1]):
            if cps(b) > c["legenda"]["max_cps"] + 3:
                rapidas.append(f"{cena['id']} ({cps(b):.0f} car./s)")
            if len(b["linhas"]) > c["legenda"]["max_linhas"]:
                longas.append(cena["id"])
        g = proj / "gravacoes" / f"{cena['id']}.json"
        if cena["tipo"] == "tela" and not cena.get("arquivo") and g.exists():
            falhas += [f"{cena['id']}: {p}" for p in ler_json(g)["problemas"]]
        f = next((x for x in (proj / "renders").glob(f"{cena['id']}-*.mp4") if video.stem == "previa" and "-previa" in x.name
                  or video.stem != "previa" and "-final" in x.name), None)
        ds = float(sondar(f)["format"]["duration"]) if f else 0
        momentos.append((cena["id"], t + ds * 0.4))
        momentos.append((cena["id"], t + ds * 0.8))
        t += ds
    nota("Sincronia das cenas", abs(t - dur) < 0.3, f"soma das cenas {t:.2f} s, vídeo {dur:.2f} s")
    nota("Ritmo das legendas", not rapidas, ", ".join(dict.fromkeys(rapidas)) or "todas no limite", grave=False)
    nota("Tamanho das legendas", not longas, ", ".join(dict.fromkeys(longas)) or "todas em até 2 linhas")
    nota("Erros do aplicativo na gravação", not falhas, "; ".join(falhas[:4]) or "nenhum", grave=False)
    tr = roteiro.get("trilha", "padrao")
    if isinstance(tr, dict) and tr.get("arquivo") not in ("padrao", "nenhuma"):
        nota("Licença da trilha", bool(tr.get("licenca")), tr.get("licenca") or "informe trilha.licenca no roteiro", grave=False)

    folha = folha_de_quadros(proj, video, momentos)
    rel = {"video": str(video), "data": f"{datetime.now():%d/%m/%Y %H:%M}", "duracao": round(dur, 2),
           "aprovado": all(i["resultado"] != "falha" for i in itens), "itens": itens, "folha": str(folha)}
    gravar_json(proj / "final" / f"qualidade-{video.stem}.json", rel)
    sinal = {"ok": "OK", "aviso": "AVISO", "falha": "FALHA"}
    md = [f"# Relatório de qualidade: {video.name}", "", f"{rel['data']}. Duração {dur:.1f} s. "
          f"Resultado: **{'aprovado' if rel['aprovado'] else 'precisa de correção'}**.", "",
          "| Item | Resultado | Detalhe |", "| --- | --- | --- |"]
    md += [f"| {i['item']} | {sinal[i['resultado']]} | {i['detalhe']} |" for i in itens]
    (proj / "final" / f"qualidade-{video.stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return rel


def folha_de_quadros(proj, video, momentos):
    """Uma imagem com dois quadros de cada cena, para revisão visual."""
    from PIL import Image, ImageDraw
    col, larg, alt = 3, 640, 360
    lin = -(-len(momentos) // col)
    folha = Image.new("RGB", (col * larg, lin * (alt + 30)), "white")
    d = ImageDraw.Draw(folha)
    tmp = proj / "renders" / "_quadro.png"
    for i, (cid, t) in enumerate(momentos):
        ffmpeg("-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={larg}:{alt}", tmp, oque="Extração de quadro")
        x, y = i % col * larg, i // col * (alt + 30)
        with Image.open(tmp) as q:
            folha.paste(q.convert("RGB"), (x, y))
        d.text((x + 8, y + alt + 8), f"{cid}  {t:.1f} s", fill="black")
    tmp.unlink(missing_ok=True)
    saida = proj / "final" / f"quadros-{video.stem}.png"
    folha.save(saida)
    return saida
