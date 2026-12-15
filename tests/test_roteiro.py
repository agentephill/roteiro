"""Unit tests for the script checks: the anti-AI pass, the review mode and the copy check.
    python3 -I -m unittest discover -s tests -v
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(os.path.dirname(HERE), "skill", "roteiro")
spec = importlib.util.spec_from_file_location("forma", os.path.join(SKILL, "forma.py"))
forma = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forma)


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(SKILL, script), *args], capture_output=True, text=True)
    return p.returncode, p.stdout


class Tmp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def file(self, name, text):
        path = os.path.join(self.dir.name, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path


class AntiIA(Tmp):
    CASES = {
        "abertura genérica": ["Você já se perguntou por que seus Reels não crescem?", "Hoje eu vou te mostrar como usar IA.",
                              "E aí, pessoal! Tudo bem?", "Nos dias de hoje, todo mundo usa IA."],
        "não é só X, é Y": ["Não é só sobre postar, é sobre se conectar.", "Isso não é um app, é um estilo de vida.",
                            "Mais do que uma ferramenta, é uma parceira."],
        "lista de três adjetivos": ["Simples, rápido e eficiente.", "Prático. Poderoso. Intuitivo."],
        "final motivacional": ["Acredite em você e comece hoje mesmo.", "E lembre-se: o sucesso é uma jornada."],
        "afirmação vaga": ["Isso vai aumentar suas vendas em pouco tempo.", "Muita gente economiza tempo com isso."],
        "frase equilibrada demais": ["Menos esforço, mais resultado.", "Quanto mais você posta, mais você cresce.",
                                     "Postar é bom. Postar com estratégia é melhor."],
        "clichê de IA": ["Vamos mergulhar fundo nesse assunto.", "A verdade é que ninguém te conta isso."],
        "travessão": ["O agente responde — e você só aprova."],
    }
    CLEAN = ["Segunda de manhã. 312 e-mails sem resposta.", "Eu parei de responder um por um.",
             "Ele não manda nada sozinho, e é por isso que funciona.", "Comenta AGENTE que eu te mando como montar.",
             "Em 45 dias, 41 rascunhos aprovados e 3 recusados.", "Meu café, meu notebook e minha caixa de entrada.",
             "Não é fácil no começo.", "Isso economizou 5 horas por semana.", "Ontem a Ana perdeu um cliente por isso.",
             "O café é bom e o pão também."]

    def test_each_rule_fires(self):
        for rule, lines in self.CASES.items():
            for line in lines:
                with self.subTest(rule=rule, line=line):
                    self.assertIn(rule, [f[0] for f in forma.ia_flags(line)])

    def test_natural_lines_pass(self):
        for line in self.CLEAN:
            with self.subTest(line=line):
                self.assertEqual(forma.ia_flags(line), [])

    def test_number_makes_a_claim_concrete(self):
        self.assertIn("afirmação vaga", [f[0] for f in forma.ia_flags("Aumentou minhas vendas.")])
        self.assertEqual(forma.ia_flags("Aumentou minhas vendas em 32% em março."), [])
        self.assertEqual(forma.ia_flags("Aumentou minhas vendas em [teu número aqui]."), [])

    def test_cli_table_checks_only_speech_and_screen(self):
        bad = self.file("r.md", "| Tempo | Fala | Na tela | Corte | Por quê |\n|---|---|---|---|---|\n"
                                "| 0-3s | Você já se perguntou isso? | 312 | seco | lacuna de curiosidade |\n"
                                "| 3-6s | Eu parei. | Simples, rápido e eficiente | seco | quebra de padrão — contraste |\n")
        code, out = run("forma.py", "ia", bad)
        self.assertEqual(code, 1)
        self.assertIn("linha 3 (fala) [abertura genérica]", out)
        self.assertIn("linha 4 (na tela) [lista de três adjetivos]", out)
        self.assertNotIn("travessão", out)   # the em dash is in the "Por quê" column, not spoken
        good = self.file("g.md", "| Tempo | Fala | Na tela | Corte |\n|---|---|---|---|\n"
                                 "| 0-3s | Segunda de manhã. 312 e-mails sem resposta. | 312 | seco |\n")
        self.assertEqual(run("forma.py", "ia", good), (0, "ok: nenhuma marca de texto de IA\n"))


class Revisa(Tmp):
    def metrics(self):
        m = {"duration_s": 20.0, "speech": {"reliable": True, "wps_talking": 2.6, "starts_s": 0.6},
             "hook": {"first_sentence_ends_s": 2.9}, "beats": {"count": 5}, "onscreen_text": {"lines": 9}}
        return self.file("metrics.json", json.dumps(m))

    def test_weak_script_is_scored_down(self):
        s = self.file("s.md", "| Tempo | Fala | Na tela | Corte |\n|---|---|---|---|\n"
                              "| 0-3s | Você já se perguntou por que tanta gente posta todos os dias e mesmo assim não cresce nada? | | seco |\n"
                              "| 3-8s | Não é só sobre postar, é sobre estratégia. | ESTRATÉGIA | seco |\n"
                              "| 8-12s | Simples, rápido e eficiente. | | seco |\n"
                              "| 12-16s | Acredite em você. | FOCO | seco |\n")
        code, out = run("forma.py", "revisa", s, self.metrics())
        self.assertEqual(code, 1)
        for expected in ("fala longa pro tempo", "abertura genérica", "gancho sem nada específico", "gancho demora",
                         "não é só X, é Y", "lista de três adjetivos", "sem texto na tela", "final motivacional",
                         "última batida sem chamada", "nenhuma prova concreta"):
            self.assertIn(expected, out)
        nota = float(out.split("nota geral: ")[1].split("/")[0])
        self.assertLess(nota, 5)

    def test_good_script_passes(self):
        s = self.file("s.md", "| Tempo | Fala | Na tela | Corte |\n|---|---|---|---|\n"
                              "| 0-3s | Segunda de manhã. 312 e-mails sem resposta. | 312 | seco |\n"
                              "| 3-6s | Eu parei de responder um por um. | caixa de entrada | seco |\n"
                              "| 6-11s | Agora um agente escreve os rascunhos e eu só aprovo. | tela do rascunho | seco |\n"
                              "| 11-16s | Ele não manda nada sozinho, e é por isso que funciona. | NADA SAI SOZINHO | seco |\n"
                              "| 16-20s | Comenta AGENTE que eu te mando como montar. | COMENTA AGENTE | fim |\n")
        code, out = run("forma.py", "revisa", s, self.metrics())
        self.assertEqual(code, 0, out)
        self.assertIn("nota geral: 10.0/10", out)

    def test_plain_text_script_without_reference(self):
        s = self.file("s.txt", "Hoje eu vou te mostrar 3 erros.\nO primeiro é postar sem gancho.\nComenta ERRO.\n")
        code, out = run("forma.py", "revisa", s)
        self.assertEqual(code, 1)
        self.assertIn("batida 1", out)
        self.assertIn("abertura genérica", out)
        self.assertIn("sem referência", out)

    def test_placeholders_are_listed(self):
        s = self.file("s.txt", "Em [teu número aqui] dias eu mudei isso.\nComenta GUIA.\n")
        self.assertIn("falta preencher: [teu número aqui]", run("forma.py", "revisa", s)[1])


class Checa(Tmp):
    def test_copy_across_lines_and_header_rows(self):
        ref = self.file("ref.txt", "Na tela: 4 SINAIS de que o corpo pede descanso. A partir de hoje a sua caixa é minha.\n")
        header_only = self.file("h.md", "| Tempo | Fala | Na tela | Corte |\n|---|---|---|---|\n"
                                        "| 0-3s | Três avisos que eu ignorei | 4 SINAIS | seco |\n")
        self.assertEqual(run("checa.py", header_only, ref)[0], 0)
        copy = self.file("c.md", "| Tempo | Fala | Na tela | Corte |\n|---|---|---|---|\n"
                                 "| 0-3s | Olha, a partir de | ROSTO | seco |\n| 3-6s | hoje a sua caixa mudou | PRINT | seco |\n")
        code, out = run("checa.py", copy, ref)
        self.assertEqual(code, 1)
        self.assertIn("a partir de hoje a sua caixa", out)


if __name__ == "__main__":
    unittest.main()
