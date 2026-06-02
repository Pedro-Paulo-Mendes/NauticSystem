from django.contrib import admin
from .models import Produto, ItemRastreado, Cliente, Pedido, ItemPedido, RevisaoMotor

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'descricao', 'categoria', 'preco_unitario', 'estoque_atual')
    list_editable = ('preco_unitario', 'estoque_atual') # Libera a edição na própria lista!
    list_filter = ('categoria', 'ativo') # Restaura os filtros laterais
    search_fields = ('codigo', 'descricao') # Restaura a barra de pesquisa
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('codigo', 'descricao', 'imagem', 'categoria', 'ativo')
        }),
        ('Valores e Estoque', {
            'fields': ('preco_unitario', 'estoque_atual', 'estoque_minimo'),
            'classes': ('collapse',) # Permite minimizar esse bloco
        }),
    )

@admin.register(ItemRastreado)
class ItemRastreadoAdmin(admin.ModelAdmin):
    list_display = ('produto', 'numero_serie', 'hin', 'status', 'ano_fabricacao')
    list_filter = ('status', 'ano_fabricacao')
    search_fields = ('numero_serie', 'hin')

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'documento', 'cidade', 'uf', 'ativo')
    search_fields = ('nome', 'documento') # Essencial para o autocomplete_fields do Pedido funcionar

@admin.register(RevisaoMotor)
class RevisaoMotorAdmin(admin.ModelAdmin):
    list_display = ('motor', 'cliente', 'tipo', 'data_entrada', 'horimetro_entrada', 'concluida')
    list_filter = ('tipo', 'data_entrada')

# --- Configuração de Pedidos (Mestre-Detalhe) ---

class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 1  # Deixa 1 linha em branco por padrão para facilitar a adição de novos itens

@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'data_pedido', 'status') 
    list_filter = ('status', 'data_pedido')
    search_fields = ('id', 'cliente__nome')
    inlines = [ItemPedidoInline]
    
    # Melhorias de UX aplicadas:
    date_hierarchy = 'data_pedido'      # Cria a linha do tempo clicável por data no topo da lista
    autocomplete_fields = ['cliente']   # Transforma a seleção de clientes em uma barra de pesquisa inteligente