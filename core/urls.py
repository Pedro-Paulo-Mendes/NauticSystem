from django.urls import path
from . import views

urlpatterns = [
    path('', views.vitrine_produtos, name='vitrine'),
]