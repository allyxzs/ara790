"""Núcleo do ARA 790 — Py CLI Builder.

A partir de uma spec JSON de CLI, valida a spec, gera o texto de ajuda
de cada comando, valida invocações de exemplo e imprime um esqueleto
Python (argparse) determinístico. Tudo local, só biblioteca padrão.
"""
import re
import shlex

TIPOS = ("str", "int", "float", "bool", "opcoes")
NOME_OK = re.compile(r"^[a-z][a-z0-9_-]*$")

SPEC_DEMO = {
    "nome": "fotos",
    "descricao": "Organiza e converte fotos da família.",
    "versao": "1.2.0",
    "comandos": [
        {
            "nome": "redimensionar",
            "ajuda": "Redimensiona uma foto mantendo a proporção.",
            "argumentos": [
                {"nome": "entrada", "tipo": "str", "ajuda": "arquivo de entrada"},
            ],
            "flags": [
                {"nome": "largura", "curta": "l", "tipo": "int", "padrao": 800,
                 "ajuda": "largura máxima em pixels"},
                {"nome": "formato", "curta": "f", "tipo": "opcoes",
                 "opcoes": ["png", "jpg", "webp"], "padrao": "png",
                 "ajuda": "formato de saída"},
                {"nome": "forcar", "tipo": "bool", "ajuda": "sobrescreve a saída"},
            ],
        },
        {
            "nome": "renomear",
            "ajuda": "Renomeia fotos pelo padrão ano-mês.",
            "argumentos": [
                {"nome": "pasta", "tipo": "str", "ajuda": "pasta das fotos"},
            ],
            "flags": [
                {"nome": "prefixo", "curta": "p", "tipo": "str", "obrigatoria": True,
                 "ajuda": "prefixo dos novos nomes"},
                {"nome": "simular", "curta": "s", "tipo": "bool",
                 "ajuda": "só mostra o que faria"},
            ],
        },
        {
            "nome": "info",
            "ajuda": "Mostra dimensões e tamanho de uma foto.",
            "argumentos": [
                {"nome": "arquivo", "tipo": "str", "ajuda": "foto a inspecionar"},
            ],
            "flags": [
                {"nome": "json", "tipo": "bool", "ajuda": "saída em JSON"},
            ],
        },
    ],
}

INVOCACOES_DEMO = [
    "redimensionar praia.jpg --largura=1024 -f jpg --forcar",
    "renomear ~/Fotos -p viagem --simular",
    "redimensionar praia.jpg --largura grande",
    "apagar tudo --forcar",
]


def _comandos(spec):
    cmds = spec.get("comandos")
    if isinstance(cmds, list) and cmds:
        return [c for c in cmds if isinstance(c, dict)]
    return [{"nome": spec.get("nome", "cli"), "ajuda": spec.get("descricao", ""),
             "argumentos": spec.get("argumentos", []), "flags": spec.get("flags", [])}]


def _flags(cmd):
    return [f for f in cmd.get("flags", []) if isinstance(f, dict)]


def _args(cmd):
    return [a for a in cmd.get("argumentos", []) if isinstance(a, dict)]


def _checa_valor(tipo, valor, opcoes=None):
    """Retorna (ok, valor_convertido_ou_mensagem)."""
    if tipo == "bool":
        if isinstance(valor, bool):
            return True, valor
        v = str(valor).strip().lower()
        if v in ("true", "1", "sim", "yes"):
            return True, True
        if v in ("false", "0", "nao", "não", "no"):
            return True, False
        return False, f"esperado true/false, veio {valor!r}"
    if tipo == "int":
        try:
            if isinstance(valor, bool) or (isinstance(valor, float) and not valor.is_integer()):
                raise ValueError
            return True, int(str(valor), 10) if isinstance(valor, str) else int(valor)
        except (ValueError, TypeError):
            return False, f"esperado inteiro, veio {valor!r}"
    if tipo == "float":
        try:
            return True, float(str(valor).replace(",", "."))
        except (ValueError, TypeError):
            return False, f"esperado número, veio {valor!r}"
    if tipo == "opcoes":
        if opcoes and valor not in opcoes:
            return False, f"esperado um de {', '.join(map(str, opcoes))}, veio {valor!r}"
        return True, valor
    return True, str(valor)


