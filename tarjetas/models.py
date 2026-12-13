from django.conf import settings
from django.db import models
from django.utils import timezone
#from mirage import fields
import datetime
from django.utils.timezone import now
from .cambiar_nombre import cambiar_nombre_imagen

class Evento(models.Model):
    # Niveles de activacion del procedimiento IMV del SUMMA 112 (Anexo 3)
    NIVEL = (
        (0, 'Nivel 0 (hasta 10 victimas)'),
        (1, 'Nivel 1 (10 - 100 victimas)'),
        (2, 'Nivel 2 (100 - 500 victimas, multiples focos o NBQ)'),
        (3, 'Nivel 3 (mas de 500 victimas)'),
    )
    nombre = models.CharField(max_length=100, blank=False, null=False)
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    fecha = models.DateField(blank=True, null=True)
    lugar = models.CharField(max_length=100, blank=True, null=True)
    latitud = models.FloatField(blank=False, null=False)
    longitud = models.FloatField(blank=False, null=False)
    codigo = models.CharField(max_length=10, blank=False, null=False)
    nivel = models.PositiveSmallIntegerField(choices=NIVEL, default=1)
    activo = models.BooleanField(default=True)
    hora_declaracion = models.DateTimeField(blank=True, null=True)
    hora_conclusion = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        # Solo puede haber un evento activo: al activar uno se desactivan los demas
        super().save(*args, **kwargs)
        if self.activo:
            Evento.objects.filter(activo=True).exclude(pk=self.pk).update(activo=False)

    @classmethod
    def activo_actual(cls):
        return cls.objects.filter(activo=True).order_by('-id').first()

class Psa(models.Model):
    nombre = models.CharField(max_length=100, blank=False, null=False)
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    lugar = models.CharField(max_length=100, blank=True, null=True)
    latitud = models.FloatField(blank=False, null=False)
    longitud = models.FloatField(blank=False, null=False)
    codigo = models.CharField(max_length=10, blank=False, null=False)
    evento = models.ForeignKey(Evento, models.DO_NOTHING, db_column='evento', blank=True, null=True)
    activo = models.BooleanField(default=True)
    camas = models.PositiveIntegerField(blank=True, null=True)

    def __str__(self):
        return self.nombre

class Patologia(models.Model):
    tipo = models.CharField(max_length=100)

    def __str__(self):
        return self.tipo
    
class Destino(models.Model):
    lugar = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    latitud = models.FloatField(blank=True, null=True)
    longitud = models.FloatField(blank=True, null=True)
    camas = models.PositiveIntegerField(blank=True, null=True)
    camas_uvi = models.PositiveIntegerField('camas UVI', blank=True, null=True)

    def __str__(self):
        return self.lugar

