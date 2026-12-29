from decimal import Decimal

from django import forms
from django.utils import timezone

from .models import Cliente, Pagamento, Venda


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ('nome', 'telefone', 'limite_fiado', 'observacoes', 'ativo')
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex.: Maria Silva'}),
            'telefone': forms.TextInput(attrs={'placeholder': 'Ex.: 74999999999'}),
            'limite_fiado': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': 'Opcional'}),
            'observacoes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Anotações opcionais'}),
        }


class VendaForm(forms.Form):
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.filter(ativo=True),
        required=False,
        empty_label='— Selecionar cliente existente —',
        label='Cliente já cadastrado',
    )
    novo_cliente_nome = forms.CharField(
        max_length=120,
        required=False,
        label='Ou cadastrar novo cliente agora (nome)',
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: João Souza'}),
    )
    novo_cliente_telefone = forms.CharField(
        max_length=20,
        required=False,
        label='WhatsApp do novo cliente (opcional)',
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: 74999999999'}),
    )
    descricao = forms.CharField(
        max_length=255,
        label='O que foi comprado',
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: 2 sacos de ração + 1 bebida'}),
    )
    valor_total = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
        label='Valor total (R$)',
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}),
    )
    data_compra = forms.DateField(
        initial=timezone.localdate,
        label='Data da compra',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    eh_fiado = forms.BooleanField(
        required=False,
        label='Venda fiada (pagar depois)',
    )
    data_vencimento = forms.DateField(
        required=False,
        label='Data de vencimento (fiado)',
        help_text='Deixe em branco para usar +30 dias automaticamente.',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    valor_entrada = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.00'),
        initial=Decimal('0.00'),
        required=False,
        label='Valor pago agora / Entrada (R$)',
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
    )
    forma_pagamento = forms.ChoiceField(
        choices=Pagamento.FormaPagamento.choices,
        initial=Pagamento.FormaPagamento.PIX,
        label='Forma de pagamento',
    )

    def clean_valor_entrada(self):
        return self.cleaned_data.get('valor_entrada') or Decimal('0.00')

    def clean(self):
        cleaned = super().clean()
        cliente = cleaned.get('cliente')
        novo_nome = (cleaned.get('novo_cliente_nome') or '').strip()
        if not cliente and not novo_nome:
            raise forms.ValidationError(
                'Selecione um cliente já cadastrado ou digite o nome de um novo cliente.'
            )
        cleaned['novo_cliente_nome'] = novo_nome
        cleaned['novo_cliente_telefone'] = (cleaned.get('novo_cliente_telefone') or '').strip()
        return cleaned


class PagamentoForm(forms.Form):
    valor_pago = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
        label='Valor pago (R$)',
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}),
    )
    data_pagamento = forms.DateField(
        initial=timezone.localdate,
        label='Data do pagamento',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )
    forma_pagamento = forms.ChoiceField(
        choices=Pagamento.FormaPagamento.choices,
        initial=Pagamento.FormaPagamento.PIX,
        label='Forma de pagamento',
    )
    observacao = forms.CharField(
        max_length=200,
        required=False,
        label='Observação',
        widget=forms.TextInput(attrs={'placeholder': 'Opcional'}),
    )
