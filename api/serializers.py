from django.utils import timezone
from rest_framework import serializers
from tarjetas.models import Evento, Destino, Patologia, Psa, Roll, Tarjeta, Historial


class EventosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evento
        fields = '__all__'


class DestinosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destino
        fields = '__all__'


class PatologiasSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patologia
        fields = '__all__'


class PsasSerializer(serializers.ModelSerializer):
    class Meta:
        model = Psa
        fields = '__all__'


class RollSerializer(serializers.ModelSerializer):
    class Meta:
        model = Roll
        fields = ['id', 'codigo', 'nombre']


class HistorialSerializer(serializers.ModelSerializer):
    usuario = serializers.SlugRelatedField(slug_field='username', read_only=True)
    roll = serializers.SlugRelatedField(slug_field='nombre', read_only=True)

    class Meta:
        model = Historial
        fields = ['id', 'hora', 'accion', 'datos', 'observaciones', 'latitud', 'longitud', 'usuario', 'roll']


class TarjetasSerializer(serializers.ModelSerializer):
    gcs = serializers.IntegerField(read_only=True)
    traslada_a_nombre = serializers.CharField(source='traslada_a.lugar', read_only=True, default=None)
    psa_nombre = serializers.CharField(source='psa.nombre', read_only=True, default=None)
    patologia_nombre = serializers.CharField(source='patologia.tipo', read_only=True, default=None)
    ambulancia = serializers.SerializerMethodField()

    class Meta:
        model = Tarjeta
        fields = '__all__'

    def get_ambulancia(self, tarjeta):
        """Ambulancia de la noria que lleva (o va a llevar) a la victima: {id, indicativo, estado}."""
        if not tarjeta.pk:
            return None
        for a in tarjeta.ambulancias.all():
            if a.estado in ('ASIGNADA', 'HACIA_PSA', 'TRASLADANDO'):
                return {'id': a.id, 'indicativo': a.indicativo, 'tipo_recurso': a.tipo_recurso, 'estado': a.estado}
        return None
        read_only_fields = ['hora_ini', 'psa_in', 'psa_out', 'dest_in', 'hora_fin', 'estado_traslado', 'triaje']


def _validar_actuaciones(valor):
    validas = {c for c, _ in Tarjeta.ACTUACIONES}
    desconocidas = [a for a in valor if a not in validas]
    if desconocidas:
        raise serializers.ValidationError(f'Actuaciones no validas: {", ".join(desconocidas)}')
    return valor


class AltaTarjetaSerializer(serializers.ModelSerializer):
    """1er triage (START) en la zona de concentracion de heridos."""

    class Meta:
        model = Tarjeta
        fields = ['id', 'evento', 'num_t', 'triaje_ini', 'paso_start', 'actuaciones', 'sexo', 'edad',
                  'grupo_edad', 'gestante', 'latitud', 'longitud']
        extra_kwargs = {'evento': {'required': True, 'allow_null': False}}
        validators = []  # la unicidad evento + num_t se comprueba en validate() con un mensaje claro

    def validate_actuaciones(self, valor):
        return _validar_actuaciones(valor)

    def validate(self, datos):
        if Tarjeta.objects.filter(evento=datos['evento'], num_t=datos['num_t']).exists():
            raise serializers.ValidationError({'num_t': 'Ya existe una tarjeta con este numero en el evento.'})
        return datos

    def create(self, datos):
        datos['triaje'] = datos['triaje_ini']
        datos['estado_traslado'] = 'EXITUS' if datos['triaje_ini'] == 'NEGRO' else 'TRIADO'
        return super().create(datos)


class RetriajeSerializer(serializers.Serializer):
    triaje = serializers.ChoiceField(choices=Tarjeta.TRIAJE)
    observaciones = serializers.CharField(required=False, allow_blank=True, max_length=150)


class PsaInSerializer(serializers.ModelSerializer):
    """Entrada en el PSA: registro y filiacion."""

    class Meta:
        model = Tarjeta
        fields = ['psa', 'pos_psa', 'triaje', 'filiacion', 'telefono_familia', 'edad', 'sexo', 'grupo_edad', 'patologia']
        extra_kwargs = {'psa': {'required': True, 'allow_null': False}, 'triaje': {'required': False},
                        'sexo': {'required': False}}


class SegundoTriajeSerializer(serializers.ModelSerializer):
    """2o triage en el PSA (medico): prioridades y constantes."""

    class Meta:
        model = Tarjeta
        fields = ['triaje', 'prioridad_tratamiento', 'prioridad_evacuacion', 'fr', 'spo2', 'fc', 'tas', 'tad',
                  'gcs_o', 'gcs_v', 'gcs_m', 'patologia', 'diagnostico', 'tratamiento', 'advertencias']
        extra_kwargs = {
            'triaje': {'required': False},
            'gcs_o': {'min_value': 1, 'max_value': 4},
            'gcs_v': {'min_value': 1, 'max_value': 5},
            'gcs_m': {'min_value': 1, 'max_value': 6},
        }


class EvacuacionSerializer(serializers.ModelSerializer):
    """Asignacion de la evacuacion: hospital de destino, tipo de recurso e indicativo."""

    class Meta:
        model = Tarjeta
        fields = ['traslada_a', 'traslada_por', 'tipo_recurso', 'filiacion', 'triaje', 'prioridad_evacuacion']
        extra_kwargs = {
            'traslada_a': {'required': True, 'allow_null': False},
            'traslada_por': {'required': True, 'allow_blank': False},
            'tipo_recurso': {'required': True, 'allow_blank': False},
            'triaje': {'required': False},
        }


class SolicitudTrasladoSerializer(serializers.ModelSerializer):
    """Mando Asistencial: pide el traslado indicando el tipo de recurso que necesita la victima."""

    class Meta:
        model = Tarjeta
        fields = ['tipo_recurso']
        extra_kwargs = {'tipo_recurso': {'required': True, 'allow_blank': False}}


class HospitalSerializer(serializers.ModelSerializer):
    """CCU: hospital de destino."""

    class Meta:
        model = Tarjeta
        fields = ['traslada_a']
        extra_kwargs = {'traslada_a': {'required': True, 'allow_null': False}}


class SalidaSerializer(serializers.ModelSerializer):
    """Salida hacia el hospital: se puede corregir el recurso si cambio a ultima hora."""

    class Meta:
        model = Tarjeta
        fields = ['traslada_por', 'tipo_recurso']
        extra_kwargs = {'traslada_por': {'allow_blank': False}, 'tipo_recurso': {'allow_blank': False}}