class Tarjeta(models.Model):
    # Categorias de la tarjeta de triaje (Tassica / SUMMA 112)
    TRIAJE = (
        ('VERDE', 'VERDE - Prioridad III'),
        ('AMARILLO', 'AMARILLO - Prioridad II'),
        ('ROJO', 'ROJO - Prioridad I'),
        ('AZUL', 'AZUL - Prioridad 0'),
        ('NEGRO', 'NEGRO - Exitus'),
    )
    # Recorrido de la victima segun el procedimiento IMV
    ESTADO = (
        ('TRIADO', 'Triado (zona de concentracion de heridos)'),
        ('EN_PSA', 'En el PSA'),
        ('PENDIENTE_EVACUACION', 'Pendiente de evacuacion'),
        ('EVACUADO', 'Evacuado (salida hacia hospital)'),
        ('EN_HOSPITAL', 'Llegada al hospital'),
        ('ALTA_IN_SITU', 'Alta in situ (resuelto en el lugar)'),
        ('EXITUS', 'Exitus'),
    )
    ESTADOS_FINALES = ('EVACUADO', 'EN_HOSPITAL', 'ALTA_IN_SITU', 'EXITUS')
    SEXO = (
        ('HOMBRE', 'HOMBRE'),
        ('MUJER','MUJER'),
        ('NSNC', 'NS/NC'),
    )
    GRUPO_EDAD = (
        ('BEBE', 'Bebe'),
        ('NINO', 'Nino'),
        ('ADULTO', 'Adulto'),
        ('ANCIANO', 'Anciano'),
    )
    # Pasos del 1er triage START tal y como aparecen en la tarjeta
    PASO_START = (
        (1, '1. El paciente puede caminar'),
        (2, '2. No respira tras abrir via aerea'),
        (3, '3. Lesiones incompatibles con la supervivencia'),
        (4, '4. Frecuencia respiratoria > 30 rpm (< 15 o > 45 en ninos)'),
        (5, '5. Ausencia de pulso radial o relleno capilar > 2 s'),
        (6, '6. No obedece ordenes simples (alteracion de consciencia)'),
        (7, '7. Otra situacion con imposibilidad para caminar'),
    )
    # Actuaciones inmediatas (gestos salvadores) del 1er triage
    ACTUACIONES = (
        ('CONTROL_HEMORRAGIAS', 'Control de hemorragias externas'),
        ('APERTURA_VIA_AEREA', 'Apertura de via aerea'),
        ('INSUFLACIONES_NINO', 'Si nino: 5 insuflaciones y reevaluar'),
        ('GUEDEL', 'Guedel si paciente inconsciente'),
        ('ANALGESIA', 'Valorar analgesia compasiva'),
    )
    PRIORIDAD_TRATAMIENTO = (
        ('P1', 'P1'),
        ('P2', 'P2'),
        ('P3', 'P3'),
    )
    PRIORIDAD_EVACUACION = (
        ('T1', 'T1 - Traslado inmediato'),
        ('T2', 'T2 - Diferido'),
        ('T3', 'T3 - Demorable'),
        ('EXPECTANTE', 'Expectante'),
    )
    TIPO_RECURSO = (
        ('SVA', 'Soporte vital avanzado (UVI / VIR)'),
        ('SVB', 'Soporte vital basico'),
        ('HELICOPTERO', 'Helicoptero sanitario'),
        ('OTRO', 'Otro medio'),
    )

    num_t = models.CharField('Numero de tarjeta', max_length=100, blank=False)
    evento = models.ForeignKey(Evento, models.DO_NOTHING, db_column='evento', blank=True, null=True)

    # Datos de la victima
    edad = models.IntegerField(blank=True, null=True)
    grupo_edad = models.CharField(max_length=10, choices=GRUPO_EDAD, blank=True)
    gestante = models.BooleanField(default=False)
    sexo = models.CharField(max_length=32,choices=SEXO)
    #filiacion = fields.EncryptedCharField(max_length=200, blank=True)
    filiacion = models.CharField(max_length=200, blank=True)
    telefono_familia = models.CharField(max_length=30, blank=True)

    # 1er triage (START)
    triaje_ini = models.CharField(max_length=10,choices=TRIAJE)
    paso_start = models.PositiveSmallIntegerField(choices=PASO_START, blank=True, null=True)
    actuaciones = models.JSONField(default=list, blank=True)
    latitud = models.FloatField(blank=True, null=True)  # ultima posicion conocida de la victima
    longitud = models.FloatField(blank=True, null=True)

    # Triaje actual (cambia con cada re-triaje)
    triaje = models.CharField(max_length=10,choices=TRIAJE)
    estado_traslado = models.CharField(max_length=32, choices=ESTADO, default='TRIADO')
    # Fase del traslado mientras la victima sigue en el PSA: Mando Asistencial solicita, CCU asigna hospital,
    # Responsable de Evacuacion asigna ambulancia de la noria, Responsable de Noria la envia al PSA
    FASE_EVACUACION = (
        ('SOLICITADO', 'Traslado solicitado'),
        ('HOSPITAL_ASIGNADO', 'Hospital asignado'),
        ('AMBULANCIA_ASIGNADA', 'Ambulancia asignada'),
        ('AMBULANCIA_EN_CAMINO', 'Ambulancia en camino al PSA'),
    )
    fase_evacuacion = models.CharField(max_length=24, choices=FASE_EVACUACION, blank=True)
    # Ambulancia que la lleva (una ambulancia puede llevar varios pacientes en el mismo viaje)
    ambulancia = models.ForeignKey('Ambulancia', models.SET_NULL, blank=True, null=True, related_name='pacientes')

    # PSA y 2o triage
    psa = models.ForeignKey(Psa, models.DO_NOTHING, db_column='psa', blank=True, null=True)
    pos_psa = models.CharField(max_length=100, blank=True)
    patologia = models.ForeignKey(Patologia, models.DO_NOTHING, db_column='patologia', blank=True, null=True)
    prioridad_tratamiento = models.CharField(max_length=2, choices=PRIORIDAD_TRATAMIENTO, blank=True)
    prioridad_evacuacion = models.CharField(max_length=10, choices=PRIORIDAD_EVACUACION, blank=True)
    fr = models.PositiveSmallIntegerField('Frecuencia respiratoria', blank=True, null=True)
    spo2 = models.PositiveSmallIntegerField('SpO2', blank=True, null=True)
    fc = models.PositiveSmallIntegerField('Frecuencia cardiaca', blank=True, null=True)
    tas = models.PositiveSmallIntegerField('TA sistolica', blank=True, null=True)
    tad = models.PositiveSmallIntegerField('TA diastolica', blank=True, null=True)
    gcs_o = models.PositiveSmallIntegerField('Glasgow ocular', blank=True, null=True)
    gcs_v = models.PositiveSmallIntegerField('Glasgow verbal', blank=True, null=True)
    gcs_m = models.PositiveSmallIntegerField('Glasgow motor', blank=True, null=True)
    diagnostico = models.CharField(max_length=500, blank=True)
    tratamiento = models.CharField(max_length=500, blank=True)
    advertencias = models.CharField(max_length=500, blank=True)

    # Evacuacion
    traslada_a = models.ForeignKey(Destino, models.DO_NOTHING, db_column='destino', blank=True, null=True)
    traslada_por = models.CharField('Indicativo del recurso', max_length=50, blank=True)
    tipo_recurso = models.CharField(max_length=12, choices=TIPO_RECURSO, blank=True)

    # Tiempos
    hora_ini = models.DateTimeField(auto_now_add=True)
    psa_in = models.DateTimeField(blank=True, null=True)
    psa_out = models.DateTimeField(blank=True, null=True)
    dest_in = models.DateTimeField(blank=True, null=True)
    hora_fin = models.DateTimeField(blank=True, null=True)

    imagen_file_front = models.FileField(upload_to=cambiar_nombre_imagen,blank=True, null=True)
    imagen_file_back = models.FileField(upload_to=cambiar_nombre_imagen,blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['evento', 'num_t'], name='tarjeta_unica_por_evento'),
        ]

    @property
    def gcs(self):
        if None in (self.gcs_o, self.gcs_v, self.gcs_m):
            return None
        return self.gcs_o + self.gcs_v + self.gcs_m

    def __str__(self):
        return self.num_t
    
