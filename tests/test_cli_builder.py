import copy
import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from py_cli_builder.core import (SPEC_DEMO, ajuda_texto, analisar, gerar_esqueleto,
                                 grafico_svg, relatorio_demo, resumo_texto,
                                 validar_invocacao, validar_spec)
from py_cli_builder.server import criar_servidor


class TestSpec(unittest.TestCase):
    def test_demo_valida(self):
        self.assertEqual(validar_spec(SPEC_DEMO), [])

    def test_duplicados_e_colisoes(self):
        spec = copy.deepcopy(SPEC_DEMO)
        spec["comandos"].append(copy.deepcopy(spec["comandos"][0]))
        spec["comandos"][0]["flags"].append(
            {"nome": "largura", "curta": "l", "tipo": "int"})
        erros = " ".join(validar_spec(spec))
        self.assertIn("comando duplicado", erros)
        self.assertIn("flag duplicada", erros)
        self.assertIn("colide", erros)

    def test_tipos_e_padrao(self):
        spec = {"nome": "x", "comandos": [{"nome": "vai", "flags": [
            {"nome": "n", "tipo": "int", "padrao": "abc"},
            {"nome": "m", "tipo": "opcoes"},
            {"nome": "k", "tipo": "banana"},
            {"nome": "o", "tipo": "str", "obrigatoria": True, "padrao": "z"},
        ]}]}
        erros = " ".join(validar_spec(spec))
        for trecho in ("padrão inválido", "sem lista 'opcoes'", "tipo inválido",
                       "contradição"):
            self.assertIn(trecho, erros)

    def test_nome_invalido(self):
        self.assertTrue(validar_spec({"nome": "Minha CLI!"}))
        self.assertTrue(validar_spec("não é dict"))


class TestAjudaEEsqueleto(unittest.TestCase):
    def test_ajuda_geral_e_comando(self):
        geral = ajuda_texto(SPEC_DEMO)
        self.assertIn("uso: fotos <comando>", geral)
        self.assertIn("redimensionar", geral)
        cmd = ajuda_texto(SPEC_DEMO, "redimensionar")
        self.assertIn("--largura <int>", cmd)
        self.assertIn("padrão: 800", cmd)
        self.assertIn("{png,jpg,webp}", cmd)

    def test_esqueleto_compila_e_e_deterministico(self):
        codigo = gerar_esqueleto(SPEC_DEMO)
        compile(codigo, "fotos.py", "exec")
        self.assertEqual(codigo, gerar_esqueleto(SPEC_DEMO))
        self.assertIn("add_subparsers", codigo)
        self.assertIn("choices=['png', 'jpg', 'webp']", codigo)

    def test_esqueleto_roda(self):
        ns = {}
        exec(gerar_esqueleto(SPEC_DEMO), ns)
        parser = ns["construir_parser"]()
        args = parser.parse_args(["redimensionar", "a.jpg", "-l", "640", "--forcar"])
        self.assertEqual((args.largura, args.formato, args.forcar), (640, "png", True))


class TestInvocacao(unittest.TestCase):
    def test_formas_de_flag(self):
        inv = validar_invocacao(
            SPEC_DEMO, "redimensionar praia.jpg --largura=1024 -f jpg --forcar")
        self.assertTrue(inv["ok"], inv["erros"])
        self.assertEqual(inv["valores"],
                         {"largura": 1024, "formato": "jpg", "forcar": True})
        self.assertEqual(inv["posicionais"], {"entrada": "praia.jpg"})
        inv2 = validar_invocacao(SPEC_DEMO, ["info", "a.png", "--json=false"])
        self.assertEqual(inv2["valores"], {"json": False})

    def test_padrao_e_obrigatoria(self):
        inv = validar_invocacao(SPEC_DEMO, "redimensionar a.jpg")
        self.assertEqual(inv["valores"]["largura"], 800)
        inv = validar_invocacao(SPEC_DEMO, "renomear ~/Fotos --simular")
        self.assertFalse(inv["ok"])
        self.assertIn("obrigatória faltando: --prefixo", " ".join(inv["erros"]))

    def test_erros(self):
        casos = [
            ("apagar tudo", "comando desconhecido"),
            ("redimensionar a.jpg --largura grande", "esperado inteiro"),
            ("redimensionar a.jpg -f gif", "esperado um de"),
            ("redimensionar", "obrigatório faltando"),
            ("info a.png extra", "argumentos a mais"),
            ("info a.png --desconhecida", "flag desconhecida"),
            ("info a.png -z", "flag desconhecida"),
        ]
        for texto, trecho in casos:
            inv = validar_invocacao(SPEC_DEMO, texto)
            self.assertFalse(inv["ok"], texto)
            self.assertIn(trecho, " ".join(inv["erros"]), texto)


class TestDemoGrafico(unittest.TestCase):
    def test_demo_deterministica(self):
        self.assertEqual(relatorio_demo(), relatorio_demo())
        texto = resumo_texto(relatorio_demo())
        self.assertIn("nota", texto)
        self.assertIn("OK    redimensionar", texto)
        self.assertIn("ERRO  apagar", texto)

    def test_metricas_e_nota(self):
        rel = analisar(SPEC_DEMO)
        self.assertTrue(rel["valida"])
        self.assertEqual(rel["metricas"]["comandos"], 3)
        self.assertGreaterEqual(rel["metricas"]["nota"], 90)

    def test_grafico_deterministico(self):
        svg = grafico_svg()
        self.assertEqual(svg, grafico_svg())
        self.assertIn("redimensionar", svg)
        self.assertTrue(svg.startswith("<svg"))


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{caminho}") as r:
            return r.status, r.read().decode()

    def test_health(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        dados = json.loads(corpo)
        self.assertEqual(dados, {"ok": True, "agente": "ara790", "porta": 7900})

    def test_demo_e_pagina(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["nome"], "fotos")
        _, pagina = self._get("/")
        self.assertIn("TELETIPO ARA-790", pagina)
        self.assertIn("IMPRIMIR", pagina)

    def test_post_gerar(self):
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/gerar",
            data=json.dumps({"spec": SPEC_DEMO,
                             "invocacao": "info a.png --json"}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido) as r:
            rel = json.loads(r.read())
        self.assertTrue(rel["valida"])
        self.assertTrue(rel["invocacao"]["ok"])
        self.assertIn("argparse", rel["esqueleto"])


if __name__ == "__main__":
    unittest.main()
