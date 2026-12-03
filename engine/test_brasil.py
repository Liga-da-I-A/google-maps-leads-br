"""Testes offline da camada brasileira (engine/brasil.py): sem rede, sem Chrome.
Rodar com: python3 engine/test_brasil.py  (no Windows: py engine/test_brasil.py)"""
import json, os, sys, unittest, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brasil  # noqa: E402


class Telefone(unittest.TestCase):
    def test_tipos(self):
        casos = {
            "+55 11 98765-4321": ("11987654321", "celular"),
            "(11) 98765-4321": ("11987654321", "celular"),
            "011 98765-4321": ("11987654321", "celular"),
            "0 21 31 99876-5432": ("31998765432", "celular"),
            "(31) 3456-7890": ("3134567890", "fixo"),
            "+55 48 3222-1100": ("4832221100", "fixo"),
            "0800 123 4567": ("08001234567", "0800"),
            "4004-1234": ("40041234", "numero_unico"),
            "+1 512-555-0101": ("15125550101", "internacional"),
            "(20) 98765-4321": ("20987654321", ""),  # DDD 20 não existe
            "": ("", ""),
        }
        for raw, esperado in casos.items():
            self.assertEqual(brasil.phone_br(raw), esperado, raw)

    def test_link_so_para_celular(self):
        self.assertEqual(brasil.phone_fields({"phone": "(11) 98765-4321"}),
                         {"telefone_tipo": "celular", "whatsapp": "https://wa.me/5511987654321"})
        self.assertEqual(brasil.phone_fields({"phone": "(11) 3456-7890"})["whatsapp"], "")


class Radar(unittest.TestCase):
    def test_whatsapp_do_site(self):
        self.assertEqual(brasil.find_whatsapp('<a href="https://wa.me/5511987654321?text=Oi">'),
                         "https://wa.me/5511987654321")
        self.assertEqual(brasil.find_whatsapp('href="https://api.whatsapp.com/send?text=oi&amp;phone=%2B5531998765432"'),
                         "https://wa.me/5531998765432")
        self.assertEqual(brasil.find_whatsapp('<a href="https://wa.me/message/ABC123XYZ">'),
                         "https://wa.me/message/ABC123XYZ")
        self.assertEqual(brasil.find_whatsapp('<a href="https://wa.me/123">'), "")
        self.assertEqual(brasil.find_whatsapp(""), "")

    def test_atendimento_e_agendamento(self):
        html = ('<script src="//code.jivosite.com/widget/abc"></script>'
                '<script src="https://d335luupugsy2.cloudfront.net/js/loader-scripts/x.js"></script>'
                '<a href="https://www.doctoralia.com.br/dra-x">Agende</a>')
        r = brasil.radar_site(html)
        self.assertEqual(r["atendimento_site"], "JivoChat; RD Station")
        self.assertEqual(r["agendamento_online"], "Doctoralia")

    def test_site_sem_nada_e_site_que_nao_abriu(self):
        self.assertEqual(brasil.radar_site("<html><body>Oi</body></html>"),
                         {"whatsapp_site": "", "atendimento_site": "nenhum", "agendamento_online": "nenhum", "cnpj": ""})
        self.assertEqual(brasil.radar_site(""), dict.fromkeys(brasil.RADAR_FIELDS, ""))


