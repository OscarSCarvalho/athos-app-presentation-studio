"""Proteções da gravação: dados pessoais e ações destrutivas."""
import re

from .comum import ErroStudio, config


def _cpf(s):
    n = [int(c) for c in re.sub(r"\D", "", s)]
    if len(n) != 11 or len(set(n)) == 1:
        return False
    for k in (9, 10):
        if (sum(n[i] * (k + 1 - i) for i in range(k)) * 10 % 11) % 10 != n[k]:
            return False
    return True


def _cartao(s):
    n = [int(c) for c in re.sub(r"\D", "", s)][::-1]
    return 13 <= len(n) <= 19 and sum(d if i % 2 == 0 else sum(divmod(d * 2, 10)) for i, d in enumerate(n)) % 10 == 0


PADROES = {
    "CPF": (r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", _cpf),
    "e-mail": (r"[\w.+-]+@[\w-]+\.[\w.-]+\w", None),
    "telefone": (r"(?:\+55\s?)?\(?\b\d{2}\)?\s?9\d{4}[-\s]?\d{4}\b", None),
    "cartão": (r"\b(?:\d{4}[ -]?){3}\d{1,7}\b", _cartao),
    "chave ou token": (r"\b(?:sk|pk|ghp|xox[bp])[-_][\w-]{16,}|\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+", None),
}


def procurar(texto, liberados=()):
    achados = []
    for nome, (padrao, teste) in PADROES.items():
        for m in re.finditer(padrao, texto):
            v = m[0]
            if (teste is None or teste(v)) and not any(l.lower() in v.lower() for l in liberados):
                achados.append((nome, v))
    return list(dict.fromkeys(achados))


def mascarar(v):
    return v[:3] + "***" + v[-2:]


def conferir_clique(rotulo, permitido):
    if permitido:
        return
    r = rotulo.lower()
    for p in config()["seguranca"]["palavras_bloqueadas"]:
        if re.search(rf"\b{re.escape(p.lower())}\b", r):
            raise ErroStudio(f"Clique recusado em \"{rotulo.strip()[:60]}\": a palavra '{p}' indica uma ação que pode "
                             "alterar dados. Se for seguro, em ambiente de teste, use permitir: true nessa ação.")
