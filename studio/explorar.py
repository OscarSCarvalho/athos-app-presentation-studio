"""Percorre o aplicativo sem alterar nada e registra o que existe de verdade."""
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import urldefrag, urlparse

from playwright.sync_api import Error as ErroPlaywright

from .comum import ErroStudio, gravar_json, log
from .gravar import abrir, medidas

LER = r"""() => {
  const v = e => e.checkVisibility() && e.getBoundingClientRect().width > 0;
  const t = s => [...document.querySelectorAll(s)].filter(v).map(e => (e.innerText || e.ariaLabel || e.placeholder || e.value || '').trim().replace(/\s+/g,' ')).filter(x => x && x.length < 90);
  const cor = e => { const c = getComputedStyle(e).backgroundColor.match(/[\d.]+/g); if (!c || c[3] === '0') return null;
    const [r,g,b] = c.map(Number), M = Math.max(r,g,b), m = Math.min(r,g,b); return M - m > 40 ? '#' + [r,g,b].map(x => Math.round(x).toString(16).padStart(2,'0')).join('') : null };
  const g = window, h = document.documentElement.outerHTML;
  const tec = { 'Next.js': g.__NEXT_DATA__ || h.includes('/_next/'), 'Nuxt': g.__NUXT__, 'React': [...document.querySelectorAll('body *')].slice(0,400).some(e => Object.keys(e).some(k => k.startsWith('__react'))),
    'Vue': document.querySelector('[data-v-app]') || g.__VUE__, 'Angular': document.querySelector('[ng-version]'), 'Svelte': /svelte-\w{5}/.test(h), 'Flutter Web': document.querySelector('flt-glass-pane,flutter-view'),
    'WordPress': h.includes('/wp-content/'), 'Ionic': document.querySelector('ion-app'), 'Tailwind CSS': /class="[^"]*\b(px-\d|flex-col|text-gray-)/.test(h), 'Bootstrap': /class="[^"]*\b(btn-primary|col-md-)/.test(h) };
  return { titulo: document.title, descricao: document.querySelector('meta[name=description]')?.content || '', titulos: t('h1,h2,h3'), menus: t('nav a,nav button,[role=menuitem],[role=tab],aside a,aside button'),
    botoes: t('button,[role=button],input[type=submit]'), campos: t('input:not([type=hidden]),select,textarea'),
    links: [...document.querySelectorAll('a[href]')].map(a => a.href), tecnologias: Object.keys(tec).filter(k => tec[k]),
    cores: [document.querySelector('meta[name=theme-color]')?.content, ...[...document.querySelectorAll('header,nav,button,a,[class*=btn],aside')].slice(0,200).map(cor)].filter(Boolean),
    fonte: getComputedStyle(document.body).fontFamily, logos: [...document.querySelectorAll('img')].filter(i => /logo|marca|brand/i.test(i.src + i.alt + i.className)).map(i => i.src).slice(0,5),
    login: !!document.querySelector('input[type=password]') } }"""


