"""Pruebas del formato de radio. Ejecutar: python -m unittest radio.tests  (o manage.py test radio)."""
import json
import os
import unittest

from .codec import (MAX_CARGA, ErrorCodec, clave_idempotencia, codificar, decodificar, metros_a_posicion,
                    posicion_a_metros)

with open(os.path.join(os.path.dirname(__file__), 'vectores_codec.json'), encoding='utf-8') as f:
    VECTORES = json.load(f)


class VectoresComunes(unittest.TestCase):
    """Los mismos vectores se comprueban en ortack_imv/src/radio/codec.test.js."""

    def test_codifica_igual_que_el_vector(self):
        for v in VECTORES['validos']:
            with self.subTest(v['nombre']):
                self.assertEqual(codificar(v['mensaje']).hex(), v['hex'])

    def test_decodifica_igual_que_el_vector(self):
        for v in VECTORES['validos']:
            with self.subTest(v['nombre']):
                self.assertEqual(decodificar(bytes.fromhex(v['hex'])), v['decodificado'])

    def test_ida_y_vuelta(self):
        for v in VECTORES['validos']:
            with self.subTest(v['nombre']):
                self.assertEqual(codificar(v['decodificado']).hex(), v['hex'])

    def test_invalidos_dan_error(self):
        for v in VECTORES['invalidos']:
            with self.subTest(v['nombre']), self.assertRaises(ErrorCodec):
                decodificar(bytes.fromhex(v['hex']))


class Tamanos(unittest.TestCase):
    def test_alta_cabe_en_31_bytes(self):
        alta = next(v for v in VECTORES['validos'] if v['nombre'] == 'alta completa')
        self.assertEqual(len(bytes.fromhex(alta['hex'])), 31)

    def test_ningun_mensaje_supera_64_bytes(self):
        for v in VECTORES['validos']:
            self.assertLessEqual(len(bytes.fromhex(v['hex'])), 64, v['nombre'])

    def test_ack_demasiado_largo_se_rechaza(self):
        with self.assertRaises(ErrorCodec):
            codificar({'tipo': 'ACK_APP', 'evento': 1, 'seq': 1, 'ts': 0, 'seqs': list(range(MAX_CARGA))})


class Validacion(unittest.TestCase):
    BASE = {'evento': 1, 'seq': 1, 'ts': 0}

    def alta(self, **kw):
        return codificar({'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', **self.BASE, **kw})

    def test_errores_al_codificar(self):
        casos = [
            {'tipo': 'NADA', **self.BASE},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'MORADO', **self.BASE},
            {'tipo': 'ALTA', 'ref': '', 'color': 'VERDE', **self.BASE},
            {'tipo': 'ALTA', 'ref': 'Ñ-1', 'color': 'VERDE', **self.BASE},
            {'tipo': 'ALTA', 'ref': 'X' * 33, 'color': 'VERDE', **self.BASE},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', 'evento': 70000, 'seq': 1, 'ts': 0},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', 'pos': [40000, 0], **self.BASE},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', 'paso_start': 8, **self.BASE},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', 'actuaciones': ['BAILAR'], **self.BASE},
            {'tipo': 'ESTADO', 'ref': '1', 'estado': 'PERDIDO', **self.BASE},
            {'tipo': 'ALTA', 'ref': '1', 'color': 'VERDE', 'evento': True, 'seq': 1, 'ts': 0},
        ]
        for m in casos:
            with self.subTest(m), self.assertRaises(ErrorCodec):
                codificar(m)

    def test_texto_de_alarma_no_corta_un_caracter_por_la_mitad(self):
        m = decodificar(codificar({'tipo': 'ALARMA', 'texto': 'ñ' * 30, **self.BASE}))
        self.assertEqual(m['texto'], 'ñ' * 20)

    def test_clave_idempotencia(self):
        m = decodificar(self.alta())
        self.assertEqual(clave_idempotencia(805725393, m), '805725393:1:1')


class Posicion(unittest.TestCase):
    def test_ida_y_vuelta_con_error_de_menos_de_un_metro(self):
        lat0, lon0 = 40.4168, -3.7038
        dx, dy = posicion_a_metros(40.4180, -3.7010, lat0, lon0)
        lat, lon = metros_a_posicion(dx, dy, lat0, lon0)
        dx2, dy2 = posicion_a_metros(lat, lon, lat0, lon0)
        self.assertEqual((dx, dy), (dx2, dy2))
        self.assertAlmostEqual(dy, 133, delta=1)
        self.assertAlmostEqual(dx, 237, delta=1)

    def test_lejos_se_recorta(self):
        self.assertEqual(posicion_a_metros(41.5, -3.7038, 40.4168, -3.7038)[1], 32766)


if __name__ == '__main__':
    unittest.main()
