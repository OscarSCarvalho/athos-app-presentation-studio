# Instalação no Windows

## O que é preciso

- Windows 10 ou 11 de 64 bits, com winget.
- Cerca de 3 GB livres e internet na primeira vez.
- Claude Code instalado.

## Passos

1. Deixe a pasta `athos-app-presentation-studio` em um lugar fixo, por exemplo `C:\Projetos`.
2. Abra o PowerShell comum do Windows nessa pasta, não o terminal de dentro do aplicativo do Claude.
3. Rode `powershell -ExecutionPolicy Bypass -File instalar.ps1`.
4. Espere a frase "Instalacao concluida."
5. Abra uma conversa nova no Claude Code e peça um vídeo.

O instalador usa o que você já tem e só instala o que falta: uv, Node.js e FFmpeg. As bibliotecas ficam em `.venv` e `motor/node_modules`, dentro da pasta da Skill. O navegador de gravação fica na pasta do Playwright do seu usuário. No fim, cria um atalho em `.claude\skills`, para o Claude Code encontrar a Skill.

## Conferir

Rode `.venv\Scripts\python.exe -m studio diagnostico`. Todos os itens precisam aparecer como OK.

## Problemas comuns

| Mensagem | O que fazer |
| --- | --- |
| "ainda nao aparece" | Feche o terminal, abra outro e rode o instalador de novo |
| Node.js antigo | `winget upgrade OpenJS.NodeJS.LTS` |
| Falha ao baixar o Kokoro | Rode o instalador de novo. O que já baixou por completo é aproveitado |
| Antivírus bloqueia o navegador | Libere a pasta `%LOCALAPPDATA%\ms-playwright` |

## Remover

Apague a pasta da Skill e o atalho em `.claude\skills`. Seus vídeos ficam em `athos-producoes`, na sua pasta de usuário, e não são apagados.

## Atualizar

Na pasta da Skill, rode `git pull` e depois o instalador outra vez. Seus vídeos não são afetados.

## Linux

O `instalar.ps1` é só para Windows. No Linux, instale antes [uv](https://docs.astral.sh/uv/), Node.js 22.19 ou mais novo e FFmpeg. Depois rode, na pasta da Skill:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m studio.instalar
mkdir -p ~/.claude/skills
ln -s "$PWD" ~/.claude/skills/athos-app-presentation-studio
```

Se o navegador de gravação reclamar de bibliotecas ausentes, rode `.venv/bin/python -m playwright install-deps chromium`.
