from django.shortcuts import render
from .models import Produto

def vitrine_produtos(request):
    # Busca apenas os produtos que estão marcados como "ativo=True" no painel
    produtos = Produto.objects.filter(ativo=True)
    
    # Envia essa lista de produtos para o nosso arquivo HTML
    contexto = {
        'produtos': produtos
    }
    return render(request, 'core/vitrine.html', contexto)