def validar_spec(spec):
    """Lista de erros da spec (vazia = spec válida)."""
    erros = []
    if not isinstance(spec, dict):
        return ["spec precisa ser um objeto JSON"]
    nome = spec.get("nome", "")
    if not nome or not NOME_OK.match(str(nome)):
        erros.append(f"nome da CLI inválido: {nome!r} (use minúsculas, dígitos, - ou _)")
    vistos_cmd = set()
    for cmd in _comandos(spec):
        cn = cmd.get("nome", "")
        if not cn or not NOME_OK.match(str(cn)):
            erros.append(f"nome de comando inválido: {cn!r}")
        if cn in vistos_cmd:
            erros.append(f"comando duplicado: {cn}")
        vistos_cmd.add(cn)
        vistos_flag, vistos_curta, vistos_arg = set(), set(), set()
        for a in _args(cmd):
            an = a.get("nome", "")
            if not an or not NOME_OK.match(str(an)):
                erros.append(f"{cn}: argumento inválido: {an!r}")
            if an in vistos_arg:
                erros.append(f"{cn}: argumento duplicado: {an}")
            vistos_arg.add(an)
            if a.get("tipo", "str") not in TIPOS or a.get("tipo") == "bool":
                erros.append(f"{cn}: tipo inválido no argumento {an}: {a.get('tipo')!r}")
            if a.get("tipo") == "opcoes" and not a.get("opcoes"):
                erros.append(f"{cn}: argumento {an} do tipo opcoes sem lista 'opcoes'")
        for f in _flags(cmd):
            fn = f.get("nome", "")
            if not fn or not NOME_OK.match(str(fn)):
                erros.append(f"{cn}: flag inválida: {fn!r}")
            if fn in vistos_flag:
                erros.append(f"{cn}: flag duplicada: --{fn}")
            vistos_flag.add(fn)
            curta = f.get("curta")
            if curta is not None:
                if not (isinstance(curta, str) and len(curta) == 1 and curta.isalpha()):
                    erros.append(f"{cn}: curta inválida em --{fn}: {curta!r} (uma letra)")
                elif curta in vistos_curta:
                    erros.append(f"{cn}: curta -{curta} colide (usada por mais de uma flag)")
                vistos_curta.add(curta)
            tipo = f.get("tipo", "str")
            if tipo not in TIPOS:
                erros.append(f"{cn}: tipo inválido em --{fn}: {tipo!r}")
                continue
            if tipo == "opcoes" and not f.get("opcoes"):
                erros.append(f"{cn}: --{fn} do tipo opcoes sem lista 'opcoes'")
            if "padrao" in f:
                ok, msg = _checa_valor(tipo, f["padrao"], f.get("opcoes"))
                if not ok:
                    erros.append(f"{cn}: padrão inválido em --{fn}: {msg}")
            if f.get("obrigatoria") and "padrao" in f:
                erros.append(f"{cn}: --{fn} é obrigatória mas tem padrão (contradição)")
    return erros


def _metrica_flag(f):
    partes = [f"--{f['nome']}"]
    if f.get("curta"):
        partes.insert(0, f"-{f['curta']}")
    tipo = f.get("tipo", "str")
    if tipo != "bool":
        partes.append("{" + ",".join(map(str, f["opcoes"])) + "}" if tipo == "opcoes"
                      else f"<{tipo}>")
    return " ".join(partes)


