from django.contrib import admin

from .models import Cliente, Pagamento, Venda


class PagamentoInline(admin.TabularInline):
    """Permite lançar pagamentos direto na tela da Venda no /admin."""

    model = Pagamento
    extra = 0
    fields = ('valor_pago', 'data_pagamento', 'forma_pagamento', 'observacao')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'telefone', 'limite_fiado', 'ativo', 'criado_em')
    list_filter = ('ativo',)
    search_fields = ('nome', 'telefone')


@admin.register(Venda)
class VendaAdmin(admin.ModelAdmin):
    list_display = (
        'cliente',
        'descricao',
        'valor_total',
        'saldo_devedor_display',
        'eh_fiado',
        'data_compra',
        'data_vencimento',
        'status',
    )
    list_filter = ('status', 'eh_fiado', 'data_compra', 'data_vencimento')
    search_fields = ('cliente__nome', 'descricao')
    inlines = [PagamentoInline]

    @admin.display(description='Saldo devedor')
    def saldo_devedor_display(self, obj):
        return f'R$ {obj.saldo_devedor:.2f}'


@admin.register(Pagamento)
class PagamentoAdmin(admin.ModelAdmin):
    list_display = ('venda', 'valor_pago', 'data_pagamento', 'forma_pagamento')
    list_filter = ('forma_pagamento', 'data_pagamento')
    search_fields = ('venda__cliente__nome', 'venda__descricao')