class Roll(models.Model):
    # Roles de las tarjetas de funcion del procedimiento IMV
    codigo = models.CharField(max_length=30, blank=True)
    nombre = models.CharField(max_length=100, blank=False)
    
    def __str__(self):
        return self.nombre


class PerfilUsuario(models.Model):
    # Funcion (tarjeta de funcion del IMV) que tiene asignada cada usuario
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name='perfil')
    roll = models.ForeignKey(Roll, models.SET_NULL, blank=True, null=True, verbose_name='funcion')
    # PSA en el que trabaja (p. ej. el Mando Medico del Area Asistencial solo ve las victimas de su PSA)
    psa = models.ForeignKey(Psa, models.SET_NULL, blank=True, null=True, verbose_name='PSA')

    class Meta:
        verbose_name = 'perfil de usuario'
        verbose_name_plural = 'perfiles de usuario'

    def __str__(self):
        return f'{self.usuario} - {self.roll or "sin funcion"}'


class Historial(models.Model):
    ACCION = (
        ('ALTA', 'Alta de tarjeta (1er triage)'),
        ('RETRIAJE', 'Re-triaje'),
        ('PSA_IN', 'Entrada en PSA'),
        ('SEGUNDO_TRIAJE', '2o triage'),
        ('ASIGNAR_EVACUACION', 'Evacuacion asignada'),
        ('SOLICITAR_TRASLADO', 'Traslado solicitado'),
        ('ASIGNAR_HOSPITAL', 'Hospital asignado'),
        ('ASIGNAR_AMBULANCIA', 'Ambulancia asignada'),
        ('AMBULANCIA_A_PSA', 'Ambulancia hacia el PSA'),
        ('PSA_OUT', 'Salida hacia el hospital'),
        ('LLEGADA_HOSPITAL', 'Llegada al hospital'),
        ('ALTA_IN_SITU', 'Alta in situ'),
        ('EXITUS', 'Exitus'),
        ('EDICION', 'Edicion de datos'),
    )
    latitud = models.FloatField(blank=True, null=True)
    longitud = models.FloatField(blank=True, null=True)
    hora = models.DateTimeField(auto_now_add=True)
    observaciones = models.CharField(max_length=150, blank=True)
    accion = models.CharField(max_length=20, choices=ACCION, blank=True)
    datos = models.JSONField(default=dict, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, blank=True, null=True)
    roll = models.ForeignKey(Roll, models.DO_NOTHING, db_column='roll', blank=True, null=True)
    tarjeta = models.ForeignKey(Tarjeta, models.DO_NOTHING, db_column='tarjeta', blank=False, null=False)
    CANAL = (('HTTP', 'Internet'), ('LORA', 'Radio LoRa'))
    canal = models.CharField(max_length=5, choices=CANAL, default='HTTP')
    nodo = models.BigIntegerField('Nodo de radio', blank=True, null=True)

    class Meta:
        ordering = ['hora']

    def __str__(self):
        return f'{self.tarjeta.num_t} {self.accion} {self.hora:%H:%M:%S}'