def ajuda_texto(spec, comando=None):
    """Texto de ajuda (geral ou de um comando), estilo --help."""
    nome = spec.get("nome", "cli")
    cmds = _comandos(spec)
    if comando is None and spec.get("comandos"):
        linhas = [f"uso: {nome} <comando> [opções]"]
        if spec.get("descricao"):
            linhas += ["", spec["descricao"]]
        linhas += ["", "comandos:"]
        largura = max(len(c["nome"]) for c in cmds)
        for c in cmds:
            linhas.append(f"  {c['nome']:<{largura}}  {c.get('ajuda', '')}".rstrip())
        linhas += ["", f"rode '{nome} <comando> --help' para detalhes de um comando."]
        return "\n".join(linhas) + "\n"
    cmd = next((c for c in cmds if c["nome"] == comando), cmds[0] if cmds else None)
    if cmd is None:
        return ""
    uso = [nome] + ([cmd["nome"]] if spec.get("comandos") else [])
    uso += [f"<{a['nome']}>" if a.get("obrigatorio", True) else f"[{a['nome']}]"
            for a in _args(cmd)]
    if _flags(cmd):
        uso.append("[opções]")
    linhas = ["uso: " + " ".join(uso)]
    if cmd.get("ajuda"):
        linhas += ["", cmd["ajuda"]]
    if _args(cmd):
        linhas += ["", "argumentos:"]
        for a in _args(cmd):
            linhas.append(f"  {a['nome']:<16} {a.get('ajuda', '')}".rstrip())
    if _flags(cmd):
        linhas += ["", "opções:"]
        for f in _flags(cmd):
            extra = []
            if f.get("obrigatoria"):
                extra.append("obrigatória")
            if "padrao" in f:
                extra.append(f"padrão: {f['padrao']}")
            sufixo = f" ({'; '.join(extra)})" if extra else ""
            linhas.append(f"  {_metrica_flag(f):<28} {f.get('ajuda', '')}{sufixo}".rstrip())
    linhas.append("  -h, --help" + " " * 18 + "mostra esta ajuda")
    return "\n".join(linhas) + "\n"


