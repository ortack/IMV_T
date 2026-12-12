from django.urls import path

from . import views

urlpatterns = [
    path('', views.getRoutes, name='getRoutes'),
    path('login/', views.Login.as_view(), name='login'),
    path('me/', views.me, name='me'),
    path('eventos/', views.getEventos, name='getEventos'),
    path('eventos/<int:evento_id>/', views.getEvento, name='getEvento'),
    path('eventos/<int:evento_id>/tarjetas/', views.getTarjetas, name='getTarjetas'),
    path('eventos/<int:evento_id>/psas/', views.getPsas, name='getPsas'),
    path('eventos/<int:evento_id>/resumen/', views.getResumen, name='getResumen'),
    path('destinos/', views.getDestinos, name='getDestinos'),
    path('patologias/', views.getPatologias, name='getPatologias'),
    path('roles/', views.getRoles, name='getRoles'),
    path('tarjetas/', views.createTarjeta, name='createTarjeta'),
    path('tarjetas/buscar/', views.buscarTarjeta, name='buscarTarjeta'),
    path('tarjetas/<int:tarjeta_id>/', views.tarjeta, name='tarjeta'),
    path('tarjetas/<int:tarjeta_id>/retriaje/', views.retriaje, name='retriaje'),
    path('tarjetas/<int:tarjeta_id>/psa-in/', views.psaIn, name='psaIn'),
    path('tarjetas/<int:tarjeta_id>/segundo-triaje/', views.segundoTriaje, name='segundoTriaje'),
    path('tarjetas/<int:tarjeta_id>/evacuacion/', views.evacuacion, name='evacuacion'),
    path('tarjetas/<int:tarjeta_id>/salida/', views.salida, name='salida'),
    path('tarjetas/<int:tarjeta_id>/llegada-hospital/', views.llegadaHospital, name='llegadaHospital'),
    path('tarjetas/<int:tarjeta_id>/alta-in-situ/', views.altaInSitu, name='altaInSitu'),
    path('tarjetas/<int:tarjeta_id>/exitus/', views.exitus, name='exitus'),
    path('tarjetas/<int:tarjeta_id>/historial/', views.historial, name='historial'),
]
