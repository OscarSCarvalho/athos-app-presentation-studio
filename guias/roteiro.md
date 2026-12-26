# Roteiro

## Escrever para ser ouvido

- Frases de até 15 palavras. Uma ideia por frase. Fale com "você".
- Benefício primeiro, função depois: "Você nunca mais perde um evento" vem antes de "a agenda avisa".
- A narração não descreve cliques ("clico aqui"). Ela diz o que a pessoa ganha enquanto a tela mostra.
- Sem exagero: evite "revolucionário", "o melhor", "único".
- Números, datas, valores e siglas podem ser escritos normalmente. A Skill converte para fala.
- Ponto, interrogação e exclamação criam pausa e contam como fim de frase. A ordem das frases sincroniza as ações.
- Cerca de 2,4 palavras por segundo: uma cena de 10 segundos tem de 20 a 24 palavras.

## Campos do `roteiro.yaml`

```yaml
perfil: telao                # lancamento, comercial, institucional, tutorial, telao
voz: feminina                # feminina, masculina, masculina2
legenda_no_video: true       # false entrega só o arquivo SRT
efeitos: true
trilha: padrao               # ou nenhuma, ou {arquivo: trilha.mp3, licenca: "CC BY 4.0", credito: "...", volume_db: -20}
marca:
  nome: Meu App
  logo: graficos/logo.png    # opcional, dentro da pasta da produção
  fonte: graficos/marca.woff2  # opcional
  cor_primaria: "#0f766e"
  cor_secundaria: "#f59e0b"  # usada nos destaques
  tema: escuro               # escuro ou claro
app:
  url: https://teste.meuapp.com
  desfocar: [".cpf", "#saldo"]     # seletores CSS escondidos na gravação
  dados_ficticios: ["ana@exemplo.com"]
  janela: {largura: 1280, altura: 720}   # opcional
cenas: []
```

### Campos de toda cena

`id`, `tipo`, `objetivo` (obrigatórios), `narracao`, `duracao` (mínimo em segundos; obrigatória sem narração), `velocidade` (1.0 é normal, 0.9 é mais lento), `voz`, `na_tela` (descrição para o storyboard), `transicao` para a próxima cena: `suave`, `subir`, `lado`, `aproximar` ou `corte`.

### Tipos de cena

| Tipo | Campos próprios |
| --- | --- |
| `abertura` | `titulo`, `subtitulo` |
| `texto` | `titulo`, `subtitulo` ou `topicos` (até 4) |
| `tela` | `url` ou `arquivo`, `titulo`, `moldura` (`navegador`, `celular`, `cheia`), `acoes`, `preparar` |
| `encerramento` | `titulo`, `subtitulo`, `chamada`, `link` (vira QR Code) |

Quando a narração tem pelo menos uma frase por tópico, os tópicos entram junto com as últimas frases.

### Ações da cena `tela`

Cada ação pode começar em uma frase (`frase: 2`) ou em um segundo (`em: 3.5`). Sem isso, começa quando a anterior termina.

```yaml
preparar:                                  # fora do vídeo, para chegar à tela certa
  - {clicar: Eventos}
acoes:
  - {frase: 1, zoom: "css=.resumo", segundos: 3}
  - {frase: 2, digitar: {em: Buscar evento, texto: horta}}
  - {frase: 3, clicar: Participar}
  - {destacar: "Presença confirmada!", segundos: 2}
  - {rolar: 400, segundos: 2}
```

Ações: `ir`, `clicar`, `digitar`, `tecla`, `rolar` (pixels), `rolar_ate`, `mover`, `destacar`, `zoom`, `voltar_zoom`, `esperar`.

O alvo é o texto visível (`Participar`) ou um seletor (`"css=.cartao >> nth=0"`). Cada cena abre a própria `url`, por isso pode ser regravada sozinha.
