from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Ambulancia, Evento, Tarjeta, Roll, Destino, Historial, Patologia, PerfilUsuario, Psa


class PerfilInline(admin.StackedInline):
    model = PerfilUsuario
    can_delete = False
    verbose_name_plural = 'Funcion en el IMV'


class UsuarioAdmin(UserAdmin):
    inlines = [PerfilInline]
    list_display = UserAdmin.list_display + ('funcion',)

    @admin.display(description='Funcion')
    def funcion(self, obj):
        perfil = getattr(obj, 'perfil', None)
        return perfil.roll if perfil else None


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'codigo', 'lugar', 'fecha', 'activo')
    list_filter = ('activo',)


admin.site.unregister(User)
admin.site.register(User, UsuarioAdmin)
admin.site.register(Tarjeta)
admin.site.register(Roll)
admin.site.register(Destino)
admin.site.register(Patologia)
admin.site.register(Historial)
admin.site.register(Psa)
admin.site.register(PerfilUsuario)


@admin.register(Ambulancia)
class AmbulanciaAdmin(admin.ModelAdmin):
    list_display = ('indicativo', 'tipo_recurso', 'plazas', 'estado', 'evento', 'hora_llegada_noria')
    list_filter = ('evento', 'estado', 'tipo_recurso')


from .models import MensajeRadioSaliente, NodoRadio, OperacionRecibida  # noqa: E402


@admin.register(NodoRadio)
class NodoRadioAdmin(admin.ModelAdmin):
    list_display = ('nombre_corto', 'num', 'usuario', 'roll', 'es_mando', 'visto', 'bateria', 'snr')


@admin.register(MensajeRadioSaliente)
class MensajeRadioSalienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'tipo', 'destino', 'seq', 'estado', 'intentos', 'creado')
    list_filter = ('estado', 'tipo')


@admin.register(OperacionRecibida)
class OperacionRecibidaAdmin(admin.ModelAdmin):
    list_display = ('clave', 'tipo', 'resultado', 'motivo', 'tarjeta', 'hora')
    list_filter = ('canal', 'resultado')