class Ambulancia(models.Model):
    """Recurso que llega a la noria de ambulancias. Solo las que estan en la noria se pueden asignar."""
    ESTADO = (
        ('EN_NORIA', 'En noria'),
        ('ASIGNADA', 'Asignada (avisar)'),
        ('HACIA_PSA', 'Hacia el PSA'),
        ('TRASLADANDO', 'Trasladando al hospital'),
    )
    evento = models.ForeignKey(Evento, models.CASCADE, related_name='ambulancias')
    indicativo = models.CharField(max_length=50)
    tipo_recurso = models.CharField(max_length=12, choices=Tarjeta.TIPO_RECURSO)
    estado = models.CharField(max_length=12, choices=ESTADO, default='EN_NORIA')
    plazas = models.PositiveSmallIntegerField(default=1)  # pacientes que puede llevar en un viaje
    viajes = models.PositiveSmallIntegerField(default=0)  # viajes al hospital hechos en el evento
    hora_llegada_noria = models.DateTimeField(default=timezone.now)
    hora_asignada = models.DateTimeField(blank=True, null=True)
    hora_hacia_psa = models.DateTimeField(blank=True, null=True)
    hora_salida = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['hora_llegada_noria']
        constraints = [models.UniqueConstraint(fields=['evento', 'indicativo'], name='ambulancia_unica_por_evento')]

    PLAZAS_POR_TIPO = {'SVB': 2}

    def __str__(self):
        return f'{self.indicativo} ({self.tipo_recurso})'

    def a_bordo(self):
        """Pacientes de este viaje que aun no han salido del PSA."""
        return self.pacientes.filter(estado_traslado='PENDIENTE_EVACUACION')


