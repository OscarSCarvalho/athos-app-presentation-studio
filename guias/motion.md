# Motion graphics e identidade visual

- Use as cores reais do aplicativo: veja `cores` em `analise/mapa.json` e confirme olhando as capturas. A primária forma o fundo; a secundária aparece em destaques e botões, então precisa contrastar.
- Peça o logo em PNG com fundo transparente ou SVG. Sem logo, a Skill usa a inicial do nome.
- `tema: claro` serve para marcas claras. No telão, `escuro` costuma projetar melhor.
- Um movimento por vez. Zoom ou destaque, não os dois juntos.
- `zoom` calcula a ampliação pelo tamanho da área. Para controlar, use `escala` (de 1.3 a 2.2).
- `destacar` escurece o resto da tela. Aponte para o cartão ou botão inteiro, não só para o texto.
- Varie as transições com intenção: `suave` como padrão, `lado` para sequência, `subir` para mudança de assunto, `aproximar` para revelar.
- Para mudar o desenho das cenas, edite `modelos/cena.html.j2`. As animações precisam estar na linha do tempo `tl`: não use relógio, `setTimeout` nem animação CSS solta.
