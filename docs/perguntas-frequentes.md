# Perguntas frequentes

**Preciso saber programar ou editar vídeo?**
Não. Pelo Claude Code, você só conversa e aprova. Os comandos são para quem quer mais controle.

**Quanto custa?**
A voz, a gravação e a montagem são gratuitas e locais. O Claude Code depende do seu plano.

**Precisa de placa de vídeo?**
Não. A voz e a montagem funcionam só com o processador.

**Meus dados saem do computador?**
A voz e o vídeo são gerados localmente. O Claude lê as capturas de tela e os textos da análise para trabalhar, então use dados fictícios. O aplicativo gravado também se comunica com os servidores dele.

**Posso usar com um sistema em produção?**
Evite. A gravação clica de verdade. Se não houver ambiente de teste, use uma conta de demonstração e só cenas de leitura.

**A gravação parou por "dados pessoais na tela". E agora?**
Troque para uma conta de demonstração, esconda o elemento em `app.desfocar`, ou liste o valor em `app.dados_ficticios` se ele for inventado.

**"Não encontrei" um elemento. Por quê?**
O texto na tela pode ser diferente, ou o elemento só aparece depois de um clique. Use `preparar` para chegar à tela certa, ou um seletor `css=`.

**Uma palavra saiu mal pronunciada.**
Escreva como ela soa em `pronuncia.yaml`. Veja a [referência](referencia.md#vozes).

**Posso usar minha própria música?**
Sim, se tiver direito de uso. Coloque o arquivo na produção e informe `trilha: {arquivo: musica.mp3, licenca: "..."}`. A trilha padrão é gerada pelo próprio projeto.

**Dá para fazer vídeo vertical para redes sociais?**
Ainda não. O desenho das cenas é horizontal.

**Funciona em outro idioma?**
A narração e as regras de leitura são só para português brasileiro.

**O aplicativo mudou, mas o roteiro não. Como atualizo?**
Rode `previa NOME --refazer ID` com as cenas afetadas, ou peça ao Claude para gravá-las de novo.

**Posso apagar os vídeos antigos?**
Sim. Para poder refazer depois, guarde o `roteiro.yaml`, a pasta `graficos` e o `pronuncia.yaml` da produção.