def validar_invocacao(spec, invocacao):
    """Valida tokens (lista ou string) contra a spec; devolve valores e erros."""
    tokens = shlex.split(invocacao) if isinstance(invocacao, str) else list(invocacao)
    cmds = _comandos(spec)
    erros, valores, posicionais = [], {}, {}
    if spec.get("comandos"):
        if not tokens:
            return {"ok": False, "comando": None, "valores": {}, "posicionais": {},
                    "erros": ["nenhum comando informado"]}
        cmd = next((c for c in cmds if c["nome"] == tokens[0]), None)
        if cmd is None:
            return {"ok": False, "comando": None, "valores": {}, "posicionais": {},
                    "erros": [f"comando desconhecido: {tokens[0]} "
                              f"(válidos: {', '.join(c['nome'] for c in cmds)})"]}
        resto = tokens[1:]
    else:
        cmd, resto = cmds[0], tokens
    por_nome = {f["nome"]: f for f in _flags(cmd)}
    por_curta = {f["curta"]: f for f in _flags(cmd) if f.get("curta")}
    vistos, livres, so_posicionais, i = set(), [], False, 0

    def registrar(flag, bruto):
        tipo = flag.get("tipo", "str")
        ok, valor = _checa_valor(tipo, bruto, flag.get("opcoes"))
        if ok:
            valores[flag["nome"]] = valor
            vistos.add(flag["nome"])
        else:
            erros.append(f"--{flag['nome']}: {valor}")

    while i < len(resto):
        tok = resto[i]
        i += 1
        if so_posicionais or not tok.startswith("-") or tok == "-":
            livres.append(tok)
        elif tok == "--":
            so_posicionais = True
        elif tok.startswith("--"):
            corpo = tok[2:]
            nome_f, sep, bruto = corpo.partition("=")
            flag = por_nome.get(nome_f)
            if flag is None:
                erros.append(f"flag desconhecida: --{nome_f}")
            elif flag.get("tipo", "str") == "bool":
                registrar(flag, bruto if sep else True)
            elif sep:
                registrar(flag, bruto)
            elif i < len(resto):
                registrar(flag, resto[i]); i += 1
            else:
                erros.append(f"--{nome_f} precisa de um valor")
        else:  # curtas: -l 800, -l=800, -sf (bools agrupadas)
            corpo = tok[1:]
            nome_f, sep, bruto = corpo.partition("=")
            if len(nome_f) > 1 and all(c in por_curta and
                                       por_curta[c].get("tipo") == "bool" for c in nome_f):
                for c in nome_f:
                    registrar(por_curta[c], True)
                continue
            flag = por_curta.get(nome_f[:1]) if nome_f else None
            if flag is None:
                erros.append(f"flag desconhecida: -{nome_f[:1]}")
            elif flag.get("tipo", "str") == "bool":
                registrar(flag, bruto if sep else True)
            elif sep:
                registrar(flag, bruto)
            elif len(nome_f) > 1:
                registrar(flag, nome_f[1:])
            elif i < len(resto):
                registrar(flag, resto[i]); i += 1
            else:
                erros.append(f"-{nome_f} (--{flag['nome']}) precisa de um valor")
    args = _args(cmd)
    for pos, a in enumerate(args):
        if pos < len(livres):
            ok, valor = _checa_valor(a.get("tipo", "str"), livres[pos], a.get("opcoes"))
            if ok:
                posicionais[a["nome"]] = valor
            else:
                erros.append(f"argumento {a['nome']}: {valor}")
        elif a.get("obrigatorio", True):
            erros.append(f"argumento obrigatório faltando: {a['nome']}")
    if len(livres) > len(args):
        erros.append(f"argumentos a mais: {' '.join(livres[len(args):])}")
    for f in _flags(cmd):
        if f["nome"] not in valores:
            if f.get("obrigatoria"):
                erros.append(f"flag obrigatória faltando: --{f['nome']}")
            elif "padrao" in f:
                valores[f["nome"]] = _checa_valor(f.get("tipo", "str"), f["padrao"],
                                                   f.get("opcoes"))[1]
            elif f.get("tipo") == "bool":
                valores[f["nome"]] = False
    return {"ok": not erros, "comando": cmd["nome"], "valores": valores,
            "posicionais": posicionais, "erros": erros}


def _py_valor(v):
    return repr(v)


