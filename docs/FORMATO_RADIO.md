# Formato de los mensajes de radio (versión 1)

Fase F1 del [plan LoRa Meshtastic](PLAN_LORA_MESHTASTIC.md). Código: `radio/codec.py` (servidor y puente de la Raspberry) y `ortack_imv/src/radio/codec.js` (app). Los dos se prueban contra los mismos vectores, `radio/vectores_codec.json`, así que producen exactamente los mismos bytes.

- Transporte: carga de un paquete Meshtastic por el puerto `PRIVATE_APP` (256), canal privado IMV.
- Enteros en big-endian. Máximo 233 bytes por mensaje; los actuales ocupan de 10 a 52.
- Las tablas de códigos solo crecen por el final. Si hay que cambiar algo incompatible, se sube la versión (cabecera, 3 bits).

## Cabecera (9 bytes, todos los mensajes)

| Byte | Tamaño | Campo |
|---|---|---|
| 0 | 1 | versión (3 bits altos) · tipo (5 bits bajos) |
| 1 | 2 | evento (uint16) |
| 3 | 2 | seq (uint16, contador del emisor) |
| 5 | 4 | ts (uint32, hora Unix de la acción) |

Clave de idempotencia: `nodo_origen:evento:seq` (el nodo lo da Meshtastic en el campo `from`).

## Campos comunes

- **ref**: 1 byte de longitud (1–32) + número de tarjeta en ASCII.
- **pos**: int16 este + int16 norte, en metros respecto al centro del evento (±32 766). `7FFF 7FFF` = sin posición.

## Tipos

| Tipo | Nombre | Cuerpo |
|---|---|---|
| 1 | ALTA | ref · byte (color 3b · sexo 2b · grupo de edad 3b) · edad u8 (0 = desconocida, máx. 255) · byte (paso START 3b · actuaciones 5b) · pos |
| 2 | RETRIAJE | ref · color u8 · pos |
| 3 | ESTADO | ref · estado u8 · PSA u8 (0 = ninguno) |
| 4 | SOLICITUD_TRASLADO | ref · byte (prioridad de evacuación 4b · recurso 4b) |
| 5 | SEGUNDO_TRIAJE_MIN | ref · byte (prioridad de tratamiento 4b · de evacuación 4b) · GCS u8 · SpO2 u8 · FC u8 (0 = sin dato) |
| 6 | ACK_APP | lista de seq u16 de mensajes de bajada recibidos |
| 7 | HOLA | función u8 (0 = ninguna, si no índice + 1) · usuario u16 · batería u8 (255 = desconocida) |
| 16 | ACK_SERV | lista de (seq u16 · resultado u8 · motivo u8) |
| 17 | HOSPITAL_ASIGNADO | ref · hospital u8 (índice del catálogo) · prioridad de evacuación u8 |
| 18 | AMBULANCIA_ASIGNADA | ref · ambulancia u8 (índice) · recurso u8 |
| 19 | ALARMA | funciones destino u16 (máscara) · código u8 · texto UTF-8 hasta 40 bytes |
| 20 | RESUMEN | 5 × u8 por color · 5 × u8 por estado (saturan en 255) |
| 21 | CATALOGO_VER | versión u8 |

## Tablas de códigos (índice = posición)

| Tabla | Valores |
|---|---|
| color | VERDE, AMARILLO, ROJO, AZUL, NEGRO |
| sexo | NSNC, HOMBRE, MUJER |
| grupo de edad | (vacío), BEBE, NINO, ADULTO, ANCIANO |
| actuaciones (bits) | CONTROL_HEMORRAGIAS, APERTURA_VIA_AEREA, INSUFLACIONES_NINO, GUEDEL, ANALGESIA |
| estado | TRIADO, EN_PSA, PENDIENTE_EVACUACION, EVACUADO, EN_HOSPITAL, ALTA_IN_SITU, EXITUS |
| prioridad de tratamiento | (vacío), P1, P2, P3 |
| prioridad de evacuación | (vacío), T1, T2, T3, EXPECTANTE |
| recurso | (vacío), SVA, SVB, HELICOPTERO, OTRO |
| funciones (bits) | JEFE_DISPOSITIVO, MANDO_TRIAGE, RESPONSABLE_RECURSOS, MANDO_ASISTENCIAL, REGISTRO_FILIACION, RESPONSABLE_EVACUACION, EGI_SCU, ENTRADA_PSA, RESPONSABLE_NORIA |
| resultado | APLICADA, DUPLICADA, RECHAZADA |
| estados del resumen | EN_PSA, PENDIENTE_EVACUACION, EVACUADO, ALTA_IN_SITU, EXITUS |

## Pruebas

```
python -m unittest radio.tests          # Python 3.9 o superior, sin dependencias
cd ortack_imv && npx vitest run src/radio
```

Para añadir un caso: editar `radio/generar_vectores.py` y ejecutar `python -m radio.generar_vectores`. Si cambia el hex de un vector que ya existía, el formato ha dejado de ser compatible.

## Servidor (fase F2)

- **Acciones comunes:** `api/acciones.py`. La API HTTP y la radio aplican las mismas reglas (estados, noria, historial). El historial guarda el canal (`HTTP` o `LORA`) y el nodo.
- **Idempotencia:**
  - Por radio, la clave es `lora:<nodo>:<evento>:<seq>`. Un reintento devuelve `DUPLICADA`, o el mismo rechazo de la primera vez.
  - Por HTTP, cualquier acción POST admite `id_cliente` (UUID). Si se repite, devuelve la tarjeta sin aplicarla otra vez, con la cabecera `X-IMV-Duplicada: 1`.
- **Completar un alta que llegó por radio:** `POST /api/tarjetas/` con `clave_radio` = `<nodo>:<evento>:<seq>` y los datos que faltan (filiación, teléfono…). Actualiza la tarjeta existente.
- **API del puente** (cabecera `X-Radio-Token` = `RADIO_TOKEN` de `config.py`; sin token, cerrada):
  - `POST /api/radio/entrada/` `{nodo, carga (hex), snr?, rssi?}` → `{resultado: APLICADA|DUPLICADA|RECHAZADA, motivo, seq, responder}`. Si `responder` es verdadero, el puente manda un `ACK_SERV` (agrupando varios).
  - `GET /api/radio/salida/` → mensajes por enviar, por prioridad. Incluye los enviados sin confirmar tras 60 s; tras 3 intentos pasan a `FALLIDO`.
  - `POST /api/radio/salida/<id>/estado/` `{estado: ENVIADO|FALLIDO}`.
  - `POST /api/radio/nodos/` `{mando, nodos: [{num, nombre_corto, bateria, snr, rssi}]}`: telemetría.
- **Alarmas:** `POST /api/radio/alarma/` `{funciones, texto, codigo?, nodo?}` (usuario autenticado del puesto de mando).
- **Avisos automáticos:** al asignar hospital (CCU) o ambulancia se encola `HOSPITAL_ASIGNADO` o `AMBULANCIA_ASIGNADA` en difusión. Solo se hace si algún nodo de campo se ha oído en las últimas 2 horas (`RADIO_VENTANA_MINUTOS`).
- **Motivos de rechazo:** 1 tarjeta no encontrada · 2 estado no permite la acción · 3 datos no válidos · 5 evento no existe · 6 número de tarjeta repetido · 7 orden obsoleta (hay un cambio posterior) · 8 tipo no admitido · 9 paquete corrupto.
