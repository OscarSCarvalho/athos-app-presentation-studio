"""Monta cada cena com HyperFrames e une tudo com FFmpeg."""
import colorsys
import json
import os
import shutil

import numpy as np
import segno
import soundfile as sf
from jinja2 import Environment, FileSystemLoader

from . import trilha
from .comum import (RAIZ, ErroStudio, config, digital, duracao, em_dia, executar, ffmpeg, ler_json, log, marcar,
                    navegador, perfis_video, programa)
from .legendas import blocos, srt
from .voz import tempos_cena

# (entrada da cena seguinte, saída da cena atual) para cada transição.
TRANSICOES = {
    "suave": ({"opacity": 0, "y": 46}, {"opacity": 0}),
    "subir": ({"opacity": 0, "y": 220}, {"opacity": 0, "y": -220}),
    "lado": ({"opacity": 0, "x": 260}, {"opacity": 0, "x": -260}),
    "aproximar": ({"opacity": 0, "scale": 0.8}, {"opacity": 0, "scale": 1.15}),
    "corte": ({}, {}),
}
MOTOR = RAIZ / "motor" / "node_modules"


def _rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def luminancia(h):
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in _rgb(h)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _tom(h, luz, sat=1.0):
    m, _, s = colorsys.rgb_to_hls(*_rgb(h))
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(m, luz, min(1, s * sat)))


def sobre(h):
    return "#0b1020" if luminancia(h) > 0.32 else "#ffffff"


def cores(marca):
    p = marca.get("cor_primaria") or "#1d4ed8"
    s = marca.get("cor_secundaria") or _tom(p, 0.62)
    claro = marca.get("tema") == "claro"
    f1, f2 = (_tom(p, 0.97, 0.6), _tom(p, 0.89, 0.7)) if claro else (_tom(p, 0.075, 0.8), _tom(p, 0.17, 0.8))
    return {"primaria": p, "secundaria": s, "fundo1": f1, "fundo2": f2, "texto": marca.get("cor_texto") or sobre(f2),
            "sobre_primaria": sobre(p), "sobre_secundaria": sobre(s)}


def espaco_legenda(px):
    """Altura reservada embaixo, para a legenda nunca cobrir o aplicativo."""
    return round(px * 1.76) + 34 + 18


def janela(cena, vw, vh, base=110):
    """Posição e tamanho da tela do aplicativo no quadro de 1920x1080."""
    W, H = config()["video"]["largura"], config()["video"]["altura"]
    m = cena.get("moldura", "navegador")
    if m == "cheia":
        return {"moldura": m, "x": 0, "y": 0, "w": W, "h": H, "raio": 0}
    if m == "celular":
        h = H - base - 60
        w = round(h * vw / vh)
        return {"moldura": m, "x": round(W * 0.79 - w / 2), "y": 44, "w": w, "h": h, "raio": 50}
    topo = 120 if cena.get("titulo") else 50
    h = H - topo - base
    w = min(round(h * vw / vh), W - 200)
    h = round(w * vh / vw)
    return {"moldura": m, "x": round((W - w) / 2), "y": topo, "w": w, "h": h, "raio": 22}


def _zoom(area, jan, base, escala):
    x, y, w, h = [v * base for v in area]
    s = escala or max(1.25, min(2.2, 0.62 * jan["w"] / max(w, 1), 0.62 * jan["h"] / max(h, 1)))
    lim = lambda v, tam: max(tam - tam * s, min(0, v))
    return {"x": round(lim(jan["w"] / 2 - (x + w / 2) * s, jan["w"]), 1),
            "y": round(lim(jan["h"] / 2 - (y + h / 2) * s, jan["h"]), 1), "s": round(s, 3)}


def animacoes(eventos, jan, vw, dur):
    """Traduz os eventos da gravação em animações da montagem."""
    base = jan["w"] / vw
    zooms, aneis, ondas, cursor = [], [], [], []
    ordenados = sorted(eventos, key=lambda e: e["t"])
    for i, e in enumerate(ordenados):
        t = e["t"]
        if e["tipo"] == "zoom":
            zooms.append({**_zoom(e["area"], jan, base, e.get("escala")), "t": t})
            fim = t + 0.9 + e["d"]
            prox = [p["t"] for p in ordenados[i + 1:] if p["tipo"] in ("zoom", "voltar_zoom")]
            if (not prox or prox[0] > fim) and fim < dur - 0.6:
                zooms.append({"x": 0, "y": 0, "s": 1, "t": round(fim, 3)})
        elif e["tipo"] == "voltar_zoom":
            zooms.append({"x": 0, "y": 0, "s": 1, "t": t})
        elif e["tipo"] == "destacar":
            x, y, w, h = [v * base for v in e["area"]]
            aneis.append({"x": round(x - 12), "y": round(y - 12), "w": round(w + 24), "h": round(h + 24), "t": t, "d": e["d"]})
        elif e["tipo"] == "clique":
            ondas.append({"x": round(e["x"] * base), "y": round(e["y"] * base), "t": t})
        elif e["tipo"] == "cursor":
            cursor.append({"x0": round(e["de"][0] * base), "y0": round(e["de"][1] * base),
                           "x": round(e["x"] * base), "y": round(e["y"] * base), "t": t, "d": e["d"]})
    return {"zooms": zooms, "aneis": aneis, "ondas": ondas, "cursor": cursor}