class Cnpj(unittest.TestCase):
    def test_digito_verificador(self):
        self.assertTrue(brasil.cnpj_valid("11.222.333/0001-81"))
        self.assertTrue(brasil.cnpj_valid("00000000000191"))  # Banco do Brasil
        self.assertFalse(brasil.cnpj_valid("11.222.333/0001-82"))
        self.assertFalse(brasil.cnpj_valid("11.111.111/1111-11"))

    def test_alfanumerico(self):
        base = "12ABC34501DE"
        c = base + brasil._dv(base)
        self.assertTrue(brasil.cnpj_valid(c))
        self.assertEqual(brasil.find_cnpj(f"<footer>CNPJ {brasil.fmt_cnpj(c)}</footer>"), brasil.fmt_cnpj(c))

    def test_acha_no_rodape(self):
        html = '<footer><p>Clínica X Ltda — CNPJ: 11.222.333/0001-81</p><span>11.222.333/0001-82</span></footer>'
        self.assertEqual(brasil.find_cnpj(html), "11.222.333/0001-81")
        self.assertEqual(brasil.find_cnpj("<p>CNPJ nº 11222333000181</p>"), "11.222.333/0001-81")
        self.assertEqual(brasil.find_cnpj("<p>pedido 11222333000181</p>"), "")  # 14 dígitos soltos sem o rótulo

    def test_brasilapi(self):
        resposta = {"razao_social": "CLINICA X LTDA", "porte": "MICRO EMPRESA", "opcao_pelo_mei": False,
                    "data_inicio_atividade": "2015-03-10", "cnae_fiscal": 8630504,
                    "cnae_fiscal_descricao": "Atividade odontológica", "descricao_situacao_cadastral": "ATIVA",
                    "qsa": [{"nome_socio": "FULANO"}], "email": "contador@x.com"}
        urls = []
        got = brasil.lookup_cnpj("11.222.333/0001-81", get=lambda u: urls.append(u) or resposta)
        self.assertEqual(urls, ["https://brasilapi.com.br/api/cnpj/v1/11222333000181"])
        self.assertEqual(got, {"razao_social": "CLINICA X LTDA", "porte": "ME", "abertura": "2015-03-10",
                               "cnae": "8630504 Atividade odontológica", "situacao": "ATIVA"})
        self.assertNotIn("FULANO", json.dumps(got))  # sócios ficam de fora
        self.assertEqual(brasil.cnpj_row({"porte": "DEMAIS", "opcao_pelo_mei": True})["porte"], "MEI")

    def test_brasilapi_falha_vira_vazio(self):
        def nao_achou(u):
            raise urllib.error.HTTPError(u, 404, "Not Found", {}, None)
        self.assertEqual(brasil.lookup_cnpj("11222333000181", get=nao_achou), dict.fromkeys(brasil.CNPJ_FIELDS, ""))
        chamadas = []
        def fora(u):
            chamadas.append(u)
            raise OSError("timeout")
        self.assertEqual(brasil.lookup_cnpj("11222333000181", get=fora, wait=0), dict.fromkeys(brasil.CNPJ_FIELDS, ""))
        self.assertEqual(len(chamadas), 3)
        self.assertEqual(brasil.lookup_cnpj("123", get=fora), dict.fromkeys(brasil.CNPJ_FIELDS, ""))


class Score(unittest.TestCase):
    def test_reclamacoes(self):
        reviews = json.dumps([{"Rating": 1, "Description": "Demorou 3 dias pra responder no WhatsApp"},
                              {"Rating": 2, "Description": "Liguei várias vezes e ninguém atende"},
                              {"Rating": 5, "Description": "Ótimo atendimento"}])
        self.assertEqual(brasil.complaints(reviews), 2)
        self.assertEqual(brasil.complaints("não é json"), 0)

    def test_score_alto_com_motivo(self):
        r = {"review_count": "340", "review_rating": "4.1", "website": "https://x.com.br", "phone": "(11) 3456-7890",
             "atendimento_site": "nenhum", "agendamento_online": "nenhum", "whatsapp_site": "https://wa.me/5511987654321",
             "reclamacoes_atendimento": "3"}
        s, motivo = brasil.score(r)
        self.assertEqual(s, 100)
        self.assertEqual(motivo, "340 avaliações · sem chat no site · sem agendamento online · WhatsApp no site · "
                                 "3 reclamações de atendimento · nota 4,1")

    def test_quem_ja_tem_chat_pontua_menos(self):
        r = {"review_count": "340", "website": "https://x.com.br", "atendimento_site": "Blip",
             "agendamento_online": "Doctoralia", "phone": "(11) 3456-7890"}
        s, motivo = brasil.score(r)
        self.assertEqual(s, 30)
        self.assertEqual(motivo, "340 avaliações · já usa Blip")

    def test_site_que_nao_abriu_nao_conta_como_sem_chat(self):
        s, motivo = brasil.score({"website": "https://x.com.br", "atendimento_site": "", "phone": "(11) 98765-4321"})
        self.assertEqual((s, motivo), (15, "celular no Maps"))

    def test_sem_site_e_reserva_pelo_google(self):
        s, motivo = brasil.score({"review_count": "12", "reservations": "https://booking.example"})
        self.assertEqual((s, motivo), (21, "12 avaliações · sem site"))

    def test_enrich(self):
        r = brasil.enrich({"phone": "(11) 98765-4321", "user_reviews": '[{"Description": "sem resposta"}]'})
        self.assertEqual((r["telefone_tipo"], r["reclamacoes_atendimento"], r["score_ia"]), ("celular", "1", 50))
        self.assertNotIn("score_ia", brasil.enrich({"phone": ""}, radar=False))


if __name__ == "__main__":
    unittest.main()
