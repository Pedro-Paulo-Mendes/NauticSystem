from django.contrib import admin
from .models import Produto, ItemRastreado, Cliente, Pedido, ItemPedido, RevisaoMotor

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'descricao', 'categoria', 'preco_unitario', 'estoque_atual', 'estoque_baixo')
    list_filter = ('categoria', 'ativo')
    search_fields = ('codigo', 'descricao')

@admin.register(ItemRastreado)
class ItemRastreadoAdmin(admin.ModelAdmin):
    list_display = ('produto', 'numero_serie', 'hin', 'status', 'ano_fabricacao')
    list_filter = ('status', 'ano_fabricacao')
    search_fields = ('numero_serie', 'hin')

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'documento', 'cidade', 'uf', 'ativo')
    search_fields = ('nome', 'documento')

@admin.register(RevisaoMotor)
class RevisaoMotorAdmin(admin.ModelAdmin):
    list_display = ('motor', 'cliente', 'tipo', 'data_entrada', 'horimetro_entrada', 'concluida')
    list_filter = ('tipo', 'data_entrada')

# Registrando os outros de forma simples
admin.site.register(Pedido)
admin.site.register(ItemPedido)
