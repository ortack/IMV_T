from django.urls import path

from . import views

urlpatterns = [
    path('entrada/', views.entrada, name='radio_entrada'),
    path('salida/', views.salida, name='radio_salida'),
    path('salida/<int:mensaje_id>/estado/', views.salida_estado, name='radio_salida_estado'),
    path('nodos/', views.nodos, name='radio_nodos'),
    path('alarma/', views.alarma, name='radio_alarma'),
]
