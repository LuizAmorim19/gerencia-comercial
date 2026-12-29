from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('clientes/', views.clientes_lista, name='clientes_lista'),
    path('clientes/novo/', views.cliente_novo, name='cliente_novo'),
    path('clientes/<int:pk>/', views.cliente_detalhe, name='cliente_detalhe'),
    path('clientes/<int:pk>/editar/', views.cliente_editar, name='cliente_editar'),
    path('vendas/', views.vendas_lista, name='vendas_lista'),
    path('vendas/nova/', views.venda_nova, name='venda_nova'),
    path('vendas/<int:pk>/', views.venda_detalhe, name='venda_detalhe'),
    path('pagamentos/<int:pk>/excluir/', views.pagamento_excluir, name='pagamento_excluir'),
    path('manifest.json', views.manifest_json, name='manifest_json'),
    path('service-worker.js', views.service_worker, name='service_worker'),
]
