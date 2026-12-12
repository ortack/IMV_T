from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import administracion, noria, views

admin_api = DefaultRouter()
admin_api.register('eventos', administracion.EventoAdmin, basename='admin-eventos')
admin_api.register('psas', administracion.PsaAdmin, basename='admin-psas')
admin_api.register('usuarios', administracion.UsuarioAdmin, basename='admin-usuarios')
admin_api.register('destinos', administracion.DestinoAdmin, basename='admin-destinos')
admin_api.register('ambulancias', administracion.AmbulanciaAdmin, basename='admin-ambulancias')

urlpatterns = [
    path('', views.getRoutes, name='getRoutes'),
    path('login/', views.Login.as_view(), name='login'),
    path('me/', views.me, name='me'),
    path('admin/', include(admin_api.urls)),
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
    path('tarjetas/<int:tarjeta_id>/solicitar-traslado/', views.solicitarTraslado, name='solicitar_traslado'),
    path('tarjetas/<int:tarjeta_id>/asignar-hospital/', views.asignarHospital, name='asignar_hospital'),
    path('tarjetas/<int:tarjeta_id>/asignar-ambulancia/', views.asignarAmbulancia, name='asignar_ambulancia'),
    path('eventos/<int:evento_id>/ambulancias/', noria.ambulancias, name='ambulancias'),
    path('ambulancias/<int:ambulancia_id>/hacia-psa/', noria.hacia_psa, name='ambulancia_hacia_psa'),
    path('ambulancias/<int:ambulancia_id>/vuelve-noria/', noria.vuelve_a_noria, name='ambulancia_vuelve_noria'),
    path('tarjetas/<int:tarjeta_id>/llegada-hospital/', views.llegadaHospital, name='llegadaHospital'),
    path('tarjetas/<int:tarjeta_id>/alta-in-situ/', views.altaInSitu, name='altaInSitu'),
    path('tarjetas/<int:tarjeta_id>/exitus/', views.exitus, name='exitus'),
    path('tarjetas/<int:tarjeta_id>/historial/', views.historial, name='historial'),
]
