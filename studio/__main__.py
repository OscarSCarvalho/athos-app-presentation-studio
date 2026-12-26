"""Comandos do estúdio. Uso: python -m studio <comando> <produção> [opções]"""
import argparse
import logging
import os
import re
import shutil
import sys

from .comum import (RAIZ, ErroStudio, Projeto, config, digital, gravar_json, ler_json, ler_yaml, log, navegador,
                    pasta_producoes, perfis_video)


def _ambiente():
    f = pasta_producoes() / ".env"
    if f.exists():
        for linha in f.read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def c_diagnostico(a):
    """Confere se tudo está instalado e funcionando."""
    from .motores_voz import kokoro
    ruins = 0

    def teste(nome, f):
        nonlocal ruins
        try:
            log.info("OK     %s: %s", nome, f())
        except Exception as e:
            ruins += 1
            log.info("FALTA  %s: %s", nome, str(e).splitlines()[0])

    def ver(p, *args):
        from .comum import executar, programa
        return executar([programa(p), *args], p).stdout.splitlines()[0][:70]

    def voz():
        x, sr = kokoro.sintetizar("Teste de narração em português.", "pf_dora", 1.0)
        if len(x) / sr < 1:
            raise ErroStudio("áudio curto demais")
        return f"{len(x) / sr:.1f} s de fala gerados, vozes {', '.join(kokoro.vozes())}"

    def node():
        v = ver("node", "--version")
        if tuple(map(int, v.lstrip("v").split(".")[:2])) < (22, 19):
            raise ErroStudio(f"{v} é antigo; instale o Node.js 22.19 ou mais novo")
        return v

    def nav():
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=navegador())
            v = b.version
            b.close()
        return f"Chromium {v}"

    def anim():
        p = RAIZ / "motor/node_modules/hyperframes/package.json"
        if not p.exists():
            raise ErroStudio("não instalado")
        return ler_json(p)["version"]

    teste("Python", lambda: sys.version.split()[0])
    teste("FFmpeg", lambda: ver("ffmpeg", "-version"))
    teste("FFprobe", lambda: ver("ffprobe", "-version"))
    teste("Node.js", node)
    teste("HyperFrames", anim)
    teste("Navegador de gravação", nav)
    teste("Kokoro", voz)
    teste("Pasta de produções", lambda: (pasta_producoes().mkdir(parents=True, exist_ok=True), pasta_producoes())[1])
    if ruins:
        raise ErroStudio(f"{ruins} item(ns) com problema. Rode o instalador novamente.")
    log.info("Tudo pronto para produzir.")