def _topicos(cena, voz, entrada, dur):
    itens = cena.get("topicos") or []
    fr = voz["frases"]
    # Com uma frase por tópico no fim da narração, cada tópico entra junto com a sua frase.
    if itens and len(fr) >= len(itens):
        tempos = [entrada + f["inicio"] for f in fr[-len(itens):]]
    else:
        passo = max(0.3, (dur - 2.5) / max(len(itens), 1))
        tempos = [0.8 + i * passo for i in range(len(itens))]
    return [{"texto": t, "t": round(x, 3)} for t, x in zip(itens, tempos)]


def quadros_cena(cena, voz, gravada=0.0):
    """Duração da cena em quadros inteiros, para o som nunca sair do lugar."""
    d, entrada = tempos_cena(cena, voz)
    fps = config()["video"]["fps"]
    return int(np.ceil(round(max(d, gravada) * fps, 3))), entrada


def _entrada_tela(proj, cena):
    """(vídeo, largura, altura, duração, eventos) da gravação ou do arquivo do usuário."""
    if cena.get("arquivo"):
        f = proj / cena["arquivo"]
        from .comum import sondar
        info = sondar(f)
        v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
        if not v:
            raise ErroStudio(f"Cena {cena['id']}: {cena['arquivo']} não é um vídeo.")
        w, h = v["width"], v["height"]
        rot = next((abs(int(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        if rot in (90, 270):
            w, h = h, w
        ev = []
        for d in cena.get("destaques") or []:
            ev.append({"t": float(d["em"]), "tipo": "zoom" if d.get("zoom") else "destacar", "area": d["area"],
                       "d": float(d.get("segundos", 2.5)), "escala": float(d["zoom"]) if d.get("zoom") not in (None, True) else 0})
        return f, w, h, float(info["format"]["duration"]), ev
    f = proj / "gravacoes" / f"{cena['id']}.mp4"
    if not f.exists():
        raise ErroStudio(f"Cena {cena['id']} ainda não foi gravada.")
    g = ler_json(proj / "gravacoes" / f"{cena['id']}.json")
    return f, g["largura"], g["altura"], g["duracao"], g["eventos"]


def montar_cena(proj, roteiro, i, qualidade):
    cenas = roteiro["cenas"]
    cena, c = cenas[i], config()
    voz = ler_json(proj / "audio" / f"{cena['id']}.json")
    fps = c["video"]["fps"]
    perfil = perfis_video()[roteiro["perfil"]]
    marca = roteiro["marca"]
    video, dados, vid_dur, ini = None, {"zooms": [], "aneis": [], "ondas": [], "cursor": []}, 0, 0
    legenda = roteiro.get("legenda_no_video", True)
    base = espaco_legenda(perfil["legenda_px"]) if legenda else 60
    jan = {"moldura": None, "x": 200, "y": 130, "w": 1520, "h": 855, "raio": 0}
    if cena["tipo"] == "tela":
        video, vw, vh, vd, eventos = _entrada_tela(proj, cena)
        ini = float(cena.get("inicio", 0))
        vid_dur = vd - ini
        jan = janela(cena, vw, vh, base)
        n, entrada = quadros_cena(cena, voz, 0 if cena.get("arquivo") else vd)
        if vid_dur < n / fps - 0.1:
            raise ErroStudio(f"Cena {cena['id']}: o vídeo tem {vid_dur:.1f} s, mas a cena precisa de {n / fps:.1f} s. "
                             "Use um vídeo mais longo ou uma narração mais curta.")
        dados = animacoes(eventos, jan, vw, n / fps)
    else:
        n, entrada = quadros_cena(cena, voz)
    dur = round(n / fps, 4)
    escala = float(perfil["escala_texto"])
    fonte = proj / marca["fonte"] if marca.get("fonte") else RAIZ / "recursos" / "fontes" / "inter.woff2"
    logo = proj / marca["logo"] if marca.get("logo") else None
    ctx = {
        "c": cena, "nome": marca["nome"], "W": c["video"]["largura"], "H": c["video"]["altura"], "dur": dur,
        "fonte": "Marca", "arq_fonte": "fonte" + fonte.suffix, "cor": cores(marca), "jan": jan,
        "logo": "logo" + logo.suffix if logo else None, "qr": "qr.png" if cena.get("link") else None,
        "topicos": _topicos(cena, voz, entrada, dur), "anim_ent": TRANSICOES[cenas[i - 1].get("transicao", "suave") if i else "suave"][0],
        "anim_sai": TRANSICOES[cena.get("transicao", "suave")][1],
        "dur_video": round(min(dur, vid_dur), 4), "inicio_video": ini,
        "legendas": blocos(voz, entrada) if legenda else [],
        "leg_px": perfil["legenda_px"], "base": base, **dados,
    }
    modelo = RAIZ / "modelos" / "cena.html.j2"
    amb = Environment(loader=FileSystemLoader(modelo.parent), autoescape=True)
    html = amb.get_template(modelo.name).render(px=lambda v: round(v * escala), **ctx)
    saida = proj / "renders" / f"{cena['id']}-{qualidade}.mp4"
    mk = digital(html, fps, *[x for x in (video, fonte, logo) if x], cena.get("link"))
    if em_dia(saida, mk):
        log.info("  %s: cena reaproveitada", cena["id"])
        return n
    tmp = proj / "renders" / f".{cena['id']}"
    # Fora de %LOCALAPPDATA%: dentro do app do Claude, pastas novas de lá são privadas e o motor não acha os quadros.
    quadros = proj / "renders" / f".{cena['id']}-quadros"
    for x in (tmp, quadros):
        shutil.rmtree(x, ignore_errors=True)
    tmp.mkdir()
    (tmp / "index.html").write_text(html, encoding="utf-8")
    (tmp / "meta.json").write_text(json.dumps({"id": cena["id"], "name": cena["id"]}))
    shutil.copy2(MOTOR / "gsap" / "dist" / "gsap.min.js", tmp)
    shutil.copy2(fonte, tmp / ctx["arq_fonte"])
    if logo:
        shutil.copy2(logo, tmp / ctx["logo"])
    if video:
        if cena.get("arquivo"):
            ffmpeg("-i", video, "-an", "-r", fps, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-c:v", "libx264",
                   "-crf", "14", "-preset", "veryfast", "-g", fps, tmp / "tela.mp4", oque=f"Conversão de {video.name}")
        else:
            shutil.copy2(video, tmp / "tela.mp4")
    if cena.get("link"):
        segno.make(cena["link"], error="m").save(str(tmp / "qr.png"), scale=20, border=1)
    env = {**os.environ, "HYPERFRAMES_BROWSER_PATH": navegador(), "HYPERFRAMES_SKIP_SKILLS": "1", "DO_NOT_TRACK": "1",
           "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1",
           "HYPERFRAMES_EXTRACT_CACHE_DIR": str(quadros)}
    bruto = tmp / "saida.mp4"
    executar([programa("node"), MOTOR / "hyperframes" / "bin" / "hyperframes.mjs", "render", tmp, "-o", bruto, "-f", fps,
              "-q", "draft" if qualidade == "previa" else "delivery", "--quiet", "--no-best-effort"],
             f"Animação da cena {cena['id']}", env=env, cwd=tmp)
    # Mesmo formato exato em todas as cenas, para unir sem recodificar.
    ffmpeg("-i", bruto, "-an", "-vf", f"fps={fps},format=yuv420p", "-frames:v", n, "-c:v", "libx264",
           "-preset", "veryfast" if qualidade == "previa" else "medium", "-crf", "20" if qualidade == "previa" else "16",
           "-g", fps * 2, "-video_track_timescale", "90000", saida, oque=f"Acabamento da cena {cena['id']}")
    for x in (tmp, quadros):
        shutil.rmtree(x, ignore_errors=True)
    marcar(saida, mk)
    log.info("  %s: cena montada (%.1f s)", cena["id"], dur)
    return n


def _por(pista, amostras, inicio, ganho=1.0):
    i = int(round(inicio * trilha.T))
    fim = min(len(pista), i + len(amostras))
    if fim > i:
        pista[i:fim] += amostras[:fim - i] * ganho


def _reamostrar(arq):
    x, sr = sf.read(arq, dtype="float32")
    n = int(round(len(x) * trilha.T / sr))
    # Interpolação espectral: 24 kHz para 48 kHz sem perda audível.
    e = np.fft.rfft(x)
    return (np.fft.irfft(np.pad(e, (0, max(0, n // 2 + 1 - len(e))))[:n // 2 + 1], n) * n / len(x)).astype("float32")


def audio_final(proj, roteiro, quadros):
    """Mistura voz, trilha (que abaixa durante a fala) e efeitos, no volume alvo."""
    a, fps = config()["audio"], config()["video"]["fps"]
    total = sum(quadros) / fps
    voz, fx = (np.zeros(int(np.ceil(total * trilha.T)), "float32") for _ in range(2))
    ganho_fx = 10 ** (a["efeitos_db"] / 20)
    legendas, t = [], 0.0
    for i, (cena, n) in enumerate(zip(roteiro["cenas"], quadros)):
        v = ler_json(proj / "audio" / f"{cena['id']}.json")
        entrada = tempos_cena(cena, v)[1]
        if v["duracao"]:
            _por(voz, _reamostrar(proj / "audio" / f"{cena['id']}.wav"), t + entrada)
        legendas += blocos(v, t + entrada)
        if roteiro.get("efeitos", True):
            if i and roteiro["cenas"][i - 1].get("transicao", "suave") != "corte":
                _por(fx, trilha.passagem(), t - 0.4, ganho_fx)
            if cena["tipo"] == "tela" and not cena.get("arquivo"):
                for e in ler_json(proj / "gravacoes" / f"{cena['id']}.json")["eventos"]:
                    if e["tipo"] == "clique":
                        _por(fx, trilha.clique(), t + e["t"], ganho_fx)
        t += n / fps
    pa = proj / "audio"
    sf.write(pa / "_voz.wav", voz, trilha.T)
    sf.write(pa / "_efeitos.wav", fx, trilha.T)
    tr = roteiro.get("trilha", "padrao")
    tr = {"arquivo": tr} if isinstance(tr, str) else (tr or {"arquivo": "nenhuma"})
    ent = ["-i", pa / "_voz.wav", "-i", pa / "_efeitos.wav"]
    f = "[0]highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-17:TP=-2,aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][chave];[1]aformat=channel_layouts=stereo[e];"
    if tr["arquivo"] in ("nenhuma", None):
        f += "[chave]anullsink;[v][e]amix=2:normalize=0[m]"
    else:
        arq = trilha.trilha_padrao() if tr["arquivo"] == "padrao" else proj / tr["arquivo"]
        if not arq.exists():
            raise ErroStudio(f"Trilha não encontrada: {tr['arquivo']}")
        ent += ["-stream_loop", "-1", "-i", arq]
        vol = float(tr.get("volume_db", a["trilha_db"]))
        f += (f"[2]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},loudnorm=I=-16:TP=-2,aresample=48000,"
              f"volume={vol + 9}dB,afade=t=in:d=1.2,afade=t=out:st={max(0, total - 2.5):.3f}:d=2.5[t];"
              "[t][chave]sidechaincompress=threshold=0.02:ratio=6:attack=60:release=700[tb];[v][tb][e]amix=3:normalize=0[m]")
    saida = pa / "_mistura.wav"
    alvo = f"loudnorm=I={a['lufs']}:TP={a['pico']}:LRA=11"
    # O loudnorm engole o último pedaço do som: o silêncio extra garante a duração exata, cortada em -t.
    folga = "apad=pad_dur=1"
    ffmpeg(*ent, "-filter_complex", f + f";[m]{folga},{alvo}:print_format=json,aresample=48000[s]", "-map", "[s]", "-t", f"{total:.4f}",
           "-c:a", "pcm_s24le", saida, oque="Mixagem")
    r = ffmpeg("-i", saida, "-af", f"{alvo}:print_format=json", "-f", "null", "-", oque="Medição de volume")
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    normal = pa / "_final.wav"
    ffmpeg("-i", saida, "-af", f"{folga},{alvo}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample=48000", "-t", f"{total:.4f}", "-c:a", "pcm_s24le", normal, oque="Ajuste de volume")
    for x in ("_voz.wav", "_efeitos.wav", "_mistura.wav"):
        (pa / x).unlink()
    return normal, legendas


def unir(proj, roteiro, quadros, qualidade):
    lista = proj / "renders" / "lista.txt"
    lista.write_text("ffconcat version 1.0\n" + "\n".join(f"file {c['id']}-{qualidade}.mp4" for c in roteiro["cenas"]))
    som, legendas = audio_final(proj, roteiro, quadros)
    nome = "previa" if qualidade == "previa" else proj.nome
    arq_srt = proj / "legendas" / f"{nome}.srt"
    arq_srt.write_text(srt(legendas), encoding="utf-8")
    saida = proj / "final" / f"{nome}.mp4"
    ffmpeg("-f", "concat", "-i", lista, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
           "-movflags", "+faststart", "-metadata", f"title={roteiro['marca']['nome']}", "-metadata:s:a:0", "language=por", saida, oque="União das cenas")
    if qualidade != "previa":
        shutil.copy2(arq_srt, proj / "final" / f"{nome}.srt")
    log.info("Vídeo pronto: %s (%.1f s)", saida, duracao(saida))
    return saida
