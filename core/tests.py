from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .models import Cliente, Venda
from .services import (
    calcular_divida_cliente,
    excluir_pagamento,
    gerar_link_whatsapp,
    registrar_pagamento,
    registrar_venda,
)


class GerenciaComercialServicesTest(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(
            nome='Maria Silva',
            telefone='74999999999',
            limite_fiado=Decimal('200.00'),
        )

    def test_venda_a_vista_fica_paga(self):
        venda = registrar_venda(
            cliente=self.cliente,
            descricao='Ração 10kg',
            valor_total=Decimal('80.00'),
            eh_fiado=False,
        )
        self.assertEqual(venda.status, Venda.Status.PAGA)
        self.assertEqual(venda.saldo_devedor, Decimal('0.00'))
        self.assertIsNone(venda.data_vencimento)
        self.assertEqual(venda.pagamentos.count(), 1)

    def test_venda_fiado_define_vencimento_30_dias(self):
        hoje = timezone.localdate()
        venda = registrar_venda(
            cliente=self.cliente,
            descricao='Cesta básica',
            valor_total=Decimal('120.00'),
            eh_fiado=True,
            data_compra=hoje,
        )
        self.assertEqual(venda.status, Venda.Status.ABERTA)
        self.assertEqual(venda.data_vencimento, hoje + timedelta(days=30))
        self.assertEqual(venda.saldo_devedor, Decimal('120.00'))

    def test_pagamento_parcial_e_quitacao(self):
        venda = registrar_venda(
            cliente=self.cliente,
            descricao='Mercadorias diversas',
            valor_total=Decimal('100.00'),
            eh_fiado=True,
            valor_entrada=Decimal('30.00'),
        )
        self.assertEqual(venda.status, Venda.Status.PARCIAL)
        self.assertEqual(venda.saldo_devedor, Decimal('70.00'))

        pag = registrar_pagamento(venda=venda, valor_pago=Decimal('70.00'))
        venda.refresh_from_db()
        self.assertEqual(venda.status, Venda.Status.PAGA)
        self.assertEqual(venda.saldo_devedor, Decimal('0.00'))

        # Estorno de pagamento volta status para PARCIAL
        excluir_pagamento(pag)
        venda.refresh_from_db()
        self.assertEqual(venda.status, Venda.Status.PARCIAL)
        self.assertEqual(venda.saldo_devedor, Decimal('70.00'))

    def test_impede_pagamento_maior_que_saldo(self):
        venda = registrar_venda(
            cliente=self.cliente,
            descricao='Teste saldo',
            valor_total=Decimal('50.00'),
            eh_fiado=True,
        )
        with self.assertRaises(ValidationError):
            registrar_pagamento(venda=venda, valor_pago=Decimal('50.01'))

    def test_respeita_limite_de_fiado(self):
        registrar_venda(
            cliente=self.cliente,
            descricao='Compra 1',
            valor_total=Decimal('150.00'),
            eh_fiado=True,
        )
        with self.assertRaises(ValidationError):
            registrar_venda(
                cliente=self.cliente,
                descricao='Compra 2',
                valor_total=Decimal('60.00'),
                eh_fiado=True,
            )
        self.assertEqual(calcular_divida_cliente(self.cliente), Decimal('150.00'))

    def test_gera_link_whatsapp(self):
        venda = registrar_venda(
            cliente=self.cliente,
            descricao='Café',
            valor_total=Decimal('25.00'),
            eh_fiado=True,
        )
        url = gerar_link_whatsapp(venda)
        self.assertIsNotNone(url)
        self.assertTrue(url.startswith('https://wa.me/5574999999999?text='))