def gerar_esqueleto(spec):
    """Esqueleto Python argparse determinístico a partir da spec."""
    nome = spec.get("nome", "cli")
    cmds = _comandos(spec)
    linhas = [
        "#!/usr/bin/env python3",
        f'"""{nome} — {spec.get("descricao", "CLI gerada pelo ARA 790 Py CLI Builder.")}',
        "",
        "Esqueleto gerado pelo ARA 790 (Py CLI Builder). Preencha os handlers.",
        '"""',
        "import argparse",
        "import sys",
        "",
        f'VERSAO = {_py_valor(spec.get("versao", "0.1.0"))}',
        "",
        "",
    ]
    for cmd in cmds:
        fn = "cmd_" + re.sub(r"[^a-z0-9]+", "_", cmd["nome"].lower())
        linhas += [f"def {fn}(args):",
                   f'    """{cmd.get("ajuda", cmd["nome"])}"""',
                   f'    print("{cmd["nome"]}:", vars(args))  # TODO: implementar',
                   "    return 0", "", ""]
    linhas += ["def construir_parser():",
               f'    parser = argparse.ArgumentParser(prog={_py_valor(nome)}, '
               f'description={_py_valor(spec.get("descricao", ""))})',
               f'    parser.add_argument("--version", action="version", '
               f'version=f"{{parser.prog}} {{VERSAO}}")']
    if spec.get("comandos"):
        linhas.append('    sub = parser.add_subparsers(dest="comando", required=True)')
    for cmd in cmds:
        if spec.get("comandos"):
            linhas.append(f'    p = sub.add_parser({_py_valor(cmd["nome"])}, '
                          f'help={_py_valor(cmd.get("ajuda", ""))})')
            alvo = "p"
        else:
            alvo = "parser"
        for a in _args(cmd):
            tipo_py = {"int": "int", "float": "float"}.get(a.get("tipo", "str"))
            kw = [f'help={_py_valor(a.get("ajuda", ""))}']
            if tipo_py:
                kw.insert(0, f"type={tipo_py}")
            if a.get("tipo") == "opcoes":
                kw.insert(0, f"choices={_py_valor(a.get('opcoes', []))}")
            if not a.get("obrigatorio", True):
                kw.append('nargs="?"')
            linhas.append(f'    {alvo}.add_argument({_py_valor(a["nome"])}, '
                          f'{", ".join(kw)})')
        for f in _flags(cmd):
            nomes = ([f"-{f['curta']}"] if f.get("curta") else []) + [f"--{f['nome']}"]
            kw = [f'help={_py_valor(f.get("ajuda", ""))}']
            tipo = f.get("tipo", "str")
            if tipo == "bool":
                kw.insert(0, 'action="store_true"')
            else:
                if tipo in ("int", "float"):
                    kw.insert(0, f"type={tipo}")
                if tipo == "opcoes":
                    kw.insert(0, f"choices={_py_valor(f.get('opcoes', []))}")
                if "padrao" in f:
                    kw.append(f"default={_py_valor(_checa_valor(tipo, f['padrao'], f.get('opcoes'))[1])}")
                if f.get("obrigatoria"):
                    kw.append("required=True")
            linhas.append(f'    {alvo}.add_argument('
                          f'{", ".join(_py_valor(n) for n in nomes)}, {", ".join(kw)})')
        if spec.get("comandos"):
            fn = "cmd_" + re.sub(r"[^a-z0-9]+", "_", cmd["nome"].lower())
            linhas.append(f"    p.set_defaults(handler={fn})")
    linhas += ["    return parser", "", "",
               "def main(argv=None):",
               "    parser = construir_parser()",
               "    args = parser.parse_args(argv)"]
    if spec.get("comandos"):
        linhas.append("    return args.handler(args)")
    else:
        fn = "cmd_" + re.sub(r"[^a-z0-9]+", "_", cmds[0]["nome"].lower())
        linhas.append(f"    return {fn}(args)")
    linhas += ["", "", 'if __name__ == "__main__":',
               "    sys.exit(main())", ""]
    return "\n".join(linhas)


def metricas(spec):
    cmds = _comandos(spec)
    flags = [f for c in cmds for f in _flags(c)]
    args = [a for c in cmds for a in _args(c)]
    com_ajuda = sum(1 for c in cmds if c.get("ajuda")) + \
        sum(1 for f in flags if f.get("ajuda")) + sum(1 for a in args if a.get("ajuda"))
    total_itens = len(cmds) + len(flags) + len(args)
    erros = validar_spec(spec)
    nota = 100 - 15 * len(erros)
    if total_itens:
        nota -= round(30 * (1 - com_ajuda / total_itens))
    if flags:
        nota -= round(10 * (1 - sum(1 for f in flags if f.get("curta")) / len(flags)))
    return {
        "comandos": len(cmds), "flags": len(flags), "argumentos": len(args),
        "flags_com_curta": sum(1 for f in flags if f.get("curta")),
        "flags_com_padrao": sum(1 for f in flags if "padrao" in f),
        "itens_com_ajuda": com_ajuda, "itens": total_itens,
        "erros": len(erros), "nota": max(0, min(100, nota)),
    }


