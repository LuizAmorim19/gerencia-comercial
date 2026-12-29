from datetime import timedelta
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone


def vencimento_padrao():
    """Retorna a data de vencimento padrão: 30 dias a partir de hoje."""
    return timezone.localdate() + timedelta(days=30)


class Cliente(models.Model):
    """Cliente do comércio que compra à vista ou fiado."""

    nome = models.CharField(max_length=120)
    telefone = models.CharField(
        max_length=20,
        blank=True,
        help_text='Somente números com DDD, ex.: 74999999999 (usado no link do WhatsApp).',
    )
    limite_fiado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Opcional. Limite máximo de dívida em aberto.',
    )
    observacoes = models.TextField(blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def __str__(self):
        return self.nome


class Venda(models.Model):
    """Registro de uma compra feita por um cliente."""

    class Status(models.TextChoices):
        ABERTA = 'ABERTA', 'Em aberto'
        PARCIAL = 'PARCIAL', 'Parcialmente paga'
        PAGA = 'PAGA', 'Paga'

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name='vendas',
    )
    descricao = models.CharField(
        max_length=255,
        help_text='Resumo do que foi comprado, ex.: 2 sacos de ração + 1 bebida.',
    )
    valor_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    data_compra = models.DateField(default=timezone.localdate, db_index=True)
    eh_fiado = models.BooleanField(default=False, db_index=True)
    data_vencimento = models.DateField(
        null=True,
        blank=True,
        db_index=True,
        help_text='Data de cobrança (para fiado, padrão de 30 dias).',
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ABERTA,
        db_index=True,
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data_compra', '-id']
        verbose_name = 'Venda'
        verbose_name_plural = 'Vendas'

    def __str__(self):
        return f'{self.cliente.nome} — R$ {self.valor_total} ({self.get_status_display()})'

    @property
    def total_pago(self) -> Decimal:
        """Soma todos os pagamentos registrados para esta venda."""
        total = self.pagamentos.aggregate(soma=Sum('valor_pago'))['soma']
        return total or Decimal('0.00')

    @property
    def saldo_devedor(self) -> Decimal:
        """Calcula quanto ainda falta pagar (nunca confia em campo manual)."""
        saldo = self.valor_total - self.total_pago
        return max(saldo, Decimal('0.00'))

    @property
    def esta_atrasada(self) -> bool:
        """Indica se é uma venda fiada em aberto após a data de vencimento."""
        return (
            self.eh_fiado
            and self.status != self.Status.PAGA
            and self.data_vencimento is not None
            and self.data_vencimento < timezone.localdate()
        )

    @property
    def vence_hoje(self) -> bool:
        return (
            self.eh_fiado
            and self.status != self.Status.PAGA
            and self.data_vencimento == timezone.localdate()
        )

    def atualizar_status(self, salvar=True):
        """Recalcula o status com base nos pagamentos reais."""
        pago = self.total_pago
        if pago >= self.valor_total:
            novo_status = self.Status.PAGA
        elif pago > Decimal('0.00'):
            novo_status = self.Status.PARCIAL
        else:
            novo_status = self.Status.ABERTA

        if self.status != novo_status:
            self.status = novo_status
            if salvar:
                self.save(update_fields=['status'])


class Pagamento(models.Model):
    """Pagamento (total ou parcial) abatido de uma venda."""

    class FormaPagamento(models.TextChoices):
        PIX = 'PIX', 'PIX'
        DINHEIRO = 'DINHEIRO', 'Dinheiro'
        CARTAO = 'CARTAO', 'Cartão'
        OUTRO = 'OUTRO', 'Outro'

    venda = models.ForeignKey(
        Venda,
        on_delete=models.CASCADE,
        related_name='pagamentos',
    )
    valor_pago = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    data_pagamento = models.DateField(default=timezone.localdate, db_index=True)
    forma_pagamento = models.CharField(
        max_length=10,
        choices=FormaPagamento.choices,
        default=FormaPagamento.PIX,
    )
    observacao = models.CharField(max_length=200, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data_pagamento', '-id']
        verbose_name = 'Pagamento'
        verbose_name_plural = 'Pagamentos'

    def __str__(self):
        return f'R$ {self.valor_pago} em {self.data_pagamento} ({self.get_forma_pagamento_display()})'
