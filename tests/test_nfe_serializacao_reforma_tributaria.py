#!/usr/bin/env python
# *-* encoding: utf8 *-*

"""Tests for Reforma Tributaria IBS/CBS/IS serialization (NT 2025.002-RTC)."""

import datetime
import unittest
from decimal import Decimal

from lxml import etree

from pynfe.entidades.cliente import Cliente
from pynfe.entidades.emitente import Emitente
from pynfe.entidades.notafiscal import NotaFiscal
from pynfe.entidades.fonte_dados import _fonte_dados
from pynfe.processamento.assinatura import AssinaturaA1
from pynfe.processamento.serializacao import SerializacaoXML
from pynfe.utils.flags import CODIGO_BRASIL, NAMESPACE_NFE


# Official NF-e XSDs, PL_010h v1.03 (portal "Esquemas XML", NT 2026.005/2026.006/2026.008).
XSD_NFE_RTC = "./tests/fixtures/xsd_rtc/nfe/nfe_v4.00.xsd"


class ReformaTributariaSerializacaoTestCase(unittest.TestCase):
    """Tests for IBSCBS (Reforma Tributaria) XML serialization per NT 2025.002-RTC."""

    def setUp(self):
        self.certificado = "./tests/certificado.pfx"
        self.senha = bytes("123456", "utf-8")
        self.uf = "pr"
        self.homologacao = True
        self.ns = {"ns": NAMESPACE_NFE}

    def _emitente(self):
        return Emitente(
            razao_social="NF-E EMITIDA EM AMBIENTE DE HOMOLOGACAO - SEM VALOR FISCAL",
            nome_fantasia="Empresa Teste",
            cnpj="99999999000199",
            codigo_de_regime_tributario="3",
            inscricao_estadual="9999999999",
            inscricao_municipal="12345",
            cnae_fiscal="9999999",
            endereco_logradouro="Rua da Paz",
            endereco_numero="666",
            endereco_bairro="Sossego",
            endereco_municipio="Paranavaí",
            endereco_uf="PR",
            endereco_cep="87704000",
            endereco_pais=CODIGO_BRASIL,
        )

    def _cliente(self):
        return Cliente(
            razao_social="JOSE DA SILVA",
            tipo_documento="CPF",
            email="email@email.com",
            numero_documento="12345678900",
            indicador_ie=9,
            endereco_logradouro="Rua dos Bobos",
            endereco_numero="Zero",
            endereco_bairro="Aquele Mesmo",
            endereco_municipio="Brasilia",
            endereco_uf="DF",
            endereco_cep="12345123",
            endereco_pais=CODIGO_BRASIL,
        )

    def _nota_fiscal(self, emitente, cliente):
        utc = datetime.timezone.utc
        return NotaFiscal(
            emitente=emitente,
            cliente=cliente,
            uf="PR",
            natureza_operacao="VENDA",
            forma_pagamento=0,
            modelo=55,
            serie="1",
            numero_nf="111",
            data_emissao=datetime.datetime(2026, 1, 15, 12, 0, 0, tzinfo=utc),
            data_saida_entrada=datetime.datetime(2026, 1, 15, 13, 0, 0, tzinfo=utc),
            tipo_documento=1,
            municipio="4118402",
            tipo_impressao_danfe=1,
            forma_emissao="1",
            cliente_final=1,
            indicador_destino=1,
            indicador_presencial=1,
            finalidade_emissao="1",
            processo_emissao="0",
            transporte_modalidade_frete=9,
            informacoes_adicionais_interesse_fisco="Reforma Tributaria teste",
            totais_tributos_aproximado=Decimal("0.00"),
        )

    def _base_product_kwargs(self):
        """Common product kwargs without reforma tributaria fields."""
        return dict(
            codigo="001",
            descricao="Produto teste reforma tributaria",
            ncm="99999999",
            ean="SEM GTIN",
            cfop="5102",
            unidade_comercial="UN",
            quantidade_comercial=Decimal("10"),
            valor_unitario_comercial=Decimal("100.00"),
            valor_total_bruto=Decimal("1000.00"),
            unidade_tributavel="UN",
            quantidade_tributavel=Decimal("10"),
            valor_unitario_tributavel=Decimal("100.00"),
            ean_tributavel="SEM GTIN",
            ind_total=1,
            icms_modalidade="00",
            icms_origem=0,
            icms_csosn="",
            pis_modalidade="99",
            cofins_modalidade="99",
            pis_valor_base_calculo=Decimal("0.00"),
            pis_aliquota_percentual=Decimal("0.00"),
            pis_valor=Decimal("0.00"),
            cofins_valor_base_calculo=Decimal("0.00"),
            cofins_aliquota_percentual=Decimal("0.00"),
            cofins_valor=Decimal("0.00"),
            valor_tributos_aprox="0",
        )

    def _serializar_e_assinar(self):
        serializador = SerializacaoXML(_fonte_dados, homologacao=self.homologacao)
        xml = serializador.exportar()
        a1 = AssinaturaA1(self.certificado, self.senha)
        return a1.assinar(xml)

    # ------------------------------------------------------------------
    # Test 1: CST 000 — full regular taxation with IBS UF/Mun split
    # ------------------------------------------------------------------
    def test_cst000_ibscbs_tributacao_integral(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # <IBSCBS> is direct child of <imposto> (no impostoMisto wrapper)
        ibscbs = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS", namespaces=self.ns)
        self.assertEqual(len(ibscbs), 1)

        # No impostoMisto wrapper
        imposto_misto = xml.xpath("//ns:det/ns:imposto/ns:impostoMisto", namespaces=self.ns)
        self.assertEqual(len(imposto_misto), 0)

        # CST is 3-digit
        cst = xml.xpath("//ns:IBSCBS/ns:CST", namespaces=self.ns)[0].text
        self.assertEqual(cst, "000")

        # cClassTrib present
        cclass = xml.xpath("//ns:IBSCBS/ns:cClassTrib", namespaces=self.ns)[0].text
        self.assertEqual(cclass, "000001")

        # Shared vBC at gIBSCBS level
        vbc = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:vBC", namespaces=self.ns)[0].text
        self.assertEqual(vbc, "1000.00")

        # gIBSUF
        p_ibs_uf = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gIBSUF/ns:pIBSUF", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(p_ibs_uf, "0.1000")
        v_ibs_uf = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gIBSUF/ns:vIBSUF", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(v_ibs_uf, "1.00")

        # gIBSMun
        p_ibs_mun = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gIBSMun/ns:pIBSMun", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(p_ibs_mun, "0.0000")
        v_ibs_mun = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gIBSMun/ns:vIBSMun", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(v_ibs_mun, "0.00")

        # vIBS total
        v_ibs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:vIBS", namespaces=self.ns)[0].text
        self.assertEqual(v_ibs, "1.00")

        # gCBS
        p_cbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gCBS/ns:pCBS", namespaces=self.ns)[0].text
        self.assertEqual(p_cbs, "0.9000")
        v_cbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gCBS/ns:vCBS", namespaces=self.ns)[0].text
        self.assertEqual(v_cbs, "9.00")

        # IS NOT emitted in XML (schema not ready until 2027)
        is_tag = xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)
        self.assertEqual(len(is_tag), 0)

    # ------------------------------------------------------------------
    # Test 2: CST 222 — isenção (no vBC, values zero)
    # ------------------------------------------------------------------
    def test_cst222_isencao_sem_valores(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo="002",
            descricao="Produto isento reforma tributaria",
            quantidade_comercial=Decimal("1"),
            valor_unitario_comercial=Decimal("50.00"),
            valor_total_bruto=Decimal("50.00"),
            quantidade_tributavel=Decimal("1"),
            valor_unitario_tributavel=Decimal("50.00"),
            ibscbs_cst="222",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000002",
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=50.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # IBSCBS present even if exempt
        ibscbs = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS", namespaces=self.ns)
        self.assertEqual(len(ibscbs), 1)

        # CST present
        cst = xml.xpath("//ns:IBSCBS/ns:CST", namespaces=self.ns)[0].text
        self.assertEqual(cst, "222")

        # cClassTrib present
        cclass = xml.xpath("//ns:IBSCBS/ns:cClassTrib", namespaces=self.ns)[0].text
        self.assertEqual(cclass, "000002")

        # Official SITR_IND_GIBSCBS is set for CST 222, so gIBSCBS is emitted
        gibscbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)
        self.assertEqual(len(gibscbs), 1)

        # No IS group
        is_group = xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)
        self.assertEqual(len(is_group), 0)

    # ------------------------------------------------------------------
    # Test 3: No reforma data — IBSCBS not emitted
    # ------------------------------------------------------------------
    def test_sem_reforma_tributaria_sem_ibscbs(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        nf.adicionar_produto_servico(
            codigo="003",
            descricao="Produto sem reforma",
            ncm="99999999",
            ean="SEM GTIN",
            cfop="5102",
            unidade_comercial="UN",
            quantidade_comercial=Decimal("1"),
            valor_unitario_comercial=Decimal("100.00"),
            valor_total_bruto=Decimal("100.00"),
            unidade_tributavel="UN",
            quantidade_tributavel=Decimal("1"),
            valor_unitario_tributavel=Decimal("100.00"),
            ean_tributavel="SEM GTIN",
            ind_total=1,
            icms_modalidade="00",
            icms_origem=0,
            icms_csosn="",
            pis_modalidade="51",
            cofins_modalidade="51",
            pis_valor_base_calculo=Decimal("100.00"),
            pis_aliquota_percentual=Decimal("0.65"),
            pis_valor=Decimal("0.65"),
            cofins_valor_base_calculo=Decimal("100.00"),
            cofins_aliquota_percentual=Decimal("3.00"),
            cofins_valor=Decimal("3.00"),
            valor_tributos_aprox="0",
        )

        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=100.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # IBSCBS should NOT exist
        ibscbs = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS", namespaces=self.ns)
        self.assertEqual(len(ibscbs), 0)

        # No impostoMisto either
        imposto_misto = xml.xpath("//ns:det/ns:imposto/ns:impostoMisto", namespaces=self.ns)
        self.assertEqual(len(imposto_misto), 0)

        # No IBSCBSTot
        ibscbs_tot = xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)
        self.assertEqual(len(ibscbs_tot), 0)

    # ------------------------------------------------------------------
    # Test 4: Multiple products — totals accumulation with split IBS
    # ------------------------------------------------------------------
    def test_totais_acumulacao_multiplos_produtos(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        base = self._base_product_kwargs()

        # Product 1: vBC=1000, IBS UF=1.00, IBS Mun=0.50, IBS=1.50, CBS=9.00
        p1 = dict(base)
        p1.update(
            codigo="004",
            descricao="Produto 1 reforma",
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0500"),
            ibscbs_v_ibs_mun=Decimal("0.50"),
            ibscbs_v_ibs=Decimal("1.50"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**p1)

        # Product 2: vBC=500, IBS UF=0.50, IBS Mun=0.25, IBS=0.75, CBS=4.50
        p2 = dict(base)
        p2.update(
            codigo="005",
            descricao="Produto 2 reforma",
            quantidade_comercial=Decimal("5"),
            valor_unitario_comercial=Decimal("100.00"),
            valor_total_bruto=Decimal("500.00"),
            quantidade_tributavel=Decimal("5"),
            valor_unitario_tributavel=Decimal("100.00"),
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("500.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("0.50"),
            ibscbs_p_ibs_mun=Decimal("0.0500"),
            ibscbs_v_ibs_mun=Decimal("0.25"),
            ibscbs_v_ibs=Decimal("0.75"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("4.50"),
        )
        nf.adicionar_produto_servico(**p2)

        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1500.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # Totals in IBSCBSTot (NOT ICMSTot)
        ibscbs_tot = xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)
        self.assertEqual(len(ibscbs_tot), 1)

        # vBCIBSCBS = sum of all ibscbs_vbc = 1000 + 500 = 1500
        v_bc = xml.xpath("//ns:IBSCBSTot/ns:vBCIBSCBS", namespaces=self.ns)[0].text
        self.assertEqual(v_bc, "1500.00")

        # Accumulated: IBS UF=1.50, IBS Mun=0.75, IBS=2.25, CBS=13.50
        v_ibs_uf = xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:gIBSUF/ns:vIBSUF", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(v_ibs_uf, "1.50")

        v_ibs_mun = xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:gIBSMun/ns:vIBSMun", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(v_ibs_mun, "0.75")

        v_ibs = xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:vIBS", namespaces=self.ns)[0].text
        self.assertEqual(v_ibs, "2.25")

        v_cbs = xml.xpath("//ns:IBSCBSTot/ns:gCBS/ns:vCBS", namespaces=self.ns)[0].text
        self.assertEqual(v_cbs, "13.50")

    # ------------------------------------------------------------------
    # Test 5: Mixed legacy (ICMS/PIS/COFINS) + reform (IBSCBS) coexistence
    # ------------------------------------------------------------------
    def test_misto_legacy_icms_pis_cofins_com_ibscbs(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        nf.adicionar_produto_servico(
            codigo="006",
            descricao="Produto misto legado e reforma",
            ncm="99999999",
            ean="SEM GTIN",
            cfop="5102",
            unidade_comercial="UN",
            quantidade_comercial=Decimal("1"),
            valor_unitario_comercial=Decimal("200.00"),
            valor_total_bruto=Decimal("200.00"),
            unidade_tributavel="UN",
            quantidade_tributavel=Decimal("1"),
            valor_unitario_tributavel=Decimal("200.00"),
            ean_tributavel="SEM GTIN",
            ind_total=1,
            # Legacy ICMS
            icms_modalidade="00",
            icms_origem=0,
            icms_csosn="",
            icms_valor_base_calculo=Decimal("200.00"),
            icms_aliquota=Decimal("18.00"),
            icms_valor=Decimal("36.00"),
            # Legacy PIS
            pis_modalidade="01",
            pis_valor_base_calculo=Decimal("200.00"),
            pis_aliquota_percentual=Decimal("1.65"),
            pis_valor=Decimal("3.30"),
            # Legacy COFINS
            cofins_modalidade="01",
            cofins_valor_base_calculo=Decimal("200.00"),
            cofins_aliquota_percentual=Decimal("7.60"),
            cofins_valor=Decimal("15.20"),
            valor_tributos_aprox="0",
            # Reform IBSCBS (coexisting during transition)
            ibscbs_cst="010",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000003",
            ibscbs_vbc=Decimal("200.00"),
            ibscbs_p_ibs_uf=Decimal("4.4250"),
            ibscbs_v_ibs_uf=Decimal("8.85"),
            ibscbs_p_ibs_mun=Decimal("4.4250"),
            ibscbs_v_ibs_mun=Decimal("8.85"),
            ibscbs_v_ibs=Decimal("17.70"),
            ibscbs_p_cbs=Decimal("4.4000"),
            ibscbs_v_cbs=Decimal("8.80"),
        )

        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=200.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # Legacy ICMS still present
        icms_cst = xml.xpath("//ns:det/ns:imposto/ns:ICMS/ns:ICMS00/ns:CST", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(icms_cst, "00")

        # Legacy PIS still present
        pis_cst = xml.xpath("//ns:det/ns:imposto/ns:PIS/ns:PISAliq/ns:CST", namespaces=self.ns)[
            0
        ].text
        self.assertEqual(pis_cst, "01")

        # Legacy COFINS still present
        cofins_cst = xml.xpath(
            "//ns:det/ns:imposto/ns:COFINS/ns:COFINSAliq/ns:CST", namespaces=self.ns
        )[0].text
        self.assertEqual(cofins_cst, "01")

        # Reform IBSCBS also present (as direct child of imposto)
        ibscbs = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS", namespaces=self.ns)
        self.assertEqual(len(ibscbs), 1)

        cst = xml.xpath("//ns:IBSCBS/ns:CST", namespaces=self.ns)[0].text
        self.assertEqual(cst, "010")

        # No IS in XML
        is_group = xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)
        self.assertEqual(len(is_group), 0)

    # ------------------------------------------------------------------
    # Test 6: vNF does NOT include IBS/CBS (prohibited in 2025-2026)
    # ------------------------------------------------------------------
    def test_vnf_nao_inclui_ibs_cbs(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # vNF should be 1000.00 (product value only, NO IBS/CBS)
        vnf = xml.xpath("//ns:total/ns:ICMSTot/ns:vNF", namespaces=self.ns)[0].text
        self.assertEqual(vnf, "1000.00")

        # IBS/CBS totals should NOT be inside ICMSTot
        vcbs_in_icmstot = xml.xpath("//ns:ICMSTot/ns:vCBS", namespaces=self.ns)
        self.assertEqual(len(vcbs_in_icmstot), 0)
        vibs_in_icmstot = xml.xpath("//ns:ICMSTot/ns:vIBS", namespaces=self.ns)
        self.assertEqual(len(vibs_in_icmstot), 0)

    # ------------------------------------------------------------------
    # Test 7: Totals in IBSCBSTot, NOT in ICMSTot
    # ------------------------------------------------------------------
    def test_totais_em_ibscbstot_nao_icmstot(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("5.0000"),
            ibscbs_v_ibs_uf=Decimal("50.00"),
            ibscbs_p_ibs_mun=Decimal("3.0000"),
            ibscbs_v_ibs_mun=Decimal("30.00"),
            ibscbs_v_ibs=Decimal("80.00"),
            ibscbs_p_cbs=Decimal("8.8000"),
            ibscbs_v_cbs=Decimal("88.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # IBSCBSTot is a sibling of ICMSTot under <total>
        ibscbs_tot = xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)
        self.assertEqual(len(ibscbs_tot), 1)

        # Verify vBCIBSCBS (required first child)
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:vBCIBSCBS", namespaces=self.ns)[0].text,
            "1000.00",
        )

        # Verify nested gIBS structure
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:gIBSUF/ns:vIBSUF", namespaces=self.ns)[0].text,
            "50.00",
        )
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:gIBSMun/ns:vIBSMun", namespaces=self.ns)[0].text,
            "30.00",
        )
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:vIBS", namespaces=self.ns)[0].text,
            "80.00",
        )

        # Verify nested gCBS structure
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gCBS/ns:vCBS", namespaces=self.ns)[0].text,
            "88.00",
        )

        # Verify vDif and vDevTrib are present (required, zero for now)
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gIBS/ns:gIBSUF/ns:vDif", namespaces=self.ns)[0].text,
            "0.00",
        )
        self.assertEqual(
            xml.xpath("//ns:IBSCBSTot/ns:gCBS/ns:vDif", namespaces=self.ns)[0].text,
            "0.00",
        )

    # ------------------------------------------------------------------
    # Test 8: no IS item emits neither <IS>, <ISTot> nor <vNFTot>
    # ------------------------------------------------------------------
    def test_sem_is_nao_emite_is_istot_nem_vnftot(self):
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._adicionar_produto_ibscbs(nf, "000", "gIBSCBS")
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self.assertEqual(len(xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)), 0)
        self.assertEqual(len(xml.xpath("//ns:total/ns:ISTot", namespaces=self.ns)), 0)
        self.assertEqual(len(xml.xpath("//ns:total/ns:vNFTot", namespaces=self.ns)), 0)

    # ------------------------------------------------------------------
    # Test 9: cMunFGIBS emitted in <ide> header
    # ------------------------------------------------------------------
    def test_cmunfgibs_emitido_no_ide(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)
        nf.municipio_fato_gerador_ibs = "4118402"

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # cMunFGIBS should be present in <ide>
        cmunfgibs = xml.xpath("//ns:ide/ns:cMunFGIBS", namespaces=self.ns)
        self.assertEqual(len(cmunfgibs), 1)
        self.assertEqual(cmunfgibs[0].text, "4118402")

        # cMunFGIBS should come after cMunFG
        ide = xml.xpath("//ns:ide", namespaces=self.ns)[0]
        tags = [child.tag.split("}")[-1] for child in ide]
        cmunfg_idx = tags.index("cMunFG")
        cmunfgibs_idx = tags.index("cMunFGIBS")
        self.assertGreater(cmunfgibs_idx, cmunfg_idx)

    # ------------------------------------------------------------------
    # Test gIBSCBSMono: CST 620 emits monophasic group
    # ------------------------------------------------------------------
    def test_cst620_monofasica_emite_gibscbsmono(self):
        """CST 620 (tributacao monofasica) must emit <gIBSCBSMono> with
        qBCMono, adRemIBS, vIBSMono, adRemCBS, vCBSMono — NOT <gIBSCBS>.

        DEV-1954: also asserts vTotIBSMonoItem / vTotCBSMonoItem siblings of
        <gMonoPadrao> (required by schema TMonofasia).
        """
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo="010",
            descricao="GLP em Botijao 13KG (CST 620 monofasica)",
            ncm="27111910",
            quantidade_comercial=Decimal("18"),
            valor_unitario_comercial=Decimal("74.04"),
            valor_total_bruto=Decimal("1332.72"),
            quantidade_tributavel=Decimal("18"),
            valor_unitario_tributavel=Decimal("74.04"),
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620006",
            # Monophasic fields
            ibscbs_q_bc_mono=Decimal("18.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.0000"),
            ibscbs_v_ibs_mono=Decimal("0.00"),
            ibscbs_ad_rem_cbs=Decimal("0.0000"),
            ibscbs_v_cbs_mono=Decimal("0.00"),
            # Item-level totals (DEV-1954) - required siblings of <gMonoPadrao>
            ibscbs_v_tot_ibs_mono_item=Decimal("0.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("0.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1332.72, ind_pag=0)

        xml = self._serializar_e_assinar()

        # <IBSCBS> is emitted
        ibscbs = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS", namespaces=self.ns)
        self.assertEqual(len(ibscbs), 1)

        # CST is 620
        cst = xml.xpath("//ns:IBSCBS/ns:CST", namespaces=self.ns)[0].text
        self.assertEqual(cst, "620")

        # cClassTrib is 620006
        cclass = xml.xpath("//ns:IBSCBS/ns:cClassTrib", namespaces=self.ns)[0].text
        self.assertEqual(cclass, "620006")

        self._assert_xsd_oficial(xml)
        gibscbs_mono = xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono", namespaces=self.ns)
        self.assertEqual(len(gibscbs_mono), 1)
        self.assertEqual(len(xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)), 0)

        # PL_010h TMonofasia: one ad rem group per tax, then the item totals.
        self.assertEqual(
            [etree.QName(e).localname for e in gibscbs_mono[0]],
            ["gIBSMonoAdRem", "gCBSMonoAdRem", "vTotIBSMonoItem", "vTotCBSMonoItem"],
        )
        for grupo, campos in (
            ("gIBSMonoAdRem", ["qBCMono", "adRemIBS", "vIBSMono"]),
            ("gCBSMonoAdRem", ["qBCMono", "adRemCBS", "vCBSMono"]),
        ):
            padrao = xml.xpath(f"//ns:gIBSCBSMono/ns:{grupo}/ns:gMonoPadrao", namespaces=self.ns)
            self.assertEqual(len(padrao), 1)
            self.assertEqual([etree.QName(e).localname for e in padrao[0]], campos)
            self.assertEqual([e.text for e in padrao[0]], ["18.0000", "0.0000", "0.00"])
        self.assertEqual(
            xml.xpath("//ns:gIBSCBSMono/ns:vTotIBSMonoItem", namespaces=self.ns)[0].text, "0.00"
        )
        self.assertEqual(
            xml.xpath("//ns:gIBSCBSMono/ns:vTotCBSMonoItem", namespaces=self.ns)[0].text, "0.00"
        )
        for ausente in ("gIBSMonoAdValorem", "gCBSMonoAdValorem", "gMonoReten", "gMonoRet"):
            self.assertEqual(len(xml.xpath(f"//ns:{ausente}", namespaces=self.ns)), 0)

    def test_cst620_monofasica_com_valores_calculados(self):
        """CST 620 with non-zero ad rem rates produces non-zero monophasic values.

        DEV-1954: For a single-line item without retencao/diferimento,
        vTotIBSMonoItem == vIBSMono and vTotCBSMonoItem == vCBSMono.
        """
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo="011",
            descricao="Combustivel monofasico com ad rem",
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620001",
            ibscbs_q_bc_mono=Decimal("100.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.1500"),
            ibscbs_v_ibs_mono=Decimal("15.00"),
            ibscbs_ad_rem_cbs=Decimal("0.8500"),
            ibscbs_v_cbs_mono=Decimal("85.00"),
            # Item-level totals equal the mono values for single-line items
            ibscbs_v_tot_ibs_mono_item=Decimal("15.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("85.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self._assert_xsd_oficial(xml)
        self.assertEqual(
            xml.xpath("//ns:gIBSMonoAdRem/ns:gMonoPadrao/ns:qBCMono", namespaces=self.ns)[0].text,
            "100.0000",
        )
        self.assertEqual(
            xml.xpath("//ns:gIBSMonoAdRem/ns:gMonoPadrao/ns:adRemIBS", namespaces=self.ns)[0].text,
            "0.1500",
        )
        self.assertEqual(
            xml.xpath("//ns:gIBSMonoAdRem/ns:gMonoPadrao/ns:vIBSMono", namespaces=self.ns)[0].text,
            "15.00",
        )
        self.assertEqual(
            xml.xpath("//ns:gCBSMonoAdRem/ns:gMonoPadrao/ns:adRemCBS", namespaces=self.ns)[0].text,
            "0.8500",
        )
        self.assertEqual(
            xml.xpath("//ns:gCBSMonoAdRem/ns:gMonoPadrao/ns:vCBSMono", namespaces=self.ns)[0].text,
            "85.00",
        )
        # DEV-1954: item-level totals equal the mono values for single-line items
        self.assertEqual(
            xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono/ns:vTotIBSMonoItem", namespaces=self.ns)[0].text,
            "15.00",
        )
        self.assertEqual(
            xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono/ns:vTotCBSMonoItem", namespaces=self.ns)[0].text,
            "85.00",
        )

    def test_cst620_v_tot_mono_item_default_zero_when_unset(self):
        """DEV-1954: vTotIBSMonoItem / vTotCBSMonoItem default to 0.00 when not provided.

        Both are REQUIRED by schema TMonofasia (no minOccurs=0). Falling back
        to 0 keeps the XML schema-valid even when callers forget to set them.
        """
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo="012",
            descricao="Combustivel monofasico sem totais explicitos",
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620006",
            ibscbs_q_bc_mono=Decimal("18.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.0000"),
            ibscbs_v_ibs_mono=Decimal("0.00"),
            ibscbs_ad_rem_cbs=Decimal("0.0000"),
            ibscbs_v_cbs_mono=Decimal("0.00"),
            # NOTE: ibscbs_v_tot_ibs_mono_item / ibscbs_v_tot_cbs_mono_item NOT set
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1332.72, ind_pag=0)

        xml = self._serializar_e_assinar()

        # Both totals MUST be emitted as direct children of <gIBSCBSMono>
        # with the schema-required default of 0.00.
        v_tot_ibs = xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono/ns:vTotIBSMonoItem", namespaces=self.ns)
        self.assertEqual(len(v_tot_ibs), 1)
        self.assertEqual(v_tot_ibs[0].text, "0.00")
        v_tot_cbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono/ns:vTotCBSMonoItem", namespaces=self.ns)
        self.assertEqual(len(v_tot_cbs), 1)
        self.assertEqual(v_tot_cbs[0].text, "0.00")

    def test_cst000_nao_emite_gibscbsmono_regressao(self):
        """Regression test: CST 000 (regular taxation) must still emit <gIBSCBS>
        and must NOT emit <gIBSCBSMono>."""
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # <gIBSCBS> is emitted (regular taxation path unchanged)
        gibscbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)
        self.assertEqual(len(gibscbs), 1)

        # <gIBSCBSMono> must NOT be emitted
        gibscbs_mono = xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono", namespaces=self.ns)
        self.assertEqual(len(gibscbs_mono), 0)

        # Verify <gIBSCBS> still has pIBSUF/pIBSMun/pCBS (regression)
        p_ibs_uf = xml.xpath("//ns:gIBSCBS/ns:gIBSUF/ns:pIBSUF", namespaces=self.ns)[0].text
        self.assertEqual(p_ibs_uf, "0.1000")
        p_cbs = xml.xpath("//ns:gIBSCBS/ns:gCBS/ns:pCBS", namespaces=self.ns)[0].text
        self.assertEqual(p_cbs, "0.9000")

    # ------------------------------------------------------------------
    # DEV-1955 — IBSCBSTot/<gMono> totals when items carry <gIBSCBSMono>
    # ------------------------------------------------------------------
    def test_ibscbstot_gmono_emitido_para_item_monofasico_unico(self):
        """A NF-e with a single <gIBSCBSMono> item must emit IBSCBSTot/<gMono>.

        Reproduces the cliente E B DA FONSECA (DEV-1955) scenario: GLP em Botijao
        13KG, qtde 18, CST 620, cClassTrib 620006, all ad-rem zero (Teste de Carga
        2026). Before the fix, the IBSCBSTot wrapper was suppressed entirely
        (because totais_vbc_ibscbs / totais_ibs / totais_cbs were all 0) and
        SEFAZ rejected with cStat 1119 "Total de IBS e CBS nao informado".
        """
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo="020",
            descricao="GLP em Botijao 13KG",
            ncm="27111910",
            quantidade_comercial=Decimal("18"),
            valor_unitario_comercial=Decimal("74.04"),
            valor_total_bruto=Decimal("1332.72"),
            quantidade_tributavel=Decimal("18"),
            valor_unitario_tributavel=Decimal("74.04"),
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620006",
            ibscbs_q_bc_mono=Decimal("18.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.0000"),
            ibscbs_v_ibs_mono=Decimal("0.00"),
            ibscbs_ad_rem_cbs=Decimal("0.0000"),
            ibscbs_v_cbs_mono=Decimal("0.00"),
            ibscbs_v_tot_ibs_mono_item=Decimal("0.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("0.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1332.72, ind_pag=0)

        xml = self._serializar_e_assinar()

        # IBSCBSTot must be present even when standard totals are zero, because
        # at least one item carries <gIBSCBSMono>.
        ibscbs_tot = xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)
        self.assertEqual(len(ibscbs_tot), 1)

        # gMono inside IBSCBSTot must contain the six required TDec1302RTC fields,
        # all "0.00" for the Teste de Carga scenario.
        g_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono", namespaces=self.ns)
        self.assertEqual(len(g_mono), 1)

        v_ibs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vIBSMono", namespaces=self.ns)
        self.assertEqual(len(v_ibs_mono), 1)
        self.assertEqual(v_ibs_mono[0].text, "0.00")

        v_cbs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vCBSMono", namespaces=self.ns)
        self.assertEqual(v_cbs_mono[0].text, "0.00")

        # Reten/Ret children are required by schema TIBSCBSMonoTot/gMono even
        # when the items only carry <gMonoPadrao> (PyNFe item-level Reten/Ret
        # serialization is not implemented yet — totals stay at zero).
        v_ibs_mono_reten = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vIBSMonoReten", namespaces=self.ns)
        self.assertEqual(v_ibs_mono_reten[0].text, "0.00")
        v_cbs_mono_reten = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vCBSMonoReten", namespaces=self.ns)
        self.assertEqual(v_cbs_mono_reten[0].text, "0.00")
        v_ibs_mono_ret = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vIBSMonoRet", namespaces=self.ns)
        self.assertEqual(v_ibs_mono_ret[0].text, "0.00")
        v_cbs_mono_ret = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vCBSMonoRet", namespaces=self.ns)
        self.assertEqual(v_cbs_mono_ret[0].text, "0.00")

        # Field order must match TIBSCBSMonoTot/gMono per
        # DFeTiposBasicos_v1.00.xsd: vIBSMono -> vCBSMono -> vIBSMonoReten ->
        # vCBSMonoReten -> vIBSMonoRet -> vCBSMonoRet.
        gmono_elem = g_mono[0]
        gmono_children = [child.tag.split("}")[-1] for child in gmono_elem]
        self.assertEqual(
            gmono_children,
            [
                "vIBSMono",
                "vCBSMono",
                "vIBSMonoReten",
                "vCBSMonoReten",
                "vIBSMonoRet",
                "vCBSMonoRet",
            ],
        )

    def test_ibscbstot_gmono_soma_multiplos_itens_monofasicos(self):
        """Two <gIBSCBSMono> items must sum into IBSCBSTot/<gMono>/<vIBSMono>."""
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        item1 = self._base_product_kwargs()
        item1.update(
            codigo="021",
            descricao="Combustivel mono A",
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620001",
            ibscbs_q_bc_mono=Decimal("100.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.1500"),
            ibscbs_v_ibs_mono=Decimal("15.00"),
            ibscbs_ad_rem_cbs=Decimal("0.8500"),
            ibscbs_v_cbs_mono=Decimal("85.00"),
            ibscbs_v_tot_ibs_mono_item=Decimal("15.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("85.00"),
        )
        item2 = self._base_product_kwargs()
        item2.update(
            codigo="022",
            descricao="Combustivel mono B",
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620002",
            ibscbs_q_bc_mono=Decimal("50.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.2000"),
            ibscbs_v_ibs_mono=Decimal("10.00"),
            ibscbs_ad_rem_cbs=Decimal("0.4000"),
            ibscbs_v_cbs_mono=Decimal("20.00"),
            ibscbs_v_tot_ibs_mono_item=Decimal("10.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("20.00"),
        )
        nf.adicionar_produto_servico(**item1)
        nf.adicionar_produto_servico(**item2)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=2000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        v_ibs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vIBSMono", namespaces=self.ns)
        self.assertEqual(v_ibs_mono[0].text, "25.00")  # 15.00 + 10.00
        v_cbs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vCBSMono", namespaces=self.ns)
        self.assertEqual(v_cbs_mono[0].text, "105.00")  # 85.00 + 20.00

    def test_ibscbstot_sem_gmono_quando_so_itens_padrao(self):
        """Pure standard NF-e (no <gIBSCBSMono> items) must NOT emit <gMono>."""
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        kwargs = self._base_product_kwargs()
        kwargs.update(
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # IBSCBSTot is present (we have standard reforma values)
        ibscbs_tot = xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)
        self.assertEqual(len(ibscbs_tot), 1)
        # But gMono must NOT be there for a pure-standard NF-e
        g_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono", namespaces=self.ns)
        self.assertEqual(len(g_mono), 0)

    def test_ibscbstot_misto_emite_gibs_gcbs_e_gmono(self):
        """Mixed NF-e (1 standard + 1 mono) emits gIBS, gCBS AND gMono."""
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)

        item_padrao = self._base_product_kwargs()
        item_padrao.update(
            codigo="030",
            descricao="Item padrao",
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        item_mono = self._base_product_kwargs()
        item_mono.update(
            codigo="031",
            descricao="Item monofasico",
            ibscbs_cst="620",
            ibscbs_grupo="gIBSCBSMono",
            ibscbs_c_class_trib="620001",
            ibscbs_q_bc_mono=Decimal("10.0000"),
            ibscbs_ad_rem_ibs=Decimal("0.5000"),
            ibscbs_v_ibs_mono=Decimal("5.00"),
            ibscbs_ad_rem_cbs=Decimal("1.0000"),
            ibscbs_v_cbs_mono=Decimal("10.00"),
            ibscbs_v_tot_ibs_mono_item=Decimal("5.00"),
            ibscbs_v_tot_cbs_mono_item=Decimal("10.00"),
        )
        nf.adicionar_produto_servico(**item_padrao)
        nf.adicionar_produto_servico(**item_mono)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=2000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # Standard groups present (gIBS, gCBS) AND gMono present
        self.assertEqual(len(xml.xpath("//ns:IBSCBSTot/ns:gIBS", namespaces=self.ns)), 1)
        self.assertEqual(len(xml.xpath("//ns:IBSCBSTot/ns:gCBS", namespaces=self.ns)), 1)
        self.assertEqual(len(xml.xpath("//ns:IBSCBSTot/ns:gMono", namespaces=self.ns)), 1)

        # gMono carries the mono item totals
        v_ibs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vIBSMono", namespaces=self.ns)
        self.assertEqual(v_ibs_mono[0].text, "5.00")
        v_cbs_mono = xml.xpath("//ns:IBSCBSTot/ns:gMono/ns:vCBSMono", namespaces=self.ns)
        self.assertEqual(v_cbs_mono[0].text, "10.00")

        # IBSCBSTot direct-child order per TIBSCBSMonoTot:
        # vBCIBSCBS -> gIBS -> gCBS -> gMono (gEstornoCred not implemented)
        ibscbs_tot_elem = xml.xpath("//ns:IBSCBSTot", namespaces=self.ns)[0]
        ibscbs_tot_children = [child.tag.split("}")[-1] for child in ibscbs_tot_elem]
        self.assertEqual(ibscbs_tot_children, ["vBCIBSCBS", "gIBS", "gCBS", "gMono"])

    # ------------------------------------------------------------------
    # CST -> item group routing (official SITR_IND_* indicators)
    # ------------------------------------------------------------------
    def _adicionar_produto_ibscbs(self, nf, cst, grupo, codigo="001"):
        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo=codigo,
            ibscbs_cst=cst,
            ibscbs_grupo=grupo,
            ibscbs_c_class_trib=cst + "001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
        )
        nf.adicionar_produto_servico(**kwargs)

    def _soma_itens(self, xml, campo):
        valores = xml.xpath("//ns:det/ns:imposto/ns:IBSCBS/ns:gIBSCBS/" + campo, namespaces=self.ns)
        return sum((Decimal(v.text) for v in valores), Decimal("0.00"))

    def _total(self, xml, campo):
        valores = xml.xpath("//ns:total/ns:IBSCBSTot/" + campo, namespaces=self.ns)
        self.assertEqual(len(valores), 1, campo)
        return Decimal(valores[0].text)

    def _assert_soma_itens_igual_total(self, xml):
        self.assertEqual(len(xml.xpath("//ns:total/ns:IBSCBSTot", namespaces=self.ns)), 1)
        self.assertEqual(self._soma_itens(xml, "ns:vBC"), self._total(xml, "ns:vBCIBSCBS"))
        if not xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns):
            self.assertEqual(len(xml.xpath("//ns:IBSCBSTot/ns:gIBS", namespaces=self.ns)), 0)
            self.assertEqual(len(xml.xpath("//ns:IBSCBSTot/ns:gCBS", namespaces=self.ns)), 0)
            return
        pares = (
            ("ns:gIBSUF/ns:vIBSUF", "ns:gIBS/ns:gIBSUF/ns:vIBSUF"),
            ("ns:gIBSMun/ns:vIBSMun", "ns:gIBS/ns:gIBSMun/ns:vIBSMun"),
            ("ns:vIBS", "ns:gIBS/ns:vIBS"),
            ("ns:gCBS/ns:vCBS", "ns:gCBS/ns:vCBS"),
        )
        for item, total in pares:
            self.assertEqual(self._soma_itens(xml, item), self._total(xml, total), item)

    def test_grupo_item_vem_de_ibscbs_grupo_nao_do_cst(self):
        casos = (
            ("000", "gIBSCBS", 1),
            ("515", "gIBSCBS", 1),
            ("000", "nenhum", 0),
            ("410", "nenhum", 0),
            ("800", "gTransfCred", 0),
            ("811", "gAjusteCompet", 0),
        )
        for cst, grupo, esperado in casos:
            with self.subTest(cst=cst, grupo=grupo):
                _fonte_dados.limpar_dados()
                nf = self._nota_fiscal(self._emitente(), self._cliente())
                self._adicionar_produto_ibscbs(nf, cst, grupo)
                nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

                xml = self._serializar_e_assinar()

                gibscbs = xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)
                self.assertEqual(len(gibscbs), esperado)
                self.assertEqual(
                    len(xml.xpath("//ns:IBSCBS/ns:gIBSCBSMono", namespaces=self.ns)), 0
                )
                self._assert_soma_itens_igual_total(xml)
                esperado_vbc = Decimal("1000.00") if esperado else Decimal("0.00")
                self.assertEqual(self._total(xml, "ns:vBCIBSCBS"), esperado_vbc)

    def test_item_sem_grupo_nao_soma_no_total_misto(self):
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._adicionar_produto_ibscbs(nf, "000", "gIBSCBS", codigo="001")
        self._adicionar_produto_ibscbs(nf, "410", "nenhum", codigo="002")
        self._adicionar_produto_ibscbs(nf, "820", "nenhum", codigo="003")
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=3000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self.assertEqual(len(xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)), 1)
        self.assertEqual(self._total(xml, "ns:vBCIBSCBS"), Decimal("1000.00"))
        self.assertEqual(self._total(xml, "ns:gCBS/ns:vCBS"), Decimal("9.00"))
        self._assert_soma_itens_igual_total(xml)

    def test_grupo_item_zerado_emite_total_zerado(self):
        """A gIBSCBS item with every amount at zero still needs IBSCBSTot/gIBS/gCBS."""
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        kwargs = self._base_product_kwargs()
        kwargs.update(ibscbs_cst="550", ibscbs_c_class_trib="550001", ibscbs_grupo="gIBSCBS")
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self.assertEqual(len(xml.xpath("//ns:IBSCBS/ns:gIBSCBS", namespaces=self.ns)), 1)
        self._assert_soma_itens_igual_total(xml)
        self.assertEqual(self._total(xml, "ns:vBCIBSCBS"), Decimal("0.00"))
        self.assertEqual(self._total(xml, "ns:gIBS/ns:vIBS"), Decimal("0.00"))
        self.assertEqual(self._total(xml, "ns:gCBS/ns:vCBS"), Decimal("0.00"))

    # ------------------------------------------------------------------
    # Test 10: cMunFGIBS NOT emitted when not set
    # ------------------------------------------------------------------
    def test_cmunfgibs_nao_emitido_quando_vazio(self):
        emitente = self._emitente()
        cliente = self._cliente()
        nf = self._nota_fiscal(emitente, cliente)
        # municipio_fato_gerador_ibs not set (empty string default)

        kwargs = self._base_product_kwargs()
        nf.adicionar_produto_servico(**kwargs)
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        # cMunFGIBS should NOT be present
        cmunfgibs = xml.xpath("//ns:ide/ns:cMunFGIBS", namespaces=self.ns)
        self.assertEqual(len(cmunfgibs), 0)

    def _assert_xsd_oficial(self, xml):
        schema = etree.XMLSchema(etree.parse(XSD_NFE_RTC))
        self.assertTrue(schema.validate(xml), schema.error_log)

    def _produto_reduzido(self, nf, cst, codigo, p_dif):
        """Item at 2027 reference rates with a 60% reduction; ``p_dif`` 100 defers it all."""
        dif = p_dif == Decimal("100")
        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo=codigo,
            ibscbs_cst=cst,
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib=cst + "001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_p_red_aliq_ibs_uf=Decimal("60.0000"),
            ibscbs_p_aliq_efet_ibs_uf=Decimal("0.0400"),
            ibscbs_p_dif_ibs_uf=p_dif,
            ibscbs_v_dif_ibs_uf=Decimal("0.40") if dif else Decimal("0"),
            ibscbs_v_ibs_uf=Decimal("0.00") if dif else Decimal("0.40"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("0.00") if dif else Decimal("0.40"),
            ibscbs_p_cbs=Decimal("8.8000"),
            ibscbs_p_red_aliq_cbs=Decimal("60.0000"),
            ibscbs_p_aliq_efet_cbs=Decimal("3.5200"),
            ibscbs_p_dif_cbs=p_dif,
            ibscbs_v_dif_cbs=Decimal("35.20") if dif else Decimal("0"),
            ibscbs_v_cbs=Decimal("0.00") if dif else Decimal("35.20"),
        )
        nf.adicionar_produto_servico(**kwargs)

    def test_gred_e_gdif_na_ordem_do_xsd_e_vdif_somado_no_total(self):
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._produto_reduzido(nf, "515", "001", Decimal("100"))
        self._produto_reduzido(nf, "200", "002", Decimal("0"))
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=2000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self._assert_xsd_oficial(xml)
        diferido, reduzido = xml.xpath("//ns:IBSCBS/ns:gIBSCBS/ns:gCBS", namespaces=self.ns)
        self.assertEqual(
            [etree.QName(e).localname for e in diferido],
            ["pCBS", "gDif", "gRed", "vCBS"],
        )
        self.assertEqual(diferido.findtext("ns:gDif/ns:pDif", namespaces=self.ns), "100.0000")
        self.assertEqual(diferido.findtext("ns:gDif/ns:vDif", namespaces=self.ns), "35.20")
        self.assertEqual(diferido.findtext("ns:gRed/ns:pRedAliq", namespaces=self.ns), "60.0000")
        self.assertEqual(diferido.findtext("ns:gRed/ns:pAliqEfet", namespaces=self.ns), "3.5200")
        self.assertEqual([etree.QName(e).localname for e in reduzido], ["pCBS", "gRed", "vCBS"])
        ibs_mun = xml.xpath("//ns:gIBSCBS/ns:gIBSMun", namespaces=self.ns)[0]
        self.assertEqual([etree.QName(e).localname for e in ibs_mun], ["pIBSMun", "vIBSMun"])

        self.assertEqual(self._total(xml, "ns:gCBS/ns:vDif"), Decimal("35.20"))
        self.assertEqual(self._total(xml, "ns:gIBS/ns:gIBSUF/ns:vDif"), Decimal("0.40"))
        self.assertEqual(self._total(xml, "ns:gIBS/ns:gIBSMun/ns:vDif"), Decimal("0.00"))
        self._assert_soma_itens_igual_total(xml)

    def test_diferimento_total_ainda_emite_vdif_nos_totais(self):
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._produto_reduzido(nf, "510", "001", Decimal("100"))
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self._assert_xsd_oficial(xml)
        self.assertEqual(self._total(xml, "ns:gCBS/ns:vCBS"), Decimal("0.00"))
        self.assertEqual(self._total(xml, "ns:gCBS/ns:vDif"), Decimal("35.20"))
        self.assertEqual(self._total(xml, "ns:gIBS/ns:gIBSUF/ns:vDif"), Decimal("0.40"))

    def _produto_is(self, nf, codigo, **is_kwargs):
        kwargs = self._base_product_kwargs()
        kwargs.update(
            codigo=codigo,
            ibscbs_cst="000",
            ibscbs_grupo="gIBSCBS",
            ibscbs_c_class_trib="000001",
            ibscbs_vbc=Decimal("1000.00"),
            ibscbs_p_ibs_uf=Decimal("0.1000"),
            ibscbs_v_ibs_uf=Decimal("1.00"),
            ibscbs_p_ibs_mun=Decimal("0.0000"),
            ibscbs_v_ibs_mun=Decimal("0.00"),
            ibscbs_v_ibs=Decimal("1.00"),
            ibscbs_p_cbs=Decimal("0.9000"),
            ibscbs_v_cbs=Decimal("9.00"),
            is_cst_selec="000",
            is_c_class_trib="000001",
            **is_kwargs,
        )
        nf.adicionar_produto_servico(**kwargs)

    def test_is_ad_valorem_e_ad_rem_com_istot_e_vnftot(self):
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._produto_is(
            nf,
            "001",
            is_vbc=Decimal("1000.00"),
            is_aliquota=Decimal("10.0000"),
            is_valor=Decimal("100.00"),
        )
        self._produto_is(
            nf,
            "002",
            is_vbc=Decimal("1000.00"),
            is_aliquota=Decimal("0.0000"),
            is_p_is_espec=Decimal("1.5000"),
            is_u_trib="LT",
            is_q_trib=Decimal("10.0000"),
            is_valor=Decimal("15.00"),
        )
        self._adicionar_produto_ibscbs(nf, "000", "gIBSCBS", codigo="003")
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=3000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self._assert_xsd_oficial(xml)
        dets = xml.xpath("//ns:det/ns:imposto", namespaces=self.ns)
        self.assertEqual([etree.QName(e).localname for e in dets[0]][-2:], ["IS", "IBSCBS"])
        ad_valorem, ad_rem = xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)
        self.assertEqual(
            [etree.QName(e).localname for e in ad_valorem],
            ["CSTIS", "cClassTribIS", "vBCIS", "pIS", "vIS"],
        )
        self.assertEqual(ad_valorem.findtext("ns:CSTIS", namespaces=self.ns), "000")
        self.assertEqual(
            [etree.QName(e).localname for e in ad_rem],
            ["CSTIS", "cClassTribIS", "vBCIS", "pIS", "adRemIS", "uTrib", "qTrib", "vIS"],
        )
        self.assertEqual(len(xml.xpath("//ns:det[3]/ns:imposto/ns:IS", namespaces=self.ns)), 0)

        total = xml.xpath("//ns:total", namespaces=self.ns)[0]
        self.assertEqual(
            [etree.QName(e).localname for e in total], ["ICMSTot", "ISTot", "IBSCBSTot", "vNFTot"]
        )
        self.assertEqual(total.findtext("ns:ISTot/ns:vIS", namespaces=self.ns), "115.00")
        v_nf = Decimal(total.findtext("ns:ICMSTot/ns:vNF", namespaces=self.ns))
        self.assertEqual(
            Decimal(total.findtext("ns:vNFTot", namespaces=self.ns)),
            v_nf + Decimal("115.00") + Decimal("3.00") + Decimal("27.00"),
        )

    def test_is_sem_base_emite_so_cst_e_classificacao(self):
        _fonte_dados.limpar_dados()
        nf = self._nota_fiscal(self._emitente(), self._cliente())
        self._produto_is(nf, "001")
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

        xml = self._serializar_e_assinar()

        self._assert_xsd_oficial(xml)
        is_tag = xml.xpath("//ns:det/ns:imposto/ns:IS", namespaces=self.ns)[0]
        self.assertEqual([etree.QName(e).localname for e in is_tag], ["CSTIS", "cClassTribIS"])
        self.assertEqual(xml.findtext(".//ns:ISTot/ns:vIS", namespaces=self.ns), "0.00")

    def test_notas_existentes_validam_no_xsd_oficial(self):
        for grupo in ("gIBSCBS", "nenhum"):
            with self.subTest(grupo=grupo):
                _fonte_dados.limpar_dados()
                nf = self._nota_fiscal(self._emitente(), self._cliente())
                self._adicionar_produto_ibscbs(nf, "000", grupo)
                nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)

                self._assert_xsd_oficial(self._serializar_e_assinar())

    def _nota_simples_hibrido(self, tipo_de_regime_ibscbs, codigo_atividade):
        _fonte_dados.limpar_dados()
        emitente = self._emitente()
        emitente.codigo_de_regime_tributario = "1"
        emitente.tipo_de_regime_ibscbs = tipo_de_regime_ibscbs
        nf = self._nota_fiscal(emitente, self._cliente())
        kwargs = self._base_product_kwargs()
        kwargs.update(
            icms_modalidade="102",
            icms_csosn="102",
            codigo_atividade_simples_nacional=codigo_atividade,
        )
        nf.adicionar_produto_servico(**kwargs)
        self._adicionar_produto_ibscbs(nf, "000", "gIBSCBS", codigo="002")
        nf.adicionar_pagamento(t_pag="01", x_pag="Dinheiro", v_pag=1000.00, ind_pag=0)
        return self._serializar_e_assinar()

    def test_simples_hibrido_emite_tpregimeibscbs_cativsn_e_gibscbs(self):
        xml = self._nota_simples_hibrido("1", "01")

        self._assert_xsd_oficial(xml)
        emit = [etree.QName(e).localname for e in xml.find(".//ns:emit", namespaces=self.ns)]
        self.assertEqual(emit[emit.index("CRT") :], ["CRT", "tpRegimeIBSCBS"])
        self.assertEqual(xml.findtext(".//ns:emit/ns:tpRegimeIBSCBS", namespaces=self.ns), "1")
        prod = [etree.QName(e).localname for e in xml.find(".//ns:det/ns:prod", namespaces=self.ns)]
        self.assertEqual(prod[prod.index("indTot") + 1], "cAtivSN")
        self.assertEqual(xml.findtext(".//ns:prod/ns:cAtivSN", namespaces=self.ns), "01")
        self.assertIsNotNone(xml.find(".//ns:IBSCBS/ns:gIBSCBS/ns:gCBS", namespaces=self.ns))
        self.assertIsNotNone(xml.find(".//ns:IBSCBSTot/ns:gCBS", namespaces=self.ns))

    def test_simples_sem_atributos_novos_serializa_como_antes(self):
        xml = self._nota_simples_hibrido("", "")

        self._assert_xsd_oficial(xml)
        self.assertNotIn(b"tpRegimeIBSCBS", etree.tostring(xml))
        self.assertNotIn(b"cAtivSN", etree.tostring(xml))
        emit = [etree.QName(e).localname for e in xml.find(".//ns:emit", namespaces=self.ns)]
        self.assertEqual(emit[-1], "CRT")
        prod = [etree.QName(e).localname for e in xml.find(".//ns:det/ns:prod", namespaces=self.ns)]
        self.assertEqual(prod[-1], "indTot")


if __name__ == "__main__":
    unittest.main()
