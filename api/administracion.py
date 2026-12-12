"""API de administracion (/api/admin/): eventos, PSA, usuarios y hospitales.

Solo para administradores: usuarios is_staff o con la funcion Jefe del Dispositivo Sanitario.
No se borra nada desde aqui: eventos, PSA, hospitales y usuarios se desactivan.
"""
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from tarjetas.models import Ambulancia, Destino, Evento, PerfilUsuario, Psa, Roll

from .serializers import DestinosSerializer, EventosSerializer, PsasSerializer

FUNCIONES_ADMIN = ('JEFE_DISPOSITIVO',)


def es_admin(usuario):
    if not usuario or not usuario.is_authenticated:
        return False
    if usuario.is_staff:
        return True
    perfil = PerfilUsuario.objects.filter(usuario=usuario).select_related('roll').first()
    return bool(perfil and perfil.roll and perfil.roll.codigo in FUNCIONES_ADMIN)


class EsAdmin(permissions.BasePermission):
    message = 'Solo los administradores pueden usar la administracion.'

    def has_permission(self, request, view):
        return es_admin(request.user)


class BaseAdmin(viewsets.ModelViewSet):
    permission_classes = [EsAdmin]
    http_method_names = ['get', 'post', 'patch']  # sin borrado: se desactiva


class EventoAdmin(BaseAdmin):
    serializer_class = EventosSerializer
    queryset = Evento.objects.order_by('-activo', '-id')

    @action(detail=True, methods=['post'])
    def concluir(self, request, pk=None):
        evento = self.get_object()
        evento.hora_conclusion = timezone.now()
        evento.activo = False
        evento.save()
        return Response(EventosSerializer(evento).data)


class PsaAdmin(BaseAdmin):
    serializer_class = PsasSerializer

    def get_queryset(self):
        psas = Psa.objects.order_by('-activo', 'nombre')
        if self.request.GET.get('evento'):
            psas = psas.filter(evento=self.request.GET['evento'])
        return psas


class AmbulanciaAdminSerializer(serializers.ModelSerializer):
    tarjeta_num = serializers.CharField(source='tarjeta.num_t', read_only=True, default=None)

    class Meta:
        model = Ambulancia
        fields = ['id', 'evento', 'indicativo', 'tipo_recurso', 'estado', 'tarjeta_num', 'hora_llegada_noria']
        read_only_fields = ['estado', 'hora_llegada_noria']


class AmbulanciaAdmin(BaseAdmin):
    serializer_class = AmbulanciaAdminSerializer

    def get_queryset(self):
        lista = Ambulancia.objects.select_related('tarjeta').order_by('indicativo')
        if self.request.GET.get('evento'):
            lista = lista.filter(evento=self.request.GET['evento'])
        return lista


class DestinoAdmin(BaseAdmin):
    serializer_class = DestinosSerializer
    queryset = Destino.objects.order_by('-activo', 'lugar')


class UsuarioSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=6,
                                     style={'input_type': 'password'})
    rol = serializers.PrimaryKeyRelatedField(queryset=Roll.objects.all(), required=False, allow_null=True)
    psa = serializers.PrimaryKeyRelatedField(queryset=Psa.objects.all(), required=False, allow_null=True)
    rol_nombre = serializers.SerializerMethodField()
    psa_nombre = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'is_active', 'is_staff', 'last_login',
                  'password', 'rol', 'psa', 'rol_nombre', 'psa_nombre']
        read_only_fields = ['last_login']

    @staticmethod
    def _perfil(usuario):
        return getattr(usuario, 'perfil', None)

    def to_representation(self, usuario):
        datos = super().to_representation(usuario)
        perfil = self._perfil(usuario)
        datos['rol'] = perfil.roll_id if perfil else None
        datos['psa'] = perfil.psa_id if perfil else None
        return datos

    def get_rol_nombre(self, usuario):
        perfil = self._perfil(usuario)
        return perfil.roll.nombre if perfil and perfil.roll else None

    def get_psa_nombre(self, usuario):
        perfil = self._perfil(usuario)
        return perfil.psa.nombre if perfil and perfil.psa else None

    def validate(self, datos):
        if self.instance is None and not datos.get('password'):
            raise serializers.ValidationError({'password': 'La clave es obligatoria al crear el usuario.'})
        peticion = self.context.get('request')
        if self.instance is not None and peticion and self.instance == peticion.user:
            if datos.get('is_active') is False or datos.get('is_staff') is False:
                raise serializers.ValidationError('No puedes desactivarte ni quitarte la administracion a ti mismo.')
        return datos

    @transaction.atomic
    def _guardar(self, usuario, datos):
        perfil_datos = {k: datos.pop(k) for k in ('rol', 'psa') if k in datos}
        clave = datos.pop('password', '')
        for campo, valor in datos.items():
            setattr(usuario, campo, valor)
        if clave:
            usuario.set_password(clave)
        usuario.save()
        if perfil_datos:
            perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
            if 'rol' in perfil_datos:
                perfil.roll = perfil_datos['rol']
            if 'psa' in perfil_datos:
                perfil.psa = perfil_datos['psa']
            perfil.save()
        return usuario

    def create(self, datos):
        return self._guardar(User(), datos)

    def update(self, usuario, datos):
        return self._guardar(usuario, datos)


class UsuarioAdmin(BaseAdmin):
    serializer_class = UsuarioSerializer
    queryset = User.objects.select_related('perfil__roll', 'perfil__psa').order_by('username')
