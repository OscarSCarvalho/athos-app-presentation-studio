# Athos App Presentation Studio

Uma Skill para o Claude Code que transforma um aplicativo em um vídeo de apresentação profissional. Você informa o aplicativo e o objetivo; o Claude analisa, escreve o roteiro, grava a tela de verdade, narra em português brasileiro, monta e confere o vídeo.

![Seis momentos de um vídeo gerado pela Skill, com um aplicativo fictício](docs/imagens/exemplo.jpg)

## O que você recebe

- Vídeo MP4 em Full HD, com 30 quadros por segundo.
- Gravação real do aplicativo, com cursor suave, zoom e destaques.
- Narração com voz feminina ou masculina, gerada no seu computador.
- Legendas no vídeo e em arquivo SRT.
- Abertura, títulos, transições, trilha, efeitos sonoros e encerramento com QR Code.
- Relatório automático de qualidade: som, sincronia, legendas, telas vazias e integridade do arquivo.

Não precisa de API paga para voz, gravação ou montagem. O Claude Code é o único serviço externo, e exige conta própria.

## Começar

Você precisa de Windows 10 ou 11 de 64 bits, [Claude Code](https://claude.com/claude-code), Git e cerca de 3 GB livres.

```powershell
cd C:\Projetos        # ou outra pasta fixa de sua escolha, que já exista
git clone https://github.com/OscarSCarvalho/athos-app-presentation-studio.git
cd athos-app-presentation-studio
powershell -ExecutionPolicy Bypass -File instalar.ps1
```

O instalador adiciona só o que faltar e baixa a voz e o navegador de gravação. Quando aparecer "Instalacao concluida.", abra uma conversa nova no Claude Code e escreva:

> Crie um vídeo de lançamento do meu aplicativo https://teste.meuapp.com

Linux também funciona, com [instalação manual](docs/instalacao.md#linux). No macOS, ainda não foi testado.

## Como funciona

1. **Análise.** O Claude percorre as telas e lista o que existe de verdade.
2. **Roteiro.** Você recebe as cenas e as falas, e aprova ou pede mudanças.
3. **Prévia.** A Skill narra, grava, monta e confere. Você assiste e aprova.
4. **Versão final.** Sai em qualidade máxima, com legenda e relatório.

Para mudar uma parte, basta pedir: "na cena 4, fale mais devagar". Só o que mudou é refeito.

## Tipos de vídeo

| Perfil | Para quê | Duração sugerida |
| --- | --- | --- |
| `lancamento` | Despertar interesse | 1 a 3 minutos |
| `comercial` | Mostrar benefícios a possíveis clientes | 2 a 5 minutos |
| `institucional` | Apresentar a proposta | 2 a 5 minutos |
| `tutorial` | Ensinar a usar | 3 a 10 minutos |
| `telao` | Igrejas, eventos e auditórios, com textos maiores | 2 a 8 minutos |

## Documentação

| Se você quer | Leia |
| --- | --- |
| Instalar ou resolver problema na instalação | [Instalação](docs/instalacao.md) |
| Fazer o primeiro vídeo, passo a passo | [Primeiro vídeo](docs/primeiro-video.md) |
| Saber o que pedir e onde ficam os arquivos | [Manual de uso](docs/uso.md) |
| Ver todos os comandos e ajustes | [Referência](docs/referencia.md) |
| Escrever ou editar o `roteiro.yaml` | [Guia do roteiro](guias/roteiro.md) |
| Apresentar um aplicativo de celular | [Guia de celular](guias/mobile.md) |
| Tirar dúvidas | [Perguntas frequentes](docs/perguntas-frequentes.md) |
| Entender ou modificar o código | [Arquitetura](docs/arquitetura.md) e [Manutenção](docs/manutencao.md) |

## Segurança

- A Skill não altera o código do aplicativo. As ações do roteiro, porém, são reais: use um ambiente de teste.
- Cliques como excluir, pagar e enviar são recusados, a menos que você autorize no roteiro.
- A gravação para se encontrar CPF, e-mail, telefone, cartão ou token visível na tela. É uma ajuda, não uma garantia: assista à prévia antes de publicar.
- Você digita a senha em uma janela do navegador. Ela não vai para o roteiro nem para a conversa.

## Limites

- Aplicativos sem versão web entram como vídeo gravado por você, e a Skill faz o resto.
- O formato é sempre horizontal, 16:9.
- A narração usa as três vozes brasileiras do Kokoro. Siglas e nomes próprios podem precisar de ajuste de pronúncia.

## Licença

O código deste projeto usa a [licença MIT](LICENSE): você pode usar, modificar e distribuir, inclusive em trabalhos comerciais, mantendo o aviso de autoria.

## Licenças de terceiros

O instalador baixa estes componentes; cada um mantém a própria licença.

| Componente | Licença |
| --- | --- |
| Modelo de voz Kokoro | Apache 2.0 |
| kokoro-onnx | MIT |
| espeak-ng e phonemizer (pronúncia) | GPL 3.0 |
| Playwright e HyperFrames | Apache 2.0 |
| GSAP (animações) | Licença própria, gratuita |
| Fonte Inter, incluída no repositório | OFL |

Se você for redistribuir um produto com esses componentes embutidos, confira antes as condições de cada licença, em especial a GPL. A trilha padrão e os efeitos sonoros são gerados pelo código deste projeto.
