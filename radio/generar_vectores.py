"""Regenera radio/vectores_codec.json a partir de los mensajes de ejemplo.

Solo hace falta al anadir un tipo o un caso nuevo. Si cambia el hex de un vector
existente, el formato ha dejado de ser compatible: sube VERSION en lugar de eso.

    python -m radio.generar_vectores
"""
import json
import os

from .codec import codificar, decodificar

TS = 1765620000  # 13-12-2025 10:00:00 UTC

EJEMPLOS = [
    ('alta completa', {'tipo': 'ALTA', 'evento': 7, 'seq': 12, 'ts': TS, 'ref': 'TASSICA-2-0153', 'color': 'ROJO',
                       'sexo': 'MUJER', 'grupo_edad': 'ADULTO', 'edad': 34, 'paso_start': 4,
                       'actuaciones': ['CONTROL_HEMORRAGIAS', 'ANALGESIA'], 'pos': [-120, 85]}),
    ('alta minima sin posicion', {'tipo': 'ALTA', 'evento': 1, 'seq': 1, 'ts': TS, 'ref': '15', 'color': 'VERDE'}),
    ('alta azul anciano edad saturada', {'tipo': 'ALTA', 'evento': 65535, 'seq': 65535, 'ts': 4294967295,
                                         'ref': 'T-1', 'color': 'AZUL', 'sexo': 'HOMBRE', 'grupo_edad': 'ANCIANO',
                                         'edad': 300, 'paso_start': 7, 'actuaciones': list(
                                             ['CONTROL_HEMORRAGIAS', 'APERTURA_VIA_AEREA', 'INSUFLACIONES_NINO',
                                              'GUEDEL', 'ANALGESIA']), 'pos': [32766, -32766]}),
    ('retriaje', {'tipo': 'RETRIAJE', 'evento': 7, 'seq': 13, 'ts': TS + 60, 'ref': 'TASSICA-2-0153',
                  'color': 'AMARILLO', 'pos': [0, 0]}),
    ('estado en PSA', {'tipo': 'ESTADO', 'evento': 7, 'seq': 14, 'ts': TS + 600, 'ref': 'TASSICA-2-0153',
                       'estado': 'EN_PSA', 'psa': 2}),
    ('estado exitus sin PSA', {'tipo': 'ESTADO', 'evento': 7, 'seq': 15, 'ts': TS + 700, 'ref': 'TASSICA-2-0099',
                               'estado': 'EXITUS'}),
    ('solicitud de traslado', {'tipo': 'SOLICITUD_TRASLADO', 'evento': 7, 'seq': 16, 'ts': TS + 900,
                               'ref': 'TASSICA-2-0153', 'prioridad_evacuacion': 'T1', 'recurso': 'SVA'}),
    ('segundo triaje minimo', {'tipo': 'SEGUNDO_TRIAJE_MIN', 'evento': 7, 'seq': 17, 'ts': TS + 950,
                               'ref': 'TASSICA-2-0153', 'prioridad_tratamiento': 'P1', 'prioridad_evacuacion': 'T1',
                               'gcs': 13, 'spo2': 91, 'fc': 118}),
    ('ack de la app', {'tipo': 'ACK_APP', 'evento': 7, 'seq': 18, 'ts': TS + 1000, 'seqs': [3, 4, 300]}),
    ('hola', {'tipo': 'HOLA', 'evento': 7, 'seq': 19, 'ts': TS, 'funcion': 'MANDO_TRIAGE', 'usuario': 42,
              'bateria': 87}),
    ('hola sin funcion ni bateria', {'tipo': 'HOLA', 'evento': 7, 'seq': 20, 'ts': TS}),
    ('ack del servidor', {'tipo': 'ACK_SERV', 'evento': 7, 'seq': 5, 'ts': TS + 2,
                          'resultados': [{'seq': 12, 'resultado': 'APLICADA', 'motivo': 0},
                                         {'seq': 13, 'resultado': 'DUPLICADA', 'motivo': 0},
                                         {'seq': 14, 'resultado': 'RECHAZADA', 'motivo': 3}]}),
    ('hospital asignado', {'tipo': 'HOSPITAL_ASIGNADO', 'evento': 7, 'seq': 6, 'ts': TS + 1200,
                           'ref': 'TASSICA-2-0153', 'hospital': 4, 'prioridad_evacuacion': 'T1'}),
    ('ambulancia asignada', {'tipo': 'AMBULANCIA_ASIGNADA', 'evento': 7, 'seq': 7, 'ts': TS + 1300,
                             'ref': 'TASSICA-2-0153', 'ambulancia': 11, 'recurso': 'SVA'}),
    ('alarma a varias funciones', {'tipo': 'ALARMA', 'evento': 7, 'seq': 8, 'ts': TS + 1400,
                           'funciones': ['RESPONSABLE_EVACUACION', 'RESPONSABLE_NORIA'], 'codigo': 2,
                           'texto': 'Ambulancia SVA-3 al PSA, salida inmediata'}),
    ('alarma texto largo recortado', {'tipo': 'ALARMA', 'evento': 7, 'seq': 9, 'ts': TS,
                                      'funciones': ['JEFE_DISPOSITIVO'], 'codigo': 1,
                                      'texto': 'Atención: evacuación del área asistencial en curso ñññ'}),
    ('resumen', {'tipo': 'RESUMEN', 'evento': 7, 'seq': 10, 'ts': TS + 1500,
                 'colores': {'VERDE': 21, 'AMARILLO': 9, 'ROJO': 6, 'AZUL': 1, 'NEGRO': 3},
                 'estados': {'EN_PSA': 12, 'PENDIENTE_EVACUACION': 4, 'EVACUADO': 7, 'ALTA_IN_SITU': 300,
                             'EXITUS': 3}}),
    ('version de catalogo', {'tipo': 'CATALOGO_VER', 'evento': 7, 'seq': 11, 'ts': TS, 'version': 3}),
]

INVALIDOS = [
    ('vacio', ''),
    ('cabecera incompleta', '2100070001'),
    ('version 2', '410007000c693d3920'),
    ('tipo desconocido', '3f0007000c693d3920'),
    ('alta cortada', '210007000c693d39200e5441'),
    ('bytes sobrantes', '3500070000693d3920' '03' 'ff'),
    ('color desconocido', '220007000d693d395c' '0154' '07' '00000000'),
    ('ref vacia', '220007000d693d395c' '00' '01' '00000000'),
]


def main():
    vectores = {'validos': [], 'invalidos': [{'nombre': n, 'hex': h} for n, h in INVALIDOS]}
    for nombre, m in EJEMPLOS:
        datos = codificar(m)
        vectores['validos'].append({'nombre': nombre, 'mensaje': m, 'hex': datos.hex(),
                                    'decodificado': decodificar(datos)})
    ruta = os.path.join(os.path.dirname(__file__), 'vectores_codec.json')
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(vectores, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'{len(vectores["validos"])} vectores validos y {len(INVALIDOS)} invalidos en {ruta}')


if __name__ == '__main__':
    main()