def mover_victima(tarjeta, lugar):
    """La victima pasa a la posicion del PSA u hospital. Devuelve el movimiento (para el historial)
    o None si el lugar no tiene coordenadas, en cuyo caso no se toca la posicion."""
    if lugar is None or lugar.latitud is None or lugar.longitud is None:
        return None
    movimiento = {'de': [tarjeta.latitud, tarjeta.longitud], 'a': [lugar.latitud, lugar.longitud]}
    tarjeta.latitud, tarjeta.longitud = lugar.latitud, lugar.longitud
    return movimiento


# --- Radio LoRa / Meshtastic (docs/PLAN_LORA_MESHTASTIC.md) ---------------------------------------

class NodoRadio(models.Model):
    """Nodo Meshtastic de la red del IMV y el usuario que lo lleva."""
    num = models.BigIntegerField('Numero de nodo', unique=True)
    nombre_corto = models.CharField(max_length=8, blank=True)
    nombre = models.CharField(max_length=40, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, blank=True, null=True,
                                related_name='nodos_radio')
    roll = models.ForeignKey(Roll, models.SET_NULL, blank=True, null=True, verbose_name='funcion')
    es_mando = models.BooleanField('Nodo del puesto de mando', default=False)
    visto = models.DateTimeField(blank=True, null=True)
    bateria = models.PositiveSmallIntegerField(blank=True, null=True)
    snr = models.FloatField(blank=True, null=True)
    rssi = models.IntegerField(blank=True, null=True)

    class Meta:
        verbose_name = 'nodo de radio'
        verbose_name_plural = 'nodos de radio'
        ordering = ['nombre_corto', 'num']

    @property
    def id_meshtastic(self):
        return f'!{self.num:08x}'

    def __str__(self):
        return f'{self.nombre_corto or self.id_meshtastic}'


class OperacionRecibida(models.Model):
    """Operacion ya procesada, para no aplicarla dos veces (reintentos de radio o de la cola HTTP).
    clave = 'lora:<nodo>:<evento>:<seq>' o 'uuid:<id_cliente>'."""
    clave = models.CharField(max_length=80, unique=True)
    canal = models.CharField(max_length=5, choices=Historial.CANAL)
    tipo = models.CharField(max_length=30)
    tarjeta = models.ForeignKey(Tarjeta, models.SET_NULL, blank=True, null=True)
    resultado = models.CharField(max_length=12)  # APLICADA / RECHAZADA
    motivo = models.PositiveSmallIntegerField(default=0)
    nodo = models.BigIntegerField(blank=True, null=True)
    hora = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.clave} {self.resultado}'


class MensajeRadioSaliente(models.Model):
    """Bandeja de salida: mensajes del puesto de mando que el puente LoRa envia a los moviles."""
    ESTADO = (
        ('PENDIENTE', 'Pendiente'),
        ('ENVIADO', 'Enviado'),
        ('CONFIRMADO', 'Confirmado por el movil'),
        ('FALLIDO', 'Sin confirmar tras los reintentos'),
    )
    evento = models.ForeignKey(Evento, models.CASCADE, related_name='mensajes_radio')
    tipo = models.CharField(max_length=24)
    destino = models.BigIntegerField(blank=True, null=True)  # numero de nodo; vacio = difusion en el canal
    seq = models.PositiveIntegerField(default=0)
    carga = models.BinaryField(default=bytes)
    prioridad = models.PositiveSmallIntegerField(default=5)  # 0 = la mas urgente
    quiere_ack = models.BooleanField(default=True)
    estado = models.CharField(max_length=12, choices=ESTADO, default='PENDIENTE')
    intentos = models.PositiveSmallIntegerField(default=0)
    max_intentos = models.PositiveSmallIntegerField(default=3)
    tarjeta = models.ForeignKey(Tarjeta, models.SET_NULL, blank=True, null=True)
    creado = models.DateTimeField(auto_now_add=True)
    enviado = models.DateTimeField(blank=True, null=True)
    confirmado = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['prioridad', 'id']

    def __str__(self):
        return f'{self.tipo} #{self.seq} {self.estado}'
