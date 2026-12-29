from datetime import timedelta
from decimal import Decimal
from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import Cliente, Pagamento, Venda


@transaction.atomic
def registrar_venda(
    *,
    cliente: Cliente,
    descricao: str,
    valor_total: Decimal,
    eh_fiado: bool,
    data_compra=None,
    data_vencimento=None,
    valor_entrada: Decimal = Decimal('0.00'),
    forma_pagamento: str = Pagamento.FormaPagamento.PIX,
) -> Venda:
    """
    Cria uma venda com regras de negócio centralizadas:
    - Se for fiado e não informar vencimento, define data_compra + 30 dias.
    - Se NÃO for fiado, considera paga na hora (gera pagamento do valor total).
    - Se for fiado com entrada, gera o pagamento parcial e atualiza o status.
    - Valida limite de fiado do cliente (se configurado).
    """
    if valor_total <= Decimal('0.00'):
        raise ValidationError('O valor total da venda deve ser maior que zero.')
    if valor_entrada < Decimal('0.00'):
        raise ValidationError('A entrada não pode ser negativa.')
    if valor_entrada > valor_total:
        raise ValidationError('A entrada não pode ser maior que o valor total.')

    data_compra = data_compra or timezone.localdate()

    if eh_fiado:
        data_vencimento = data_vencimento or (data_compra + timedelta(days=30))
        saldo_novo = valor_total - valor_entrada
        if cliente.limite_fiado is not None and saldo_novo > Decimal('0.00'):
            divida_atual = calcular_divida_cliente(cliente)
            if divida_atual + saldo_novo > cliente.limite_fiado:
                raise ValidationError(
                    f'Esta venda ultrapassa o limite de fiado de {cliente.nome} '
                    f'(limite: R$ {cliente.limite_fiado:.2f}, dívida atual: R$ {divida_atual:.2f}).'
                )
    else:
        data_vencimento = None
        valor_entrada = valor_total

    venda = Venda.objects.create(
        cliente=cliente,
        descricao=descricao,
        valor_total=valor_total,
        data_compra=data_compra,
        eh_fiado=eh_fiado,
        data_vencimento=data_vencimento,
        status=Venda.Status.ABERTA,
    )

    if valor_entrada > Decimal('0.00'):
        Pagamento.objects.create(
            venda=venda,
            valor_pago=valor_entrada,
            data_pagamento=data_compra,
            forma_pagamento=forma_pagamento,
            observacao='Pagamento inicial' if eh_fiado else 'Pagamento à vista',
        )

    venda.atualizar_status(salvar=True)
    return venda


@transaction.atomic
def registrar_pagamento(
    *,
    venda: Venda,
    valor_pago: Decimal,
    forma_pagamento: str = Pagamento.FormaPagamento.PIX,
    data_pagamento=None,
    observacao: str = '',
) -> Pagamento:
    """
    Registra um pagamento parcial ou total em uma venda.
    Impede valor <= 0 e valor maior que o saldo devedor.
    """
    if valor_pago <= Decimal('0.00'):
        raise ValidationError('O valor pago deve ser maior que zero.')

    saldo = venda.saldo_devedor
    if valor_pago > saldo:
        raise ValidationError(
            f'O valor informado (R$ {valor_pago:.2f}) é maior que o saldo devedor (R$ {saldo:.2f}).'
        )

    pagamento = Pagamento.objects.create(
        venda=venda,
        valor_pago=valor_pago,
        data_pagamento=data_pagamento or timezone.localdate(),
        forma_pagamento=forma_pagamento,
        observacao=observacao,
    )
    venda.atualizar_status(salvar=True)
    return pagamento


@transaction.atomic
def excluir_pagamento(pagamento: Pagamento) -> None:
    """Remove um pagamento e recalcula o status da venda correspondente."""
    venda = pagamento.venda
    pagamento.delete()
    venda.atualizar_status(salvar=True)


def calcular_divida_cliente(cliente: Cliente) -> Decimal:
    """Retorna o total em aberto (fiado não quitado) de um cliente."""
    vendas_abertas = cliente.vendas.filter(
        eh_fiado=True,
    ).exclude(
        status=Venda.Status.PAGA,
    ).prefetch_related('pagamentos')
    return sum((v.saldo_devedor for v in vendas_abertas), Decimal('0.00'))


def resumo_dashboard() -> dict:
    """
    Agrega os números principais para a tela inicial ("Hoje"):
    - total a receber (fiados abertos/parciais)
    - vendas vencendo hoje
    - vendas atrasadas
    - total recebido no mês atual
    """
    hoje = timezone.localdate()
    inicio_mes = hoje.replace(day=1)

    fiados_abertos = (
        Venda.objects.filter(eh_fiado=True)
        .exclude(status=Venda.Status.PAGA)
        .select_related('cliente')
        .prefetch_related('pagamentos')
        .order_by('data_vencimento', 'id')
    )

    atrasadas = []
    vencem_hoje = []
    a_vencer = []
    total_a_receber = Decimal('0.00')

    for venda in fiados_abertos:
        saldo = venda.saldo_devedor
        total_a_receber += saldo
        if venda.data_vencimento and venda.data_vencimento < hoje:
            atrasadas.append(venda)
        elif venda.data_vencimento == hoje:
            vencem_hoje.append(venda)
        else:
            a_vencer.append(venda)

    recebido_no_mes = (
        Pagamento.objects.filter(data_pagamento__gte=inicio_mes)
        .aggregate(soma=Sum('valor_pago'))['soma']
        or Decimal('0.00')
    )

    return {
        'hoje': hoje,
        'total_a_receber': total_a_receber,
        'recebido_no_mes': recebido_no_mes,
        'atrasadas': atrasadas,
        'vencem_hoje': vencem_hoje,
        'a_vencer': a_vencer,
        'total_atrasadas': len(atrasadas),
        'total_vencem_hoje': len(vencem_hoje),
    }


def gerar_link_whatsapp(venda: Venda) -> str | None:
    """Gera link wa.me com mensagem pronta de cobrança (sem custo de API)."""
    telefone = ''.join(ch for ch in venda.cliente.telefone if ch.isdigit())
    if not telefone:
        return None
    if not telefone.startswith('55'):
        telefone = f'55{telefone}'

    vencimento = (
        venda.data_vencimento.strftime('%d/%m/%Y')
        if venda.data_vencimento
        else 'combinada'
    )
    mensagem = (
        f'Olá, {venda.cliente.nome}! Tudo bem? '
        f'Passando para lembrar da compra "{venda.descricao}" '
        f'no valor em aberto de R$ {venda.saldo_devedor:.2f} '
        f'(vencimento: {vencimento}). Qualquer dúvida estou à disposição!'
    )
    return f'https://wa.me/{telefone}?text={quote(mensagem)}'
