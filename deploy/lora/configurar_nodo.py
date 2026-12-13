"""Configura un nodo Meshtastic para la red de radio de IMV_T (fase F0).

Uso (con el nodo conectado por USB al PC):
    python deploy/lora/configurar_nodo.py --nombre "IMV T114 1" --corto T1
    python deploy/lora/configurar_nodo.py --nombre "IMV Mando" --corto MAND --mando

Aplica la configuracion comun del plan (docs/PLAN_LORA_MESHTASTIC.md, apartado 6.5):
region EU_868, preset MEDIUM_FAST, 3 saltos, canal privado "IMV" con clave AES-256,
sin uplink/downlink MQTT y sin compartir la posicion del nodo en el canal.

La clave del canal se genera la primera vez en deploy/lora/secreto/canal_imv.psk
(esa carpeta no se sube a git). Todos los nodos deben llevar la MISMA clave.
"""
import argparse
import base64
import csv
import datetime
import os
import re
import secrets
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHERO_CLAVE = os.path.join(AQUI, 'secreto', 'canal_imv.psk')
CARPETA_NODOS = os.path.join(AQUI, 'nodos')
REGISTRO = os.path.join(AQUI, 'nodos.csv')

REGION = 'EU_868'
PRESET = 'MEDIUM_FAST'
SALTOS = 3
CANAL = 'IMV'


def clave_canal():
    if not os.path.exists(FICHERO_CLAVE):
        os.makedirs(os.path.dirname(FICHERO_CLAVE), exist_ok=True)
        with open(FICHERO_CLAVE, 'w') as f:
            f.write(base64.b64encode(secrets.token_bytes(32)).decode())
        print(f'Clave nueva del canal guardada en {FICHERO_CLAVE} (no la subas a git).')
    with open(FICHERO_CLAVE) as f:
        return f.read().strip()


def meshtastic(puerto, *args, intentos=3, espera=12):
    """Ejecuta la CLI de meshtastic y devuelve su salida; reintenta si el nodo se esta reiniciando."""
    cmd = [sys.executable, '-m', 'meshtastic']
    if puerto:
        cmd += ['--port', puerto]
    cmd += list(args)
    for intento in range(1, intentos + 1):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        salida = (r.stdout or '') + (r.stderr or '')
        if r.returncode == 0 and not any(x in salida for x in ('Traceback', 'Aborting', 'does not have an attribute')):
            return salida
        print(f'  Intento {intento} fallido: {salida.strip().splitlines()[-1] if salida.strip() else r.returncode}')
        time.sleep(espera)
    raise SystemExit('No se pudo hablar con el nodo. Comprueba el cable USB y que no este abierto en otra app.')


def esperar_reinicio(segundos=15):
    print(f'  Esperando {segundos} s a que el nodo se reinicie...')
    time.sleep(segundos)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--nombre', required=True, help='nombre largo, p. ej. "IMV T114 1"')
    p.add_argument('--corto', required=True, help='nombre corto de hasta 4 letras, p. ej. T1')
    p.add_argument('--puerto', help='puerto serie (COM5, /dev/ttyACM0); si se omite, se detecta')
    p.add_argument('--mando', action='store_true', help='nodo del puesto de mando (RAK4631): Bluetooth apagado')
    p.add_argument('--rol', default='CLIENT', help='rol Meshtastic (CLIENT por defecto; ROUTER si va alto y fijo)')
    a = p.parse_args()

    psk = clave_canal()

    print('1/5 Leyendo el nodo...')
    info = meshtastic(a.puerto, '--info')
    num = re.search(r'"myNodeNum":\s*(\d+)', info)
    fw = re.search(r'"firmwareVersion":\s*"([^"]+)"', info)
    hw = re.search(r'"hwModel":\s*"([^"]+)"', info)
    num = int(num.group(1)) if num else None
    fw = fw.group(1) if fw else '?'
    hw = hw.group(1) if hw else '?'
    print(f'  Nodo {num} (!{num:08x}) · {hw} · firmware {fw}' if num else '  No se pudo leer el numero de nodo')
    if not fw.startswith('2.7'):
        print('  AVISO: el plan fija firmware 2.7.x estable en los 4 nodos.')

    print('2/5 Radio: region, preset, saltos, rol, sin MQTT...')
    ajustes = [
        f'lora.region={REGION}', f'lora.modem_preset={PRESET}', f'lora.hop_limit={SALTOS}',
        'lora.tx_enabled=true', f'device.role={a.rol}', 'mqtt.enabled=false',
    ]
    if a.mando:
        ajustes.append('bluetooth.enabled=false')
    args = []
    for x in ajustes:
        clave, valor = x.split('=', 1)
        args += ['--set', clave, valor]
    meshtastic(a.puerto, *args)
    esperar_reinicio()

    print('3/5 Nombre del nodo...')
    meshtastic(a.puerto, '--set-owner', a.nombre, '--set-owner-short', a.corto[:4])
    esperar_reinicio(8)

    print(f'4/5 Canal privado "{CANAL}" con clave propia...')
    meshtastic(a.puerto, '--ch-index', '0', '--ch-set', 'name', CANAL, '--ch-set', 'psk', f'base64:{psk}',
               '--ch-set', 'uplink_enabled', 'false', '--ch-set', 'downlink_enabled', 'false',
               '--ch-set', 'module_settings.position_precision', '0')
    esperar_reinicio(8)

    print('5/5 Guardando la configuracion (sin la clave)...')
    os.makedirs(CARPETA_NODOS, exist_ok=True)
    export = meshtastic(a.puerto, '--export-config')
    export = '\n'.join(l for l in export.splitlines()
                       if not re.search(r'psk|channel_?url|private_?key|admin_?key', l, re.I))
    with open(os.path.join(CARPETA_NODOS, f'{a.corto}.yaml'), 'w', encoding='utf-8') as f:
        f.write(export + '\n')
    nuevo = not os.path.exists(REGISTRO)
    with open(REGISTRO, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(['corto', 'nombre', 'nodo_num', 'nodo_id', 'hardware', 'firmware', 'rol', 'configurado'])
        w.writerow([a.corto, a.nombre, num or '', f'!{num:08x}' if num else '', hw, fw,
                    'MANDO' if a.mando else a.rol, datetime.datetime.now().isoformat(timespec='seconds')])
    print(f'Listo: {a.nombre}. Desconecta el nodo y conecta el siguiente.')


if __name__ == '__main__':
    main()
