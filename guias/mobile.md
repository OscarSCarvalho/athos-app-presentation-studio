# Aplicativos de celular

## Existe versão web

Use `moldura: celular` com a `url`. A Skill grava em 390x844 e mostra dentro de um aparelho. Vale para PWA, Capacitor, Ionic, Expo Web e Flutter Web. Confira se a aparência é a mesma do aplicativo instalado.

## Android sem versão web

A gravação é feita no aparelho ou emulador e entra na cena como `arquivo`:

1. Ative "Não perturbe" e use uma conta de demonstração.
2. Grave com o gravador do próprio Android, ou com `scrcpy --no-audio --record=cena.mp4 --time-limit=30`.
3. Copie para `gravacoes/` da produção.

## iPhone

O Windows não controla um iPhone. O usuário grava pela Central de Controle e envia o vídeo, que entra do mesmo jeito.

## Cena com vídeo pronto

```yaml
- id: 04-agenda
  tipo: tela
  moldura: celular
  arquivo: gravacoes/cena.mp4
  inicio: 2.5                 # pula os primeiros segundos
  objetivo: Mostrar a agenda
  titulo: Sua agenda sempre à mão
  narracao: ...
  destaques:                  # área em pixels do vídeo: [x, y, largura, altura]
    - {em: 3, area: [80, 600, 900, 300], segundos: 2}
    - {em: 6, area: [80, 1200, 900, 400], segundos: 3, zoom: 1.6}
```

O vídeo precisa ser pelo menos tão longo quanto a narração mais 1,3 segundo. A busca por dados pessoais não funciona em vídeo pronto: confira os quadros com atenção redobrada.
