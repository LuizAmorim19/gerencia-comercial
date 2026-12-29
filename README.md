# Gerência Comercial

Sistema web **mobile-first** e **PWA** para administração de comércio local, com controle de clientes, vendas à vista ou **fiado** (pagamento futuro com vencimento padrão de 30 dias), pagamentos parciais e alertas de cobrança via **WhatsApp**.

## Funcionalidades

- **Dashboard ("Hoje"):** resumo de valores a receber, recebido no mês, vendas **atrasadas**, vendas que **vencem hoje** e próximos vencimentos.
- **Gestão de clientes:** cadastro, edição, busca por nome, limite de fiado e histórico completo.
- **Registro rápido de vendas:** permite escolher um cliente existente **ou cadastrar um novo cliente na hora**, com exibição dinâmica de campos de fiado.
- **Pagamentos parciais e totais:** cálculo automático do saldo devedor (`valor_total - total_pago`), status (`ABERTA`, `PARCIAL`, `PAGA`) e remoção com confirmação.
- **Cobrança pelo WhatsApp:** link direto (`wa.me`) com mensagem pronta e valor em aberto.
- **PWA instalável:** pode ser adicionado à tela inicial do celular como aplicativo.

## Stack

- **Backend:** Python, Django 6
- **Banco de dados:** SQLite (desenvolvimento) / PostgreSQL (produção)
- **Frontend:** Templates Django, CSS puro responsivo, JavaScript leve
- **PWA:** `manifest.json` + `service-worker.js` (cache apenas de assets estáticos)

## Boas práticas aplicadas

- **Precisão financeira:** `DecimalField` em todos os valores monetários (sem `float`).
- **Integridade:** `@transaction.atomic` nas operações de venda e pagamento + `on_delete=PROTECT` em `Venda.cliente`.
- **Performance:** índices (`db_index=True`), `select_related` e `prefetch_related` para evitar N+1 queries.
- **Segurança:** segredos via `.env`, `@login_required`, `@require_POST` em exclusões, proteção CSRF e auto-escape contra XSS.
- **Testes automatizados:** regras de negócio cobertas em `core/tests.py`.

## Como executar localmente

```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Copie .env.example para .env e preencha SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Para rodar os testes:

```bash
python manage.py test core
```
