"""Segunda parte da instalação, igual em qualquer sistema. O instalar.ps1 chama este arquivo."""
import hashlib
import shutil
import site
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SHA = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def passo(texto):
    print(f"\n== {texto}", flush=True)


def resumo(f):
    h = hashlib.sha256()
    with open(f, "rb") as x:
        while b := x.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def baixar_kokoro():
    from studio.motores_voz import kokoro
    kokoro.PASTA.mkdir(parents=True, exist_ok=True)
    for nome, tamanho in kokoro.ARQUIVOS.items():
        f = kokoro.PASTA / nome
        if f.exists() and resumo(f) == SHA[nome]:
            print(f"{nome}: já está completo")
            continue
        parcial = f.with_suffix(".parcial")
        for tentativa in range(3):
            try:
                with urllib.request.urlopen(kokoro.BASE + nome, timeout=60) as r, open(parcial, "wb") as s:
                    lido = marco = 0
                    while b := r.read(1 << 20):
                        s.write(b)
                        lido += len(b)
                        if lido * 10 // tamanho > marco:
                            marco = lido * 10 // tamanho
                            print(f"{nome}: {marco * 10}%", flush=True)
                if resumo(parcial) != SHA[nome]:
                    raise OSError("arquivo chegou corrompido")
                parcial.replace(f)
                break
            except OSError as e:
                print(f"Tentativa {tentativa + 1} falhou: {e}")
        else:
            sys.exit(f"Não consegui baixar {nome}. Verifique a internet e rode o instalador de novo.")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    # Deixa "python -m studio" funcionar de qualquer pasta.
    pacotes = next(p for p in site.getsitepackages() if p.endswith("site-packages"))
    (Path(pacotes) / "athos.pth").write_text(str(RAIZ) + "\n", encoding="utf-8")
    passo("Motor de animação")
    # No Windows, o Python 3.12.0 acharia primeiro o "npm" sem extensão, que não é executável.
    npm = shutil.which("npm.cmd" if sys.platform == "win32" else "npm")
    if not npm:
        sys.exit("npm não encontrado. Instale o Node.js 22.19 ou mais novo.")
    subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=RAIZ / "motor", check=True)
    passo("Navegador de gravação")
    if "--sem-navegador" not in sys.argv:
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    passo("Voz Kokoro (353 MB na primeira vez)")
    baixar_kokoro()
    passo("Trilha padrão")
    from studio.trilha import trilha_padrao
    print(trilha_padrao())
    passo("Diagnóstico")
    from studio.__main__ import main as studio
    sys.exit(studio(["diagnostico"]))


if __name__ == "__main__":
    main()
