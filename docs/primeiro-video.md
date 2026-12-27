# Primeiro vídeo

Há dois caminhos: pedir ao Claude, que é o normal, ou rodar os comandos você mesmo, bom para conhecer a ferramenta.

## Caminho 1: pedir ao Claude

1. Separe o endereço do aplicativo, de preferência em ambiente de teste, e uma conta de demonstração, se houver login.
2. Abra uma conversa nova no Claude Code.
3. Escreva o pedido com aplicativo, público e objetivo:

   > Crie um vídeo comercial do meu sistema https://teste.meuapp.com para donos de pequenas lojas. Quero voz feminina e um QR Code no final para https://meuapp.com.

4. **Leia a análise.** Corrija o que o Claude entendeu errado sobre o produto.
5. **Aprove o roteiro.** Leia as falas em voz alta: é o melhor teste. Mudar agora é mais rápido que depois.
6. **Assista à prévia com som.** O Claude confere imagens e volume, mas não ouve a voz. Pronúncia e entonação dependem de você.
7. **Peça ajustes ou aprove.** Depois do sim, sai a versão final.

## Caminho 2: rodar o exemplo

O repositório traz um aplicativo fictício, "Vizinhança Viva", e um roteiro pronto de seis cenas. Rode a partir da pasta da Skill.

**1. Em um terminal, sirva o aplicativo de exemplo:**

```powershell
.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 --directory tests\app_demo
```

**2. Em outro terminal, crie a produção e use o roteiro do exemplo:**

```powershell
.venv\Scripts\python.exe -m studio novo exemplo --perfil telao
copy tests\app_demo\roteiro.yaml $HOME\athos-producoes\exemplo\roteiro.yaml
```

**3. Confira e aprove o roteiro:**

```powershell
.venv\Scripts\python.exe -m studio validar exemplo
.venv\Scripts\python.exe -m studio aprovar exemplo roteiro
```

O `validar` avisa que o vídeo é mais curto que o sugerido para telão. No exemplo, pode ignorar.

**4. Gere a prévia:**

```powershell
.venv\Scripts\python.exe -m studio previa exemplo
```

Leva alguns minutos. Em um notebook com Windows 11, os 52 segundos do exemplo levaram perto de 5 minutos. O vídeo fica em `athos-producoes\exemplo\final\previa.mp4`, na sua pasta de usuário.

**5. Mude uma cena.** Abra o `roteiro.yaml`, troque a `narracao` da cena `06-final` e rode `previa` de novo. As outras cenas aparecem como reaproveitadas.

**6. Gere a versão final:**

```powershell
.venv\Scripts\python.exe -m studio aprovar exemplo previa
.venv\Scripts\python.exe -m studio final exemplo
```

Volte ao primeiro terminal e pressione Ctrl+C para encerrar o servidor.