def explorar_url(proj, roteiro, limite=15):
    app = roteiro.get("app") or {}
    if not app.get("url"):
        raise ErroStudio("Informe app.url no roteiro.yaml.")
    pasta = proj / "analise"
    fila, vistos, telas = [app["url"]], set(), []
    origem = urlparse(app["url"]).netloc
    evitar = re.compile(r"logout|sair|signout|delete|excluir|remover|\.(pdf|zip|png|jpe?g|apk|exe|csv|xlsx?)$", re.I)
    with abrir(roteiro, proj.pasta, medidas({})) as ctx:
        pag = ctx.new_page()
        while fila and len(telas) < limite:
            url = fila.pop(0)
            # Rotas com "#/" são telas diferentes; âncoras comuns não são.
            chave = url if "#/" in url else urldefrag(url)[0]
            if chave in vistos:
                continue
            vistos.add(chave)
            try:
                r = pag.goto(url, wait_until="load")
                pag.wait_for_timeout(900)
                d = pag.evaluate(LER)
            except ErroPlaywright as e:
                telas.append({"url": url, "erro": str(e).splitlines()[0]})
                continue
            n = len(telas) + 1
            pag.screenshot(path=pasta / f"tela-{n:02}.png")
            links = d.pop("links")
            telas.append({"url": url, "situacao": r.status if r else 200, "captura": f"tela-{n:02}.png", **d})
            log.info("  tela %d: %s", n, d["titulo"] or url)
            fila += [x for x in links if urlparse(x).netloc == origem and x.startswith(("http", "file")) and not evitar.search(x)]
    boas = [t for t in telas if "erro" not in t]
    if not boas:
        raise ErroStudio(f"Não consegui abrir o aplicativo: {telas[0]['erro']}")
    resumo = {
        "url": app["url"], "telas": telas, "tecnologias": sorted({x for t in boas for x in t["tecnologias"]}),
        "cores": [c for c, _ in Counter(c for t in boas for c in t.pop("cores")).most_common(6)],
        "limitacoes": [f"{t['url']}: {t['erro']}" for t in telas if "erro" in t]
        + (["Há tela de login: rode o comando entrar para alcançar as telas internas."]
           if any(t.get("login") for t in boas) and not (proj / "sessao.json").exists() else [])
        + ([f"Limite de {limite} telas atingido; restaram endereços na fila."] if fila and len(telas) >= limite else []),
    }
    gravar_json(pasta / "mapa.json", resumo)
    return resumo


def explorar_pasta(pasta):
    """Identifica um projeto local pelos arquivos dele. Só leitura."""
    p = Path(pasta)
    if not p.is_dir():
        raise ErroStudio(f"Pasta não encontrada: {pasta}")
    r = {"pasta": str(p), "tipo": [], "como_gravar": None, "comandos": {}, "leiame": None}
    if (p / "package.json").exists():
        pk = json.loads((p / "package.json").read_text(encoding="utf-8-sig"))
        dep = {**pk.get("dependencies", {}), **pk.get("devDependencies", {})}
        nomes = {"next": "Next.js", "expo": "Expo", "react-native": "React Native", "@capacitor/core": "Capacitor", "vite": "Vite",
                 "react": "React", "vue": "Vue", "@angular/core": "Angular", "svelte": "Svelte", "electron": "Electron", "express": "Express"}
        r["tipo"] = [v for k, v in nomes.items() if k in dep]
        r["comandos"] = {k: v for k, v in pk.get("scripts", {}).items() if k in ("dev", "start", "web", "preview")}
    for arq, tipo in {"pubspec.yaml": "Flutter", "build.gradle": "Android nativo", "build.gradle.kts": "Android nativo",
                      "manage.py": "Django", "composer.json": "PHP", "index.html": "Site estático"}.items():
        if (p / arq).exists():
            r["tipo"].append(tipo)
    if "Android nativo" in r["tipo"]:
        r["como_gravar"] = "vídeo gravado no aparelho ou emulador (campo arquivo da cena)"
    elif "React Native" in r["tipo"] and "web" not in r["comandos"]:
        r["como_gravar"] = "vídeo gravado no aparelho, ou versão web do Expo se existir"
    elif r["tipo"]:
        r["como_gravar"] = "abrir a versão web local e usar o endereço em app.url"
    lm = next((x for x in p.iterdir() if x.name.lower().startswith("readme")), None)
    r["leiame"] = str(lm) if lm else None
    return r


def explorar_apk(arquivo):
    """Identifica a tecnologia de um APK pelo conteúdo, sem instalar."""
    try:
        with zipfile.ZipFile(arquivo) as z:
            n = z.namelist()
    except (OSError, zipfile.BadZipFile):
        raise ErroStudio(f"{arquivo} não é um APK válido.")
    j = "\n".join(n)
    tec = [nome for marca, nome in (("libflutter.so", "Flutter"), ("index.android.bundle", "React Native"), ("libhermes", "React Native"),
                                    ("assets/public/index.html", "Capacitor"), ("assets/www/", "Cordova"), ("libunity.so", "Unity")) if marca in j]
    return {"arquivo": str(arquivo), "tecnologias": sorted(set(tec)) or ["Android nativo"],
            "como_gravar": "instalar em aparelho ou emulador, gravar a tela e usar o vídeo no campo arquivo da cena"}
