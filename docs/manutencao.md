# Manutenção e evolução

## Testes

Rode `.venv\Scripts\python.exe -m pytest`. `tests/test_regras.py` leva segundos; os outros gravam e renderizam de verdade.

## Atualizar ferramentas

As versões estão travadas em `requirements.txt` e `motor/package.json`. Para atualizar, mude uma por vez, rode o instalador e todos os testes. O HyperFrames muda rápido: não atualize sem necessidade.

## Ajustes comuns

| Quero mudar | Onde |
| --- | --- |
| Volume, tamanho da legenda, palavras bloqueadas | `config/settings.yaml` |
| Duração sugerida e tamanho de texto por perfil | `config/perfis_video.yaml` |
| Vozes e velocidade | `config/perfis_voz.yaml` |
| Pronúncia de termos | `config/pronuncia.yaml` |
| Desenho das cenas | `modelos/cena.html.j2` |
| Modelos de roteiro | `modelos/roteiros/` |

## Novo motor de voz

Crie `studio/motores_voz/nome.py` com `sintetizar(texto, voz, velocidade)`, que devolve as amostras e a taxa. Depois adicione a voz em `config/perfis_voz.yaml` com `motor: nome`.

## Quando algo falha

Leia `execucao.log` na pasta da produção. Ele guarda cada comando executado e a mensagem completa do erro.

## Próximos passos possíveis

- Captura automática de Android com scrcpy e adb.
- Conferência da narração com reconhecimento de fala.
- Formatos vertical e quadrado para redes sociais.
