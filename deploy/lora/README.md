# Radio LoRa Meshtastic · Fase F0 (preparación de los nodos)

Plan completo: `docs/PLAN_LORA_MESHTASTIC.md`.

## Nodos

| Corto | Nombre | Hardware | Uso |
|---|---|---|---|
| T1 | IMV T114 1 | Heltec Mesh Node T114 | móvil de campo (BLE) |
| T2 | IMV T114 2 | Heltec Mesh Node T114 | móvil de campo (BLE) |
| T3 | IMV T114 3 | Heltec Mesh Node T114 | móvil de campo (BLE) |
| MAND | IMV Mando | Keepteen D5 (RAK4631) | puesto de mando, USB a la Raspberry |

Los números de nodo reales quedan en `nodos.csv` al configurarlos.

## Pasos

1. **Antenas primero.** No encender nunca un nodo sin la antena LoRa puesta (puede dañar el SX1262).
2. **Firmware:** la misma versión estable 2.7.x en los 4 nodos (en el T114 y el RAK4631 se instala con un fichero UF2).
3. **Configuración:** con cada nodo por USB al PC:
   ```
   .venv_demo\Scripts\python deploy\lora\configurar_nodo.py --nombre "IMV T114 1" --corto T1
   .venv_demo\Scripts\python deploy\lora\configurar_nodo.py --nombre "IMV T114 2" --corto T2
   .venv_demo\Scripts\python deploy\lora\configurar_nodo.py --nombre "IMV T114 3" --corto T3
   .venv_demo\Scripts\python deploy\lora\configurar_nodo.py --nombre "IMV Mando" --corto MAND --mando
   ```
   Aplica: región EU_868, preset MEDIUM_FAST, 3 saltos, rol CLIENT, canal privado "IMV" con clave AES-256 propia, sin MQTT y sin posición en el canal. En el nodo de mando apaga el Bluetooth.
4. **Clave del canal:** se genera la primera vez en `deploy/lora/secreto/canal_imv.psk`. Esa carpeta no se sube a git. Guarda una copia segura: sin ella no se pueden añadir nodos nuevos a la red.
5. **Prueba de mesa:** app Meshtastic en un Android, emparejar T1 por Bluetooth, enviar un texto por el canal IMV y comprobar que llega a T2, T3 y al nodo de mando.

## Ficheros

- `configurar_nodo.py`: configura un nodo (necesita `pip install meshtastic`).
- `nodos.csv`: registro de nodos configurados (número, firmware, fecha).
- `nodos/<corto>.yaml`: configuración exportada de cada nodo, sin claves.
- `secreto/`: clave del canal (ignorada por git).
