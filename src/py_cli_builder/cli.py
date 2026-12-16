import json
import sys

from .core import (ajuda_texto, analisar, gerar_esqueleto, grafico_svg,
                   relatorio_demo, resumo_texto, validar_invocacao, validar_spec)
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 790 — Py CLI Builder (teletipo)
CLIs bonitas e testáveis a partir de uma spec JSON. Nada sai da máquina.

Uso:
  ara790 demo                          spec de exemplo validada e impressa
  ara790 gerar [spec.json] [--json]    esqueleto argparse (sem arquivo: stdin)
  ara790 validar spec.json [-- tokens] valida a spec e, se houver, a invocação
  ara790 ajuda spec.json [comando]     texto de ajuda gerado
  ara790 grafico [arquivo]             fita SVG (ou stdout)
  ara790 serve                         teletipo web em http://127.0.0.1:{PORTA}
  ara790 --version | --help
"""


def _ler_spec(caminho):
    texto = open(caminho, encoding="utf-8").read() if caminho and caminho != "-" \
        else sys.stdin.read()
    return json.loads(texto)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda-cli"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara790", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "gerar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            spec = _ler_spec(resto[0] if resto else None)
            erros = validar_spec(spec)
            if erros:
                for e in erros:
                    print("erro na spec:", e, file=sys.stderr)
                return 1
            if json_out:
                print(json.dumps(analisar(spec), ensure_ascii=False, indent=2))
            else:
                print(gerar_esqueleto(spec), end="")
        elif comando == "validar":
            if not resto:
                print("uso: ara790 validar spec.json [-- tokens da invocação]",
                      file=sys.stderr)
                return 1
            spec = _ler_spec(resto[0])
            erros = validar_spec(spec)
            if erros:
                for e in erros:
                    print("erro na spec:", e)
                return 1
            print(f"spec '{spec.get('nome')}' válida")
            if "--" in resto:
                tokens = resto[resto.index("--") + 1:]
                inv = validar_invocacao(spec, tokens)
                print(json.dumps(inv, ensure_ascii=False, indent=2))
                return 0 if inv["ok"] else 1
        elif comando == "ajuda":
            if not resto:
                print("uso: ara790 ajuda spec.json [comando]", file=sys.stderr)
                return 1
            spec = _ler_spec(resto[0])
            print(ajuda_texto(spec, resto[1] if len(resto) > 1 else None), end="")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0