def analisar(spec):
    erros = validar_spec(spec)
    return {
        "nome": spec.get("nome", "cli") if isinstance(spec, dict) else "cli",
        "valida": not erros, "erros": erros,
        "metricas": metricas(spec) if isinstance(spec, dict) else {},
        "ajuda": ajuda_texto(spec) if isinstance(spec, dict) else "",
        "ajuda_comandos": {c["nome"]: ajuda_texto(spec, c["nome"])
                           for c in _comandos(spec)} if isinstance(spec, dict) else {},
        "esqueleto": gerar_esqueleto(spec) if isinstance(spec, dict) and not erros else "",
    }


def relatorio_demo():
    rel = analisar(SPEC_DEMO)
    rel["invocacoes"] = [{"invocacao": inv, **validar_invocacao(SPEC_DEMO, inv)}
                         for inv in INVOCACOES_DEMO]
    return rel


def resumo_texto(rel):
    m = rel["metricas"]
    linhas = [
        f"ARA 790 — Py CLI Builder · spec '{rel['nome']}' "
        f"({'válida' if rel['valida'] else 'COM ERROS'})",
        f"comandos {m['comandos']} · flags {m['flags']} "
        f"({m['flags_com_curta']} com curta, {m['flags_com_padrao']} com padrão) · "
        f"argumentos {m['argumentos']} · nota {m['nota']}/100",
        "",
        rel["ajuda"].rstrip(),
        "",
        "invocações de exemplo:",
    ]
    for inv in rel.get("invocacoes", []):
        if inv["ok"]:
            linhas.append(f"  OK    {inv['invocacao']}  -> {inv['posicionais']} {inv['valores']}")
        else:
            linhas.append(f"  ERRO  {inv['invocacao']}  -> {'; '.join(inv['erros'])}")
    if rel["erros"]:
        linhas += ["", "erros da spec:"] + [f"  - {e}" for e in rel["erros"]]
    linhas += ["", f"esqueleto argparse: {len(rel['esqueleto'].splitlines())} linhas "
                   "(rode 'ara790 gerar exemplo/spec.json' para ver)"]
    return "\n".join(linhas) + "\n"


def grafico_svg(spec=None):
    """Fita de papel contínuo com barras por comando (determinístico)."""
    spec = spec or SPEC_DEMO
    cmds = _comandos(spec)
    m = metricas(spec)
    larg, alt = 760, 150 + 64 * len(cmds)
    maximo = max([len(_flags(c)) + len(_args(c)) for c in cmds] + [1])
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{alt}" '
        f'viewBox="0 0 {larg} {alt}" font-family="monospace">',
        f'<rect width="{larg}" height="{alt}" fill="#f4ecd8"/>',
    ]
    for y in range(18, alt, 34):  # furos da fita contínua
        partes.append(f'<circle cx="26" cy="{y}" r="7" fill="#d8cba6"/>')
        partes.append(f'<circle cx="{larg - 26}" cy="{y}" r="7" fill="#d8cba6"/>')
    partes += [
        f'<text x="64" y="46" font-size="21" fill="#33302a">'
        f'ARA 790 · {spec.get("nome", "cli")} · nota {m["nota"]}/100</text>',
        f'<line x1="64" y1="60" x2="{larg - 64}" y2="60" stroke="#b0413e" stroke-width="2"/>',
    ]
    y = 96
    for c in cmds:
        n = len(_flags(c)) + len(_args(c))
        w = int(430 * n / maximo)
        partes.append(f'<text x="64" y="{y + 15}" font-size="15" fill="#33302a">'
                      f'{c["nome"]}</text>')
        partes.append(f'<rect x="240" y="{y}" width="{w}" height="20" fill="#2e5e4e"/>')
        partes.append(f'<text x="{248 + w}" y="{y + 15}" font-size="14" fill="#33302a">'
                      f'{len(_args(c))} arg · {len(_flags(c))} flags</text>')
        y += 64
    partes.append(f'<text x="64" y="{alt - 22}" font-size="13" fill="#6b6455">'
                  f'{m["comandos"]} comandos · {m["flags"]} flags · '
                  f'{m["itens_com_ajuda"]}/{m["itens"]} itens com ajuda</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
