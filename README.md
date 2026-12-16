# ARA 790 — Py CLI Builder

![demo](assets/demo.gif)

![logo](assets/logo.svg)

**CLIs bonitas e testáveis, impressas no teletipo.**

Você descreve a sua CLI numa spec JSON (comandos, argumentos posicionais e
flags) e o ARA 790 valida a spec, gera o texto de ajuda de cada comando,
testa invocações de exemplo contra ela e imprime um esqueleto Python
`argparse` pronto para preencher. Tudo local e privado: só biblioteca
padrão, sem rede externa, sem telemetria.

![print do teletipo](assets/print.png)

## O que ele faz

- **Valida a spec**: comandos/argumentos/flags duplicados, tipos inválidos
  (`str`, `int`, `float`, `bool`, `opcoes`), flag curta (`-l`) colidindo com
  outra, `opcoes` sem lista, padrão que não bate com o tipo e flag
  obrigatória com padrão (contradição).
- **Gera a ajuda**: texto estilo `--help` geral e por comando, com tipos,
  opções, padrões e obrigatoriedades.
- **Valida invocações**: aceita `--largura=1024`, `--largura 1024`, `-l 1024`,
  `-l=1024`, bools agrupadas (`-sf`), `--json=false` e `--` para separar
  posicionais; converte `int`/`float`/`bool`/`opcoes`, aplica padrões e
  aponta flag desconhecida, valor inválido, obrigatória faltando e
  argumento a mais.
- **Gera o esqueleto**: código Python `argparse` determinístico (mesma spec,
  mesmo arquivo, byte a byte), com subparsers, `choices`, padrões e um
  handler `cmd_<comando>` por comando.
- **Métricas e nota** (0–100): comandos, flags, argumentos, quantas flags
  têm curta/padrão e quantos itens têm texto de ajuda.

## Demo (saída real)

```console
$ ./bin/ara790 demo
ARA 790 — Py CLI Builder · spec 'fotos' (válida)
comandos 3 · flags 6 (4 com curta, 2 com padrão) · argumentos 3 · nota 97/100

uso: fotos <comando> [opções]

Organiza e converte fotos da família.

comandos:
  redimensionar  Redimensiona uma foto mantendo a proporção.
  renomear       Renomeia fotos pelo padrão ano-mês.
  info           Mostra dimensões e tamanho de uma foto.

rode 'fotos <comando> --help' para detalhes de um comando.

invocações de exemplo:
  OK    redimensionar praia.jpg --largura=1024 -f jpg --forcar  -> {'entrada': 'praia.jpg'} {'largura': 1024, 'formato': 'jpg', 'forcar': True}
  OK    renomear ~/Fotos -p viagem --simular  -> {'pasta': '~/Fotos'} {'prefixo': 'viagem', 'simular': True}
  ERRO  redimensionar praia.jpg --largura grande  -> --largura: esperado inteiro, veio 'grande'
  ERRO  apagar tudo --forcar  -> comando desconhecido: apagar (válidos: redimensionar, renomear, info)

esqueleto argparse: 59 linhas (rode 'ara790 gerar exemplo/spec.json' para ver)
```

![gráfico](assets/grafico.svg)

## A spec

```json
{
  "nome": "fotos",
  "descricao": "Organiza e converte fotos da família.",
  "versao": "1.2.0",
  "comandos": [
    {
      "nome": "redimensionar",
      "ajuda": "Redimensiona uma foto mantendo a proporção.",
      "argumentos": [{"nome": "entrada", "tipo": "str", "ajuda": "arquivo de entrada"}],
      "flags": [
        {"nome": "largura", "curta": "l", "tipo": "int", "padrao": 800,
         "ajuda": "largura máxima em pixels"},
        {"nome": "formato", "curta": "f", "tipo": "opcoes",
         "opcoes": ["png", "jpg", "webp"], "padrao": "png", "ajuda": "formato de saída"},
        {"nome": "forcar", "tipo": "bool", "ajuda": "sobrescreve a saída"}
      ]
    }
  ]
}
```

O exemplo completo está em [`exemplo/spec.json`](exemplo/spec.json).

## Como rodar

Requer Python 3.10+. Sem dependências.

```bash
./bin/ara790 demo                                   # demo determinística
./bin/ara790 gerar exemplo/spec.json                # esqueleto argparse
./bin/ara790 gerar exemplo/spec.json --json         # análise completa em JSON
./bin/ara790 validar exemplo/spec.json -- redimensionar praia.jpg -l 640
./bin/ara790 ajuda exemplo/spec.json redimensionar  # ajuda de um comando
./bin/ara790 grafico assets/grafico.svg             # fita SVG determinística
./bin/ara790 serve                                  # teletipo em http://127.0.0.1:7900
./bin/ara790 --version
```

Ou via Makefile: `make test`, `make demo`, `make grafico`, `make serve`,
`make assets`, `make check`.

## API (só localhost)

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara790", "porta": 7900}` |
| `GET /api/demo` | análise da spec de exemplo + invocações testadas |
| `POST /api/gerar` | corpo `{"spec": {...}}` ou `{"spec_texto": "...", "invocacao": "..."}` → erros, métricas/nota, ajuda, esqueleto e (se pedida) a invocação validada |

## Testes

```bash
python3 -m unittest discover -s tests -v
```

16 testes cobrindo validação de spec (duplicados, colisões, tipos),
ajuda gerada, esqueleto que compila e roda, formas de flag na invocação,
demo/gráfico determinísticos e o servidor (health, demo, POST e página).

## Privacidade

O servidor escuta só em `127.0.0.1:7900`. Nenhum dado sai da máquina:
sem CDN, sem fontes externas, sem telemetria, sem dependências.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
