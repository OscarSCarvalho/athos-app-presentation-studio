# Referência

## Comandos

No Windows, use `.venv\Scripts\python.exe -m studio COMANDO`; no Linux, `.venv/bin/python -m studio COMANDO`. Depois de instalado, funciona de qualquer pasta, usando o caminho completo do Python da Skill.

| Comando | O que faz |
| --- | --- |
| `diagnostico` | Testa cada programa, gera uma fala curta e abre o navegador |
| `vozes [--texto "..."]` | Gera uma amostra de cada voz em `athos-producoes/amostras-de-voz` |
| `novo NOME [--perfil P] [--url U]` | Cria a produção com um modelo de roteiro. O perfil padrão é `lancamento` |
| `explorar NOME [--limite 15]` | Percorre as telas, captura imagens e grava `analise/mapa.json` |
| `explorar --pasta CAMINHO` | Identifica a tecnologia de um projeto local |
| `explorar --apk ARQUIVO` | Identifica a tecnologia de um APK, sem instalar |
| `entrar NOME` | Abre uma janela para login. Feche a aba ao terminar |
| `validar NOME` | Confere o roteiro e gera `roteiro.md` para leitura |
| `aprovar NOME roteiro` | Libera a gravação |
| `voz NOME [--cena ID ...]` | Gera só a narração |
| `gravar NOME [--cena ID ...] [--refazer]` | Gera a narração e grava as cenas |
| `previa NOME [--refazer ID ...]` | Produz o vídeo de revisão |
| `aprovar NOME previa` | Libera a versão final. Mudar o roteiro cancela esta aprovação |
| `final NOME` | Produz o vídeo em qualidade máxima |
| `situacao NOME` | Mostra o que está pronto em cada cena |

`NOME` usa só letras minúsculas, números, hífen e sublinhado. O programa devolve 0 em caso de sucesso, 1 para problema explicado e 2 para erro inesperado.

## Roteiro

Todos os campos do `roteiro.yaml` estão no [guia do roteiro](../guias/roteiro.md). Há um modelo por perfil em `modelos/roteiros/` e um exemplo completo em `tests/app_demo/roteiro.yaml`.

## Configuração geral

O arquivo `config/settings.yaml` vale para todas as produções.

| Campo | Padrão | Para que serve |
| --- | --- | --- |
| `pasta_producoes` | vazio | Onde ficam os vídeos. Vazio usa `athos-producoes` na pasta do usuário |
| `video.largura`, `altura`, `fps` | 1920, 1080, 30 | Formato do vídeo. O desenho das cenas foi feito para 1920x1080 |
| `gravacao.largura`, `altura` | 1280, 720 | Janela do aplicativo. Menor deixa o texto maior no vídeo |
| `gravacao.escala` | 2 | Nitidez da gravação durante o zoom |
| `gravacao.espera_carregar` | 1.0 | Segundos de espera depois de abrir a página |
| `gravacao.limite_acao` | 10 | Segundos até desistir de um elemento |
| `audio.lufs`, `pico` | -16, -1.5 | Volume final |
| `audio.trilha_db`, `efeitos_db` | -20, -16 | Volume da trilha e dos efeitos |
| `cena.entrada`, `saida` | 0.6, 0.7 | Silêncio antes e depois da fala |
| `legenda.max_caracteres_linha`, `max_linhas` | 50, 1 | Tamanho da legenda |
| `seguranca.palavras_bloqueadas` | lista | Cliques recusados sem autorização |
| `seguranca.bloquear_metodos` | DELETE | Requisições barradas durante a gravação |

Variáveis de ambiente: `ATHOS_PRODUCOES` muda a pasta de produções e `ATHOS_CHROME` indica outro navegador.

## Vozes

| Nome no roteiro | Voz do Kokoro |
| --- | --- |
| `feminina` | Dora |
| `masculina` | Alex |
| `masculina2` | Santa |

Para uma cena só, use `voz` ou `velocidade` dentro da cena. Para corrigir uma palavra, crie `pronuncia.yaml` na pasta da produção:

```yaml
athos: átus
nubank: nubênqui
```

## Segredos

Se uma cena precisa digitar um valor sigiloso, escreva `${NOME}` no roteiro e coloque `NOME=valor` no arquivo `.env` da pasta de produções. Nunca publique esse arquivo nem o `sessao.json` de uma produção.

## Relatório de qualidade

`FALHA` impede a aprovação. `AVISO` pede uma olhada.

| Verificação | Resultado possível |
| --- | --- |
| Resolução, cadência, áudio presente, integridade, duração de som e imagem | Falha |
| Telas pretas, volume, estouro de som, sincronia das cenas, linhas da legenda | Falha |
| Imagem parada, silêncio longo, legenda rápida, erros do aplicativo, licença da trilha | Aviso |

A imagem `quadros-*.png`, na pasta `final`, mostra dois momentos de cada cena para conferência rápida.
