# Manual de uso

## Pedir um vídeo

Escreva no Claude Code algo como:

> Crie um vídeo de apresentação do meu aplicativo https://teste.meuapp.com para passar no telão da igreja.

O Claude analisa o aplicativo, mostra o que encontrou e envia o roteiro. Você aprova o roteiro, recebe uma prévia, aprova a prévia e recebe a versão final.

## O que ajuda

- Uma conta de demonstração, com dados inventados.
- O logo e as cores da marca.
- O endereço que deve virar QR Code no encerramento.

## Pedir mudanças

Fale pela cena: "na cena 4, fale mais devagar", "troque a voz para masculina", "tire a música", "o nome Athos se fala átus". Só o que mudou é refeito.

## Onde ficam os arquivos

Em `athos-producoes\nome-do-video`, na sua pasta de usuário:

| Pasta | Conteúdo |
| --- | --- |
| `final` | Prévia, vídeo final, legenda e relatório de qualidade |
| `historico` | Versões anteriores do roteiro |
| `analise` | Capturas e análise do aplicativo |
| `gravacoes`, `audio`, `renders` | Material de trabalho, reaproveitado nas mudanças |

## Login

Se o aplicativo pede senha, o Claude abre uma janela e você entra normalmente. Feche a aba ao terminar. A sessão fica salva em `sessao.json`, só no seu computador. Não compartilhe esse arquivo.

## Limites conhecidos

- Aplicativo sem versão web: você grava a tela no celular e a Skill edita o vídeo.
- Programas de computador (não web): o mesmo caminho, com um vídeo da tela.
- Conteúdo dentro de `iframe` de outro site não é conferido pela busca de dados pessoais.
