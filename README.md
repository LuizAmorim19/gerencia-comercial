<div align="center">

<img src="static/icons/favicon.svg" alt="Logo Gerência Comercial" width="72" height="72" />

# Gerência Comercial

**O caderninho de fiado do comércio local — agora no celular, automático e sem dor de cabeça.**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?style=flat&logo=django&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-Instalável%20no%20Celular-16833c?style=flat)
![Tests](https://img.shields.io/badge/Testes-6%2F6%20Passando-22c55e?style=flat)

[Ver em produção](https://luizao9999.pythonanywhere.com/login/) · [Funcionalidades](#-o-que-o-sistema-faz) · [Telas do sistema](#-conheça-o-sistema-por-dentro) · [Arquitetura](#-engenharia-e-boas-práticas)

</div>

---

## 💡 O problema que ele resolve

Pequenos comércios que vendem **fiado** costumam anotar tudo no papel: esquecem quem pagou metade, perdem a data de cobrança e levam prejuízo no fim do mês.

O **Gerência Comercial** substitui o caderninho por um **aplicativo leve no celular (PWA)**, feito para o comerciante usar com uma mão no balcão — com login seguro, cálculo automático de quanto falta pagar e cobrança pronta no WhatsApp em 1 toque.

---

## 📱 Conheça o sistema por dentro

> *Todas as telas abaixo usam dados fictícios de demonstração.*

<table>
  <tr>
    <td align="center" width="50%">
      <strong>1. Painel "Hoje" — Alertas e Cobrança em 1 Toque</strong><br/>
      Mostra quanto tem a receber, quanto entrou no mês, quem está <strong>atrasado</strong> (em vermelho) e quem <strong>vence hoje</strong> — já com botão verde que abre o <strong>WhatsApp</strong> com a mensagem de cobrança pronta.<br/><br/>
      <img src="docs/screenshots/01-dashboard.png" alt="Painel Hoje" width="280" />
    </td>
    <td align="center" width="50%">
      <strong>2. Adicionar Venda — Rápido no Balcão</strong><br/>
      Permite escolher um cliente existente <strong>ou cadastrar um novo na hora</strong> sem sair da tela. Ao marcar <em>"Venda fiada"</em>, abre automaticamente a data de vencimento (+30 dias padrão) e o valor de entrada.<br/><br/>
      <img src="docs/screenshots/02-nova-venda.png" alt="Adicionar Venda" width="280" />
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>3. Detalhe da Venda & Pagamento Parcial</strong><br/>
      O cliente pagou só uma parte? O sistema abate o valor, mostra <strong>quanto já foi pago</strong>, <strong>quanto falta</strong>, muda o status automaticamente (<em>Aberta → Parcial → Paga</em>) e guarda o histórico completo.<br/><br/>
      <img src="docs/screenshots/03-venda-detalhe.png" alt="Detalhe da Venda" width="280" />
    </td>
    <td align="center" width="50%">
      <strong>4. Carteira de Clientes</strong><br/>
      Busca instantânea por nome e visão imediata de quem está <strong>Em dia</strong> (verde) ou <strong>Devendo</strong> (vermelho), com acesso ao histórico completo de compras de cada cliente.<br/><br/>
      <img src="docs/screenshots/04-clientes.png" alt="Carteira de Clientes" width="280" />
    </td>
  </tr>
</table>

---

## ✨ O que o sistema faz

- **Controle de fiado com vencimento automático:** vendas fiadas já nascem com vencimento padrão de **30 dias** (personalizável) e respeitam o **limite de crédito** de cada cliente.
- **Pagamentos parciais sem erro de conta:** o saldo devedor é sempre calculado dinamicamente (`valor_total - soma_dos_pagamentos`), evitando divergência de valores.
- **Cobrança em 1 clique no WhatsApp:** gera link direto (`wa.me`) com nome do cliente, itens comprados, valor restante e data de vencimento — sem custo de API externa.
- **Instalável no celular (PWA):** o cliente adiciona o ícone na tela inicial do Android/iPhone e usa em tela cheia, sem barra de navegador.
- **Separação Admin × Cliente:** painel `/admin` exclusivo para o desenvolvedor/administrador e acesso restrito ao sistema para o lojista.

---

## 🏗️ Engenharia e boas práticas

Projeto desenvolvido do zero até produção com foco em **segurança, integridade financeira e leveza**:

| Pilar | O que foi aplicado |
|---|---|
| **Precisão financeira** | `DecimalField` em todos os campos monetários (zero `float` para evitar erros de arredondamento). |
| **Integridade (ACID)** | Camada dedicada em `core/services.py` com `@transaction.atomic` em vendas, pagamentos e estornos, além de `on_delete=PROTECT` em `Venda.cliente`. |
| **Performance** | Índices (`db_index=True`) nos campos de filtro e `select_related` / `prefetch_related` para evitar N+1 queries. CSS puro leve sem frameworks pesados. |
| **Segurança** | Segredos isolados via `.env`, `@login_required` em todas as telas, `@require_POST` em exclusões, proteção CSRF/XSS, HTTPS forçado e Service Worker que **nunca faz cache de dados financeiros**. |
| **Qualidade** | Suite de testes automatizados em `core/tests.py` (6/6 passando) validando regras de venda, fiado, limite, pagamento parcial, estorno e link do WhatsApp. |

---

## ▶️ Como executar localmente

```bash
git clone https://github.com/LuizAmorim19/gerencia-comercial.git
cd gerencia-comercial

python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
# source venv/bin/activate

pip install -r requirements.txt

# Copie .env.example para .env e preencha SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Para rodar os testes automatizados:

```bash
python manage.py test core
```

---

## 👤 Autor

Desenvolvido por **Luiz Antonio Lacerda Amorim** · [LinkedIn](https://www.linkedin.com/in/luiz-antonio-lacerda-amorim-6ab779278/) · [GitHub](https://github.com/LuizAmorim19)