def c_novo(a):
    """Cria uma produção a partir de um modelo de roteiro."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", a.producao):
        raise ErroStudio("Use só letras minúsculas, números, hífen e sublinhado no nome da produção.")
    p = pasta_producoes() / a.producao
    if (p / "roteiro.yaml").exists():
        raise ErroStudio(f"A produção já existe: {p}")
    if a.perfil not in perfis_video():
        raise ErroStudio(f"Perfil inválido. Opções: {', '.join(perfis_video())}")
    p.mkdir(parents=True, exist_ok=True)
    t = (RAIZ / "modelos/roteiros" / f"{a.perfil}.yaml").read_text(encoding="utf-8")
    (p / "roteiro.yaml").write_text(t.replace("https://exemplo.com", a.url or "https://exemplo.com"), encoding="utf-8")
    Projeto(a.producao)
    log.info("Produção criada: %s", p)


def c_explorar(a):
    """Mapeia telas do aplicativo, ou identifica uma pasta ou APK."""
    from . import explorar
    if a.pasta or a.apk:
        r = explorar.explorar_pasta(a.pasta) if a.pasta else explorar.explorar_apk(a.apk)
        if a.producao:
            gravar_json(Projeto(a.producao) / "analise" / "origem.json", r)
        for k, v in r.items():
            log.info("%s: %s", k, v)
        return
    if not a.producao:
        raise ErroStudio("Informe a produção, --pasta ou --apk.")
    p = Projeto(a.producao)
    r = explorar.explorar_url(p, p.roteiro, a.limite)
    log.info("%d telas em %s. Tecnologias: %s. Cores: %s", len(r["telas"]), p / "analise", ", ".join(r["tecnologias"]) or "não identificadas",
             ", ".join(r["cores"]))
    for x in r["limitacoes"]:
        log.warning("Limitação: %s", x)


def c_entrar(a):
    """Abre o aplicativo para fazer login uma vez."""
    from .gravar import entrar
    p = Projeto(a.producao)
    entrar(p, p.roteiro)


def c_validar(a):
    """Confere o roteiro e gera o storyboard para leitura."""
    from .roteiro import storyboard, validar
    p = Projeto(a.producao)
    erros, avisos = validar(p.roteiro, p.pasta)
    for x in erros:
        log.info("ERRO   %s", x)
    for x in avisos:
        log.info("AVISO  %s", x)
    if erros:
        raise ErroStudio(f"{len(erros)} erro(s) no roteiro.")
    (p / "roteiro.md").write_text(storyboard(p.roteiro), encoding="utf-8")
    log.info("Roteiro válido. Leitura em %s", p / "roteiro.md")


def c_aprovar(a):
    """Registra a aprovação do usuário para o roteiro ou a prévia."""
    p = Projeto(a.producao)
    if a.oque == "roteiro":
        from .roteiro import carregar_valido
        carregar_valido(p)
        p.salvar_estado(aprovado_roteiro=p.estado()["versao"])
    else:
        v = p / "final" / "previa.mp4"
        if not v.exists():
            raise ErroStudio("Ainda não há prévia para aprovar.")
        p.salvar_estado(aprovada_previa=digital(p / "roteiro.yaml"))
    log.info("Aprovação registrada: %s", a.oque)


def _exigir_roteiro(p):
    from .roteiro import carregar_valido
    r = carregar_valido(p)
    if not p.estado().get("aprovado_roteiro"):
        raise ErroStudio("O roteiro ainda não foi aprovado pelo usuário. Depois do sim, rode: aprovar " + p.nome + " roteiro")
    return r


def _voz(p, r, ids=None):
    from .roteiro import escolher
    from .voz import gerar_cena
    log.info("Narração")
    return {c["id"]: gerar_cena(p, r, c) for c in escolher(r, ids)}


def _gravar(p, r, ids=None, refazer=False):
    from .gravar import gravar_cena
    from .montar import quadros_cena
    from .roteiro import escolher
    log.info("Gravação")
    for c in escolher(r, ids):
        if c["tipo"] == "tela" and c.get("url"):
            voz = ler_json(p / "audio" / f"{c['id']}.json")
            n, entrada = quadros_cena(c, voz)
            gravar_cena(p, r, c, voz, n / config()["video"]["fps"], entrada, refazer)


def c_voz(a):
    """Gera só a narração (todas as cenas ou as indicadas)."""
    from .roteiro import carregar_valido
    p = Projeto(a.producao)
    _voz(p, carregar_valido(p), a.cena)


def c_gravar(a):
    """Gera narração e grava as cenas."""
    p = Projeto(a.producao)
    r = _exigir_roteiro(p)
    _voz(p, r, a.cena)
    _gravar(p, r, a.cena, a.refazer)


def _produzir(p, r, qualidade, refazer=()):
    from . import montar, qualidade as q
    _voz(p, r)
    if refazer:
        _gravar(p, r, refazer, True)
    _gravar(p, r)
    log.info("Montagem")
    quadros = [montar.montar_cena(p, r, i, qualidade) for i in range(len(r["cenas"]))]
    video = montar.unir(p, r, quadros, qualidade)
    log.info("Controle de qualidade")
    rel = q.conferir(p, r, video)
    for i in rel["itens"]:
        if i["resultado"] != "ok":
            log.warning("  %s: %s (%s)", i["resultado"].upper(), i["item"], i["detalhe"])
    log.info("Resultado: %s. Quadros para revisão: %s", "aprovado" if rel["aprovado"] else "precisa de correção", rel["folha"])
    if not rel["aprovado"]:
        raise ErroStudio("O vídeo não passou no controle de qualidade. Veja o relatório em final/.")


def c_previa(a):
    """Produz a prévia completa. Só refaz o que mudou."""
    p = Projeto(a.producao)
    _produzir(p, _exigir_roteiro(p), "previa", a.refazer or ())


def c_final(a):
    """Produz a versão final em qualidade máxima, depois da prévia aprovada."""
    p = Projeto(a.producao)
    r = _exigir_roteiro(p)
    if p.estado().get("aprovada_previa") != digital(p / "roteiro.yaml"):
        raise ErroStudio("A prévia deste roteiro ainda não foi aprovada pelo usuário. Depois do sim, rode: aprovar " + p.nome + " previa")
    _produzir(p, r, "final")


def c_situacao(a):
    """Mostra o que já foi feito em cada cena."""
    p = Projeto(a.producao)
    e = p.estado()
    log.info("Produção %s, roteiro versão %s", p.nome, e.get("versao", 0))
    log.info("Roteiro aprovado: %s. Prévia aprovada: %s", "sim" if e.get("aprovado_roteiro") else "não",
             "sim" if e.get("aprovada_previa") == digital(p / "roteiro.yaml") else "não")
    for c in p.roteiro.get("cenas") or []:
        def s(x):
            return "feito" if (p / x).exists() else "falta"
        tela = c["tipo"] == "tela" and c.get("url")
        log.info("  %-24s voz %s | gravação %s | prévia %s | final %s", c["id"], s(f"audio/{c['id']}.wav") if c.get("narracao") else "-",
                 s(f"gravacoes/{c['id']}.mp4") if tela else "-", s(f"renders/{c['id']}-previa.mp4"), s(f"renders/{c['id']}-final.mp4"))


def c_vozes(a):
    """Gera uma amostra de cada voz para escolha."""
    import soundfile as sf

    from . import motores_voz
    from .pronuncia import falar
    destino = pasta_producoes() / "amostras-de-voz"
    destino.mkdir(parents=True, exist_ok=True)
    for nome, v in ler_yaml(RAIZ / "config/perfis_voz.yaml").items():
        x, sr = motores_voz.carregar(v["motor"]).sintetizar(falar(a.texto), v["voz"], v["velocidade"])
        sf.write(destino / f"{nome}.wav", x, sr)
        log.info("%s: %s", nome, destino / f"{nome}.wav")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio", description="Athos App Presentation Studio")
    sub = ap.add_subparsers(dest="comando", required=True)

    def cmd(nome, f, producao=True):
        s = sub.add_parser(nome, help=f.__doc__)
        s.set_defaults(f=f)
        if producao:
            s.add_argument("producao")
        return s

    cmd("diagnostico", c_diagnostico, False)
    s = cmd("vozes", c_vozes, False)
    s.add_argument("--texto", default="Imagine ter tudo o que a sua equipe precisa em um só lugar. Baixe agora e comece hoje mesmo!")
    s = cmd("novo", c_novo)
    s.add_argument("--perfil", default="lancamento")
    s.add_argument("--url")
    s = cmd("explorar", c_explorar, False)
    s.add_argument("producao", nargs="?")
    s.add_argument("--limite", type=int, default=15)
    s.add_argument("--pasta")
    s.add_argument("--apk")
    cmd("entrar", c_entrar)
    cmd("validar", c_validar)
    cmd("aprovar", c_aprovar).add_argument("oque", choices=["roteiro", "previa"])
    cmd("voz", c_voz).add_argument("--cena", nargs="+")
    s = cmd("gravar", c_gravar)
    s.add_argument("--cena", nargs="+")
    s.add_argument("--refazer", action="store_true")
    cmd("previa", c_previa).add_argument("--refazer", nargs="+", metavar="CENA", help="grava de novo estas cenas")
    cmd("final", c_final)
    cmd("situacao", c_situacao)
    a = ap.parse_args(argv)

    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    log.setLevel(logging.DEBUG)
    if not any(type(h) is logging.StreamHandler for h in log.handlers):
        h = logging.StreamHandler(sys.stdout)
        h.setLevel(logging.INFO)
        h.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(h)
    logging.getLogger("phonemizer").setLevel(logging.ERROR)
    try:
        _ambiente()
        a.f(a)
        return 0
    except ErroStudio as e:
        log.error("PROBLEMA: %s", e)
        return 1
    except Exception as e:
        log.debug("detalhe", exc_info=True)
        log.error("ERRO INESPERADO: %s: %s. Detalhes em execucao.log da produção.", type(e).__name__, e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
