# Arquitetura

O Claude cria e os comandos produzem. O `roteiro.yaml` é a fonte única.

| Arquivo | Responsabilidade |
| --- | --- |
| `studio/__main__.py` | Comandos, aprovações e ordem das etapas |
| `studio/comum.py` | Configuração, logs, erros, reaproveitamento, chamadas a programas |
| `studio/explorar.py` | Mapa de telas, projeto local e APK |
| `studio/roteiro.py` | Validação, versões e storyboard |
| `studio/pronuncia.py` | Texto escrito para texto falado |
| `studio/voz.py`, `studio/motores_voz/` | Narração por frase, com motor substituível |
| `studio/seguranca.py` | Dados pessoais e cliques destrutivos |
| `studio/gravar.py` | Gravação com Playwright e registro de eventos |
| `studio/legendas.py` | Legendas a partir do tempo das frases |
| `studio/montar.py`, `modelos/cena.html.j2` | Animação das cenas, mixagem e união |
| `studio/trilha.py` | Trilha e efeitos próprios, gerados por código |
| `studio/qualidade.py` | Medições, relatório e folha de quadros |

## Decisões

- **Voz antes da gravação.** O tempo de cada frase dispara as ações na tela.
- **Gravação por quadros.** O navegador roda com escala 2 e entrega imagens com horário. O vídeo pronto do Playwright perde nitidez.
- **Cursor e destaques na montagem.** A gravação guarda só os eventos. Dá para mudar o visual sem gravar de novo.
- **Cena independente.** Cada cena é um MP4 com o mesmo formato, unido sem recodificar. A marca `.marca` guarda a impressão digital da entrada, e só o que mudou é refeito.
- **Som separado da imagem.** Trocar a trilha não refaz nenhuma cena.
- **Um navegador só.** O HyperFrames usa o mesmo Chromium do Playwright.

## Licenças

| Item | Licença |
| --- | --- |
| Modelo e vozes do Kokoro | Apache 2.0 |
| kokoro-onnx | MIT |
| espeak-ng e phonemizer | GPL 3.0. Uso próprio é livre; distribuir ou vender a Skill exige revisão |
| HyperFrames, Playwright | Apache 2.0 |
| GSAP | Licença gratuita própria, gsap.com/standard-license |
| Fonte Inter | OFL |
| Trilha e efeitos padrão | Gerados por este projeto |
