"""Transforma o texto escrito em texto falado (valores, datas, horas, siglas e termos)."""
import re

from num2words import num2words

from .comum import RAIZ, ler_yaml

MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
LETRAS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "á bê cê dê é éfi gê agá i jóta cá éli êmi êni ó pê quê érri éssi tê u vê dáblio xis ípsilon zê".split()))
# Siglas que se leem como palavra.
PALAVRAS = {"PIX", "SUS", "ONU", "MEI", "CEP", "SEBRAE", "SENAI", "RAM"}


def _n(x, **k):
    return num2words(x, lang="pt_BR", **k).replace(",", "")


def _inteiro(s):
    return int(s.replace(".", ""))


def _moeda(m):
    reais, cent = _inteiro(m[1]), int((m[2] or "0").ljust(2, "0"))
    partes = []
    if reais or not cent:
        de = " de" if reais >= 10**6 and reais % 10**6 == 0 else ""
        partes.append(f"{_n(reais)}{de} {'real' if reais == 1 else 'reais'}")
    if cent:
        partes.append(f"{_n(cent)} {'centavo' if cent == 1 else 'centavos'}")
    return " e ".join(partes)


def _data(m):
    d, mes, a = int(m[1]), int(m[2]), m[3]
    if not (1 <= d <= 31 and 1 <= mes <= 12):
        return m[0]
    return f"{'primeiro' if d == 1 else _n(d)} de {MESES[mes - 1]}" + (f" de {_n(int(a))}" if a else "")


def _hora(m):
    h, mi = int(m[1]), int(m[2] or 0)
    if h > 24 or mi > 59:
        return m[0]
    fem = {1: "uma", 2: "duas", 21: "vinte e uma", 22: "vinte e duas"}
    return f"{fem.get(h, _n(h))} {'hora' if h == 1 else 'horas'}" + (f" e {_n(mi)}" if mi else "")


def _decimal(m):
    frac = m[2]
    zeros = "zero " * (len(frac) - len(frac.lstrip("0")))
    return f"{_n(_inteiro(m[1]))} vírgula {zeros}{_n(int(frac)) if int(frac) else ''}".strip()


NUM = r"(\d{1,3}(?:\.\d{3})+|\d+)"
REGRAS = [
    (r"R\$\s*" + NUM + r"(?:,(\d{1,2}))?", _moeda),
    (r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", _data),
    (r"\b(\d{1,2})(?:h|:)(\d{2})\b", _hora),
    (r"\b(\d{1,2})h\b", lambda m: _hora({0: m[0], 1: m[1], 2: None})),
    (r"\b(\d+)[ºo°](?!\w)", lambda m: _n(int(m[1]), to="ordinal")),
    (r"\b(\d+)ª", lambda m: re.sub(r"o\b", "a", _n(int(m[1]), to="ordinal"))),
    (r"\b24/7\b", lambda m: "vinte e quatro horas por dia, sete dias por semana"),
    (r"(?<=\d)\s*%", lambda m: " por cento"),
    (NUM + r",(\d+)", _decimal),
    (NUM, lambda m: _n(_inteiro(m[0]))),
    (r"&", lambda m: " e "),
]


def _sigla(m):
    s = m[0]
    return s if s in PALAVRAS else " ".join(LETRAS[c] for c in s)


def dicionario(extra=None):
    d = {str(k).lower(): str(v) for k, v in ler_yaml(RAIZ / "config" / "pronuncia.yaml").items()}
    d.update({str(k).lower(): str(v) for k, v in (extra or {}).items()})
    return d


def falar(texto, extra=None):
    d = dicionario(extra)
    if d:
        chaves = "|".join(re.escape(k) for k in sorted(d, key=len, reverse=True))
        texto = re.sub(rf"(?<![\w-])({chaves})(?![\w-])", lambda m: d[m[0].lower()], texto, flags=re.I)
    for padrao, troca in REGRAS:
        texto = re.sub(padrao, troca, texto)
    # Só palavras curtas em maiúsculas são siglas; "NOVO" em destaque continua palavra.
    texto = re.sub(r"\b[B-DF-HJ-NP-TV-Z]{2,5}\b|\b(?:API|IA|URL|USB|IOS|SAC|UI|UX|CPU|CEO|ERP)\b", _sigla, texto)
    return re.sub(r"\s+", " ", texto).strip()


def frases(texto):
    """Divide a narração em frases, sem quebrar números nem abreviações comuns."""
    texto = re.sub(r"\s+", " ", texto or "").strip()
    texto = re.sub(r"\b(Sr|Sra|Dr|Dra|Pr|Pra|etc|ex)\.(?=\s)", r"\1§", texto)
    return [f.replace("§", ".").strip() for f in re.split(r"(?<=[.!?…])\s+", texto) if f.strip()]
