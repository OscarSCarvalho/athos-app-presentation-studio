"""Grava o aplicativo real com o Playwright, uma cena por arquivo.

O cursor e os destaques não entram na gravação: são anotados em eventos.json e
desenhados na montagem, com movimento suave e nitidez total.
"""
import os
import re
import shutil
import time
from contextlib import contextmanager
from urllib.parse import urljoin

from playwright.sync_api import Error as ErroPlaywright
from playwright.sync_api import sync_playwright

from .comum import ErroStudio, config, digital, em_dia, ffmpeg, gravar_json, log, marcar, navegador, perfis_video
from .seguranca import conferir_clique, mascarar, procurar

ESTILO = """input[type=password]{filter:blur(8px)!important}
*{caret-color:transparent!important}::-webkit-scrollbar{display:none!important}
%s"""

UA_CELULAR = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/142.0.0.0 Mobile Safari/537.36")

# Texto que aparece na área visível, inclusive o digitado em campos, sem o que está desfocado.
TEXTO_VISIVEL = """() => {
  const fora = e => { const r = e.getBoundingClientRect(); return !r.width || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth };
  const borrado = e => { for (; e; e = e.parentElement) if (getComputedStyle(e).filter.includes('blur')) return true; return false };
  const s = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const e = w.currentNode.parentElement;
    if (e && !['SCRIPT','STYLE','NOSCRIPT'].includes(e.tagName) && w.currentNode.data.trim() && !fora(e) && e.checkVisibility() && !borrado(e)) s.push(w.currentNode.data) }
  document.querySelectorAll('input,textarea').forEach(e => { if (e.value && e.type !== 'hidden' && !fora(e) && !borrado(e)) s.push(e.value) });
  return s.join('\\n') }"""


def medidas(cena, roteiro=None):
    """Tamanho da janela gravada. O perfil e o campo app.janela podem mudar o padrão."""
    g = config()["gravacao"]
    if cena.get("moldura") == "celular":
        return g["celular"]
    r = roteiro or {}
    ajuste = {**(perfis_video().get(r.get("perfil"), {}).get("gravacao") or {}), **((r.get("app") or {}).get("janela") or {})}
    return {**{k: g[k] for k in ("largura", "altura", "escala")}, **ajuste}


