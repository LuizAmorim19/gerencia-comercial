from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ClienteForm, PagamentoForm, VendaForm
from .models import Cliente, Pagamento, Venda
from .services import (
    calcular_divida_cliente,
    excluir_pagamento,
    gerar_link_whatsapp,
    registrar_pagamento,
    registrar_venda,
    resumo_dashboard,
)


@login_required
def dashboard(request):
    contexto = resumo_dashboard()
    for grupo in ('atrasadas', 'vencem_hoje', 'a_vencer'):
        for venda in contexto[grupo]:
            venda.whatsapp_url = gerar_link_whatsapp(venda)
    return render(request, 'core/dashboard.html', contexto)


@login_required
def clientes_lista(request):
    busca = request.GET.get('q', '').strip()
    clientes = Cliente.objects.all()
    if busca:
        clientes = clientes.filter(nome__icontains=busca)
    clientes_com_divida = [
        {'cliente': c, 'divida': calcular_divida_cliente(c)}
        for c in clientes
    ]
    return render(
        request,
        'core/clientes_lista.html',
        {'clientes_com_divida': clientes_com_divida, 'busca': busca},
    )


@login_required
def cliente_novo(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            messages.success(request, f'Cliente "{cliente.nome}" cadastrado com sucesso.')
            return redirect('clientes_lista')
    else:
        form = ClienteForm()
    return render(request, 'core/cliente_form.html', {'form': form, 'titulo': 'Novo cliente'})


@login_required
def cliente_editar(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, f'Cliente "{cliente.nome}" atualizado.')
            return redirect('cliente_detalhe', pk=cliente.pk)
    else:
        form = ClienteForm(instance=cliente)
    return render(
        request,
        'core/cliente_form.html',
        {'form': form, 'titulo': f'Editar {cliente.nome}'},
    )


@login_required
def cliente_detalhe(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    vendas = cliente.vendas.prefetch_related('pagamentos').all()
    for venda in vendas:
        venda.whatsapp_url = gerar_link_whatsapp(venda)
    divida_total = calcular_divida_cliente(cliente)
    return render(
        request,
        'core/cliente_detalhe.html',
        {'cliente': cliente, 'vendas': vendas, 'divida_total': divida_total},
    )


@login_required
def vendas_lista(request):
    filtro_status = request.GET.get('status', '')
    vendas = Venda.objects.select_related('cliente').prefetch_related('pagamentos')
    if filtro_status in Venda.Status.values:
        vendas = vendas.filter(status=filtro_status)
    return render(
        request,
        'core/vendas_lista.html',
        {'vendas': vendas, 'filtro_status': filtro_status, 'status_choices': Venda.Status.choices},
    )


@login_required
def venda_nova(request):
    cliente_id = request.GET.get('cliente')
    initial = {'cliente': cliente_id} if cliente_id else None

    if request.method == 'POST':
        form = VendaForm(request.POST)
        if form.is_valid():
            dados = dict(form.cleaned_data)
            novo_nome = dados.pop('novo_cliente_nome', '')
            novo_telefone = dados.pop('novo_cliente_telefone', '')
            cliente = dados.get('cliente')
            try:
                if not cliente:
                    cliente = Cliente.objects.create(
                        nome=novo_nome,
                        telefone=novo_telefone,
                    )
                    dados['cliente'] = cliente
                venda = registrar_venda(**dados)
                messages.success(request, f'Venda de R$ {venda.valor_total:.2f} registrada!')
                return redirect('venda_detalhe', pk=venda.pk)
            except ValidationError as exc:
                form.add_error(None, exc.message)
    else:
        form = VendaForm(initial=initial)

    return render(request, 'core/venda_form.html', {'form': form})


@login_required
def venda_detalhe(request, pk):
    venda = get_object_or_404(
        Venda.objects.select_related('cliente').prefetch_related('pagamentos'),
        pk=pk,
    )
    if request.method == 'POST':
        form = PagamentoForm(request.POST)
        if form.is_valid():
            try:
                registrar_pagamento(venda=venda, **form.cleaned_data)
                messages.success(request, 'Pagamento registrado com sucesso!')
                return redirect('venda_detalhe', pk=venda.pk)
            except ValidationError as exc:
                form.add_error(None, exc.message)
    else:
        form = PagamentoForm(initial={'valor_pago': venda.saldo_devedor})

    return render(
        request,
        'core/venda_detalhe.html',
        {
            'venda': venda,
            'form': form,
            'whatsapp_url': gerar_link_whatsapp(venda),
        },
    )


@login_required
@require_POST
def pagamento_excluir(request, pk):
    pagamento = get_object_or_404(Pagamento, pk=pk)
    venda_pk = pagamento.venda_id
    excluir_pagamento(pagamento)
    messages.info(request, 'Pagamento removido e saldo recalculado.')
    return redirect('venda_detalhe', pk=venda_pk)


def manifest_json(request):
    caminho = settings.BASE_DIR / 'static' / 'manifest.json'
    return HttpResponse(caminho.read_text(encoding='utf-8'), content_type='application/manifest+json')


def service_worker(request):
    caminho = settings.BASE_DIR / 'static' / 'service-worker.js'
    return HttpResponse(caminho.read_text(encoding='utf-8'), content_type='application/javascript')