@contextmanager
def abrir(roteiro, pasta, m, visivel=False):
    app = roteiro.get("app") or {}
    sessao = pasta / "sessao.json"
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not visivel, executable_path=None if visivel else navegador(),
                              args=[f"--force-device-scale-factor={1 if visivel else m['escala']}",
                                    f"--window-size={m['largura']},{m['altura']}", "--hide-scrollbars"])
        op = dict(no_viewport=True, locale=app.get("idioma", "pt-BR"), timezone_id="America/Sao_Paulo")
        if m["largura"] < 600:
            op.update(user_agent=UA_CELULAR, has_touch=True)
        if sessao.exists():
            op["storage_state"] = str(sessao)
        ctx = b.new_context(**op)
        ctx.set_default_timeout(config()["gravacao"]["limite_acao"] * 1000)
        if not visivel:
            borrar = "".join(f"{s}{{filter:blur(8px)!important}}" for s in app.get("desfocar") or [])
            css = (ESTILO % borrar).replace("`", "")
            ctx.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>{{const s=document.createElement('style');"
                                f"s.textContent=`{css}`;document.head.appendChild(s)}})")
            bloqueados = set(config()["seguranca"]["bloquear_metodos"]) - set(app.get("permitir_metodos") or [])

            def filtro(rota):
                if rota.request.method in bloqueados:
                    log.warning("  requisição %s bloqueada: %s", rota.request.method, rota.request.url.split("?")[0])
                    rota.abort()
                else:
                    rota.fallback()
            ctx.route("**/*", filtro)
        try:
            yield ctx
        finally:
            b.close()


def segredo(texto):
    """${NOME} vem do ambiente ou do arquivo .env da pasta de produções, nunca do roteiro."""
    def troca(m):
        v = os.environ.get(m[1])
        if v is None:
            raise ErroStudio(f"Defina {m[1]} no arquivo .env da pasta de produções.")
        return v
    return re.sub(r"\$\{(\w+)\}", troca, str(texto))


class Gravador:
    def __init__(self, pagina, m, roteiro, cena, frases, entrada):
        self.p, self.m, self.cena = pagina, m, cena
        self.app = roteiro.get("app") or {}
        self.frases, self.entrada = frases, entrada
        self.eventos, self.quadros, self.t0 = [], [], None
        self.xy = (m["largura"] * 0.94, m["altura"] * 0.9)

    @property
    def t(self):
        return time.time() - self.t0 if self.t0 else 0.0

    def dormir(self, s):
        """Espera conferindo a tela, porque o conteúdo pode chegar depois do clique."""
        fim = time.time() + s
        while (falta := fim - time.time()) > 0:
            self.p.wait_for_timeout(min(falta, 0.5) * 1000)
            if self.t0:
                self.conferir_dados()

    def alvo(self, seletor):
        """Aceita texto visível ("Entrar") ou seletor CSS ("css=#botao")."""
        s = str(seletor)
        if s.startswith(("css=", "xpath=")):
            loc = self.p.locator(s)
        else:
            exato = self.p.get_by_text(s, exact=True).or_(self.p.get_by_role("button", name=s, exact=True)).or_(
                self.p.get_by_label(s, exact=True)).or_(self.p.get_by_placeholder(s, exact=True))
            loc = exato if exato.count() else self.p.get_by_text(s)
        loc = loc.locator("visible=true").first
        try:
            loc.wait_for(state="visible")
        except ErroPlaywright:
            raise ErroStudio(f"Cena {self.cena['id']}: não encontrei \"{s}\" na tela.")
        return loc

    def caixa(self, loc):
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        return [round(b[k], 1) for k in ("x", "y", "width", "height")]

    def mover(self, x, y, duracao=0.6):
        self.eventos.append({"t": round(self.t, 3), "tipo": "cursor", "de": list(self.xy), "x": x, "y": y, "d": duracao})
        (x0, y0), ini = self.xy, time.time()
        while (k := (time.time() - ini) / duracao) < 1:
            k = k * k * (3 - 2 * k)
            self.p.mouse.move(x0 + (x - x0) * k, y0 + (y - y0) * k)
            self.p.wait_for_timeout(16)
        self.p.mouse.move(x, y)
        self.xy = (x, y)

    def rolar_para(self, y, duracao):
        self.p.evaluate("""([y,ms]) => new Promise(fim => {
          const raiz = document.scrollingElement;
          let el = raiz;
          if (raiz.scrollHeight <= innerHeight + 4) el = [...document.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 40 &&
            /auto|scroll/.test(getComputedStyle(e).overflowY)).sort((a,b) => b.clientHeight*b.clientWidth - a.clientHeight*a.clientWidth)[0] || raiz;
          const de = el.scrollTop, ate = Math.max(0, Math.min(el.scrollHeight - el.clientHeight, de + y)), ini = performance.now();
          el.style.scrollBehavior = 'auto';
          (function passo(a) { const k = Math.min(1, Math.max(0, (a - ini) / ms)); el.scrollTop = de + (ate - de) * k*k*(3-2*k);
            k < 1 ? requestAnimationFrame(passo) : fim() })(ini) })""", [y, duracao * 1000])

    def fazer(self, a):
        permitir = bool(a.get("permitir"))
        if "ir" in a:
            self.visitar(a["ir"])
        elif "clicar" in a:
            loc = self.alvo(a["clicar"])
            rotulo = loc.evaluate("e => { const b = e.closest('button,a,[role=button]') || e; return b.innerText || b.value || b.ariaLabel || '' }")
            conferir_clique(f"{rotulo} {a['clicar'] if not str(a['clicar']).startswith(('css=', 'xpath=')) else ''}", permitir)
            x, y, w, h = self.caixa(loc)
            if self.t0:
                self.mover(x + w / 2, y + h / 2)
                self.eventos.append({"t": round(self.t, 3), "tipo": "clique", "x": x + w / 2, "y": y + h / 2})
                self.p.mouse.click(x + w / 2, y + h / 2)
            else:
                loc.click()
        elif "digitar" in a:
            d = a["digitar"]
            loc = self.alvo(d["em"])
            if self.t0:
                x, y, w, h = self.caixa(loc)
                self.mover(x + min(w / 2, 160), y + h / 2)
                self.eventos.append({"t": round(self.t, 3), "tipo": "clique", "x": x + min(w / 2, 160), "y": y + h / 2})
            loc.click()
            loc.press_sequentially(segredo(d["texto"]), delay=60 if self.t0 else 0)
        elif "tecla" in a:
            self.p.keyboard.press(a["tecla"])
        elif "rolar" in a:
            self.rolar_para(float(a["rolar"]), float(a.get("segundos", 1.6)))
        elif "rolar_ate" in a:
            b = self.alvo(a["rolar_ate"]).bounding_box()
            self.rolar_para(b["y"] + b["height"] / 2 - self.m["altura"] / 2, float(a.get("segundos", 1.6)))
        elif "mover" in a:
            x, y, w, h = self.caixa(self.alvo(a["mover"]))
            self.mover(x + w / 2, y + h / 2)
        elif "destacar" in a or "zoom" in a:
            tipo = "destacar" if "destacar" in a else "zoom"
            area = self.caixa(self.alvo(a[tipo]))
            self.eventos.append({"t": round(self.t, 3), "tipo": tipo, "area": area, "d": float(a.get("segundos", 2.5)),
                                 "escala": float(a.get("escala", 0))})
        elif "voltar_zoom" in a:
            self.eventos.append({"t": round(self.t, 3), "tipo": "voltar_zoom"})
        elif "esperar" in a:
            self.dormir(float(a["esperar"]))

    def endereco(self, url):
        return urljoin(self.app.get("url", ""), url)

    def visitar(self, url):
        r = self.p.goto(self.endereco(url), wait_until="load")
        if r and r.status >= 400:
            raise ErroStudio(f"Cena {self.cena['id']}: o endereço {self.endereco(url)} respondeu com erro {r.status}.")

    def conferir_dados(self):
        achados = procurar(self.p.evaluate(TEXTO_VISIVEL), self.app.get("dados_ficticios") or [])
        if achados:
            lista = ", ".join(f"{n} {mascarar(v)}" for n, v in achados[:5])
            raise ErroStudio(f"Cena {self.cena['id']}: há dados pessoais na tela ({lista}). Use uma conta de demonstração, "
                             "desfoque o elemento em app.desfocar, ou liste o valor em app.dados_ficticios se ele for inventado.")

    def quadro(self, q):
        self.quadros.append((q["timestamp"] / 1000, q["data"]))

    def executar(self, duracao):
        g = config()["gravacao"]
        self.visitar(self.cena["url"])
        try:
            self.p.wait_for_load_state("networkidle", timeout=5000)
        except ErroPlaywright:
            pass  # aplicativos com conexão permanente nunca ficam ociosos
        for a in self.cena.get("preparar") or []:
            self.fazer(a)
        self.dormir(g["espera_carregar"])
        self.conferir_dados()
        self.p.mouse.move(*self.xy)
        tam = {"width": int(self.m["largura"] * self.m["escala"]), "height": int(self.m["altura"] * self.m["escala"])}
        self.p.screencast.start(on_frame=self.quadro, quality=95, size=tam)
        self.t0 = time.time()
        # Força a pintura do primeiro quadro em páginas paradas.
        self.p.evaluate("() => new Promise(f => { document.documentElement.style.outline='1px solid transparent'; requestAnimationFrame(() => requestAnimationFrame(f)) })")
        for a in self.cena.get("acoes") or []:
            if a.get("frase"):
                n = int(a["frase"])
                if n > len(self.frases):
                    raise ErroStudio(f"Cena {self.cena['id']}: a ação cita a frase {n}, mas a narração tem {len(self.frases)}.")
                self.dormir(self.entrada + self.frases[n - 1]["inicio"] - self.t)
            elif a.get("em") is not None:
                self.dormir(float(a["em"]) - self.t)
            self.fazer(a)
            self.conferir_dados()
        fim_acoes = self.t
        total = max(duracao, fim_acoes + 0.6)
        self.dormir(total - self.t)
        self.conferir_dados()
        self.p.screencast.stop()
        return total


def _montar_video(quadros, t0, total, saida, pasta):
    """Converte quadros com horário real em vídeo de cadência constante."""
    if not quadros:
        raise ErroStudio("O navegador não entregou imagens. Rode o diagnóstico.")
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True)
    fps = config()["video"]["fps"]
    quadros = sorted(quadros, key=lambda q: q[0])
    linhas, i = ["ffconcat version 1.0"], 0
    usados = {}
    for n in range(round(total * fps)):
        while i + 1 < len(quadros) and quadros[i + 1][0] - t0 <= n / fps:
            i += 1
        usados[i] = usados.get(i, 0) + 1
    for k, vezes in usados.items():
        (pasta / f"{k:05}.jpg").write_bytes(quadros[k][1])
        linhas += [f"file {k:05}.jpg", f"duration {vezes / fps:.6f}"]
    linhas.append(linhas[-2])
    (pasta / "lista.txt").write_text("\n".join(linhas))
    ffmpeg("-f", "concat", "-i", pasta / "lista.txt", "-vf", f"fps={fps},scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-g", fps,
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", saida, oque="Montagem da gravação")
    shutil.rmtree(pasta, ignore_errors=True)
    return len(usados)


def marca_gravacao(roteiro, cena, voz, duracao):
    app = roteiro.get("app") or {}
    return digital({k: cena.get(k) for k in ("url", "preparar", "acoes", "moldura")}, app, medidas(cena, roteiro),
                   [f["inicio"] for f in voz["frases"]], round(duracao, 2), config()["gravacao"])


def gravar_cena(proj, roteiro, cena, voz, duracao, entrada, refazer=False):
    saida, ev = proj / "gravacoes" / f"{cena['id']}.mp4", proj / "gravacoes" / f"{cena['id']}.json"
    marca = marca_gravacao(roteiro, cena, voz, duracao)
    if not refazer and em_dia(saida, marca) and ev.exists():
        log.info("  %s: gravação reaproveitada", cena["id"])
        return
    m = medidas(cena, roteiro)
    problemas = []
    with abrir(roteiro, proj.pasta, m) as ctx:
        pag = ctx.new_page()
        pag.on("pageerror", lambda e: problemas.append(f"erro na página: {str(e)[:200]}"))
        pag.on("response", lambda r: problemas.append(f"resposta {r.status}: {r.url.split('?')[0]}") if r.status >= 500 else None)
        g = Gravador(pag, m, roteiro, cena, voz["frases"], entrada)
        try:
            total = g.executar(duracao)
        except ErroPlaywright as e:
            pag.screenshot(path=proj / "gravacoes" / f"{cena['id']}-erro.png")
            raise ErroStudio(f"Cena {cena['id']}: a gravação parou. {str(e).splitlines()[0]} "
                             f"Veja gravacoes/{cena['id']}-erro.png")
    n = _montar_video(g.quadros, g.t0, total, saida, proj / "gravacoes" / f".{cena['id']}")
    gravar_json(ev, {"duracao": round(total, 3), "largura": m["largura"], "altura": m["altura"],
                     "quadros": n, "eventos": g.eventos, "problemas": problemas})
    marcar(saida, marca)
    log.info("  %s: %.1f s gravados%s", cena["id"], total, f", {len(problemas)} aviso(s)" if problemas else "")


def entrar(proj, roteiro):
    """Abre o aplicativo para o usuário fazer login uma vez. Nada é gravado."""
    m = medidas({})
    with abrir(roteiro, proj.pasta, m, visivel=True) as ctx:
        pag = ctx.new_page()
        pag.goto((roteiro.get("app") or {})["url"])
        log.info("Faça login na janela que abriu. Quando terminar, feche a aba do aplicativo.")
        ultimo = None
        while not pag.is_closed():
            try:
                ultimo = ctx.storage_state()
                pag.wait_for_timeout(1000)
            except ErroPlaywright:
                break
        if not ultimo:
            raise ErroStudio("Não consegui salvar a sessão. Tente de novo.")
        gravar_json(proj / "sessao.json", ultimo)
        log.info("Sessão salva. Ela fica só neste computador.")
