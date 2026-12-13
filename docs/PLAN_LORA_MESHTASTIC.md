# Plan de desarrollo: comunicación por radio LoRa (Meshtastic) en IMV_T

Versión 1 · 13-12-2026 · Rama de trabajo prevista: `claude/lora-meshtastic` (sale de `claude/protocolo-summa`). Este documento es solo plan: todavía no hay código.

## 0. Resumen

Cuando no haya internet en el lugar del IMV, los móviles Android de campo mandarán por radio LoRa (red Meshtastic) lo mínimo imprescindible de cada víctima al puesto de mando, y el puesto de mando mandará a los móviles las órdenes y alarmas (hospital asignado, ambulancia asignada, avisos por rol). Todo lo demás (nombre, filiación, constantes completas, fotos) se completa por HTTP cuando vuelva la conexión, sin duplicar tarjetas.

- **Campo:** móvil Android ⇄ Bluetooth (BLE) ⇄ Heltec Mesh Node T114 (3 unidades).
- **Puesto de mando:** Keepteen D5 con RAK4631 ⇄ USB serie ⇄ Raspberry Pi (servicio puente en Python) ⇄ Django.
- **Radio:** canal Meshtastic privado y cifrado, banda UE 869,4–869,65 MHz, máximo 10 % de ocupación por nodo.
- **Mensajes:** formato binario propio de 10 a 40 bytes, por un puerto privado de Meshtastic, con número de secuencia para confirmación, deduplicación e idempotencia.

## 1. Decisiones

### Ya tomadas por Pablo
1. Hardware de campo: 3 × Heltec T114 (nRF52840 + SX1262, BLE). Puesto de mando: RAK4631 del Keepteen D5 por USB a la Raspberry.
2. Mensajes en los dos sentidos (campo → puesto de mando y puesto de mando → móviles).
3. Solo Android al principio (iOS más adelante). La app sigue siendo la PWA, preparada para empaquetar con Capacitor.
4. La Pico 2W + Waveshare SX126X queda fuera del plan principal (no corre Meshtastic oficial); como mucho, pruebas de repetidor casero.

### Propuestas (pendientes de confirmar)

| Tema | Propuesta recomendada | Por qué |
|---|---|---|
| **Dónde está el servidor durante el IMV** (decidido por Pablo el 13-12: la Pi viaja al puesto de mando) | La Raspberry (con el RAK4631) **viaja al puesto de mando** y es el servidor del incidente; el PC del puesto de mando se conecta a ella por Wi‑Fi/cable local. Cuando haya internet (router 4G), se sincroniza o se publica en imv.ortack.com. | El nodo LoRa del puesto de mando tiene que estar **a alcance de radio del campo** (cientos de metros a pocos km). Si la Raspberry se queda en casa, el RAK no oye a nadie. Es la decisión más importante del plan. |
| Qué viaja por radio | Alta de tarjeta, cambio de color (re-triaje), cambios de estado (entrada PSA, alta in situ, exitus, salida), solicitud de traslado, asignación de hospital (CCU), asignación de ambulancia (noria/evacuación), alarmas y órdenes por rol, confirmaciones. **No** viajan: nombre, filiación, teléfono, constantes completas, texto libre largo, fotos. | Cubre el flujo SUMMA completo con mensajes de menos de 40 bytes y sin datos personales identificables por radio. |
| Malla entre móviles | Sí, pero **la que ya da Meshtastic** (cada nodo repite los paquetes, hasta 3 saltos). La app **no** sincroniza datos entre móviles: cada móvil habla solo con el puesto de mando. | Gratis y aumenta el alcance; la sincronización móvil-móvil multiplicaría el tráfico y los conflictos. |
| Demo | **Demo con radios reales** (3 T114 + RAK) y un **modo "radio simulada"** como red de seguridad que se activa con un interruptor si algo falla en la sala. Se desarrolla primero el simulador. | Lo que convence al SUMMA es ver un aviso salir del móvil sin cobertura y llegar al puesto de mando; el simulador protege la demo y permite avanzar sin hardware. |
| Configuración de radio | Región `EU_868`, preset **MEDIUM_FAST** (subir a LONG_FAST si las pruebas de alcance lo piden), `hop_limit = 3`, canal privado con clave AES‑256 propia. | MEDIUM_FAST da ~3 veces más capacidad que LONG_FAST (ver §5) y un IMV suele ocupar menos de 1–2 km. |
| Transporte BLE en Android | Fase de prototipo con **Web Bluetooth** en Chrome Android; fase de producto con **Capacitor + plugin BLE** y servicio en primer plano. | Web Bluetooth se prueba en días sin empaquetar nada, pero se corta con la pantalla apagada; Capacitor lo resuelve. |

## 2. Arquitectura

```
 CAMPO (sin internet)                                   PUESTO DE MANDO (red local)
 ┌──────────────┐  BLE  ┌──────┐   LoRa 869 MHz   ┌──────────────┐ USB ┌──────────────────────────────┐
 │ Móvil Android │◄────►│ T114 │◄───── malla ────►│ RAK4631 (D5) │◄───►│ Raspberry Pi                 │
 │ PWA/Capacitor │      └──────┘   (≤3 saltos)    └──────────────┘serie│  · puente_lora (systemd)     │
 │  · cola única │       T114 ◄──► T114                                  │  · Django + Daphne + MariaDB │
 │  · codec      │                                                       │  · Apache (HTTPS)            │
 └──────────────┘                                                        └───────────┬──────────────────┘
        ▲  HTTP/WS cuando hay datos                                                   │ Wi‑Fi / LAN
        └──────────────────────────── internet (si vuelve) ───────────► PC puesto de mando (navegador)
```

**Principios**
1. **Un solo canal lógico, dos transportes.** La app genera "operaciones" (alta, re-triaje, salida…) y una cola única decide si salen por HTTP (si hay red) o por radio (si no). El servidor aplica cada operación una sola vez venga por donde venga.
2. **El servidor es la fuente de verdad.** La radio solo transporta operaciones; las reglas (máquina de estados, permisos por función) siguen en Django.
3. **Por radio, lo mínimo.** Nada de nombres ni texto libre largo. Lo que falta se completa luego por HTTP con la misma operación.
4. **Confirmación de aplicación, no solo de entrega.** El ACK de Meshtastic solo dice que el paquete llegó al nodo vecino; la app espera un ACK propio del servidor ("aplicada", "duplicada" o "rechazada").

## 3. Formato de mensajes

### 3.1 Transporte Meshtastic
- Puerto: `PRIVATE_APP` (256). Las apps oficiales de Meshtastic no lo muestran, así que no ensucia la mensajería de texto.
- Subida (campo → mando): mensaje **directo** al número de nodo del RAK (`to = nodo_mando`), `want_ack = true`.
- Bajada (mando → campo): directo al nodo del destinatario cuando es para una persona; **difusión en el canal** cuando es una alarma por rol (cada app filtra por su función).
- Límite útil de carga en Meshtastic: unos 230 bytes; el diseño se queda por debajo de 64 para ahorrar tiempo de aire.

### 3.2 Por qué binario propio y no protobuf
Protobuf es más flexible pero añade etiquetas por campo y una dependencia en el navegador. Con un formato fijo y versionado, un alta ocupa ~30 bytes y el codec son ~150 líneas en Python y en JS, verificables con vectores de prueba comunes. Si más adelante el formato crece mucho, la versión 2 puede pasar a protobuf sin cambiar nada más (el primer byte lleva la versión).

### 3.3 Cabecera común (9 bytes)

| Byte | Tamaño | Campo | Notas |
|---|---|---|---|
| 0 | 1 | `ver` (3 bits) · `tipo` (5 bits) | versión 1; hasta 32 tipos |
| 1 | 2 | `evento` (uint16) | id del evento activo |
| 3 | 2 | `seq` (uint16) | contador por móvil, persistente; con el nodo emisor forma la clave de idempotencia |
| 5 | 4 | `ts` (uint32) | hora Unix de la acción en el móvil (segundos) |

Clave de idempotencia por radio: `(nodo_origen, evento, seq)`. El `nodo_origen` lo da Meshtastic (campo `from`), no ocupa bytes.

**Referencia a tarjeta** (`ref`): 1 byte de longitud + número de tarjeta en ASCII (p. ej. `TASSICA-2-0153` = 15 bytes). Variante compacta opcional: si el evento tiene un prefijo fijo configurado, se envía solo la parte numérica como uint32 (5 bytes en total con un byte de indicador).

**Posición** (`pos`): 2 × int16 = desplazamiento en metros respecto al centro del evento (±32 km). 4 bytes en vez de 8.

### 3.4 Subida (campo → puesto de mando)

| Tipo | Nombre | Cuerpo (tras la cabecera) | Tamaño típico |
|---|---|---|---|
| 1 | `ALTA` | `ref` · byte (color 3b, sexo 2b, grupo edad 3b) · edad uint8 (0 = desconocida) · byte (paso START 3b, actuaciones 5b en máscara) · `pos` | ~31 B |
| 2 | `RETRIAJE` | `ref` · color (1) · `pos` | ~21 B |
| 3 | `ESTADO` | `ref` · estado (1: EN_PSA, ALTA_IN_SITU, EXITUS, PSA_OUT…) · PSA (1) | ~19 B |
| 4 | `SOLICITUD_TRASLADO` | `ref` · prioridad evacuación (T1/T2/T3) + recurso pedido (SVA/SVB) en 1 byte | ~18 B |
| 5 | `SEGUNDO_TRIAJE_MIN` | `ref` · P1-3 + T1-3 (1) · GCS (1) · SpO2 (1) · FC (1) | ~21 B (fase 2, opcional) |
| 6 | `ACK_APP` | lista de `seq` recibidos de bajada (2 B cada uno) | 11+ B |
| 7 | `HOLA` | función del usuario (1) · id de usuario (2) · batería (1) | 13 B |

### 3.5 Bajada (puesto de mando → campo)

| Tipo | Nombre | Cuerpo | Tamaño típico |
|---|---|---|---|
| 16 | `ACK_SERV` | para el nodo destino: lista de (`seq`, resultado 1 B: aplicada / duplicada / rechazada + motivo) | 12+ B, agrupa varias |
| 17 | `HOSPITAL_ASIGNADO` | `ref` · hospital (1, índice del catálogo) · prioridad (1) | ~19 B |
| 18 | `AMBULANCIA_ASIGNADA` | `ref` · ambulancia (1, índice) · tipo recurso (1) | ~19 B |
| 19 | `ALARMA` | máscara de funciones destino (2) · código (1) · texto corto ≤ 40 B | 13–53 B |
| 20 | `RESUMEN` | totales por color y por estado (10 × uint8) | 19 B, cada 5 min o a petición |
| 21 | `CATALOGO_VER` | versión de los catálogos (1) | 10 B; si no coincide, el móvil avisa |

**Catálogos:** hospitales, PSA y ambulancias viajan por radio solo como índices de 1 byte. Los móviles deben descargar el catálogo del evento cuando todavía tienen red (al iniciar sesión o al activar el evento). Si cambia sin red, la bajada lleva el nombre corto en el texto de la `ALARMA`.

### 3.6 Cifrado y RGPD
- Canal privado con clave AES‑256 propia (nunca la clave por defecto de LongFast). Los nodos se configuran con un código QR del canal, guardado fuera del repositorio.
- Por radio no viajan nombre, filiación, teléfono ni texto clínico libre. El número de tarjeta, el color, el sexo y el grupo de edad no identifican por sí solos a la persona.
- Desactivar en todos los nodos el envío de posición del nodo a la malla pública y MQTT (`position_broadcast` y uplink desactivados) para no publicar dónde están los equipos.
- El puente registra cada mensaje en `Historial` con el canal (`LORA`) y el nodo, para trazabilidad.

## 4. Flujos

### 4.1 Campo → puesto de mando (ejemplo: alta sin cobertura)
1. El triador da de alta la tarjeta. La app crea la operación con `uuid` y `seq`, la guarda en la cola local (IndexedDB) y la intenta por HTTP.
2. Sin red: la codifica (31 B) y la envía por BLE al T114 con destino el RAK. Estado en pantalla: "Enviada por radio".
3. El RAK la recibe, el puente la decodifica y la entrega a Django por la API interna. Django aplica la operación, guarda `(nodo, evento, seq)` y responde "aplicada" (o "duplicada" si ya estaba).
4. El puente encola un `ACK_SERV` hacia ese nodo (agrupando varios en un paquete). La app marca la operación como "Confirmada por radio" y conserva los datos que no viajaron como "Pendiente de completar".
5. Sin ACK en 30 s: reintento con la misma `seq` (espera creciente 30 s, 60 s, 120 s, máximo 5). Como la clave es la misma, nunca se duplica.
6. Cuando vuelve la red: la app manda por HTTP la operación completa con el mismo `uuid`. Django la reconoce y **completa** la tarjeta (nombre, constantes…) en vez de crear otra.

### 4.2 Puesto de mando → campo (ejemplo: hospital asignado por CCU)
1. CCU asigna hospital en el PC del puesto de mando. Django lo guarda y, además del aviso por WebSocket, deja un mensaje en la **bandeja de salida de radio** con destino: el nodo del móvil que solicitó el traslado y difusión para la función Evacuación.
2. El puente lo envía por el RAK, respetando prioridad (alarmas y asignaciones antes que resúmenes) y el presupuesto de tiempo de aire.
3. La app lo recibe, actualiza la tarjeta local, suena la alarma existente (`alarma.js`) y responde con `ACK_APP`.
4. Sin `ACK_APP` en 60 s: reintento (máximo 3). Si no llega, el PC del puesto de mando muestra "no confirmado por radio" en esa tarjeta.

### 4.3 Conflictos
- Cada operación lleva la hora de la acción (`ts`). Para color y estado, gana la más reciente; las transiciones imposibles las rechaza la máquina de estados que ya existe (respuesta "rechazada" con motivo).
- Si dos móviles dan de alta el mismo número de tarjeta, la restricción única `tarjeta_unica_por_evento` ya lo impide; el segundo recibe "rechazada: número repetido".

## 5. Capacidad de la radio (cálculo)

Tiempo en el aire de un paquete Meshtastic (cabecera ~22 B + carga), preámbulo de 16 símbolos:

| Preset | 12 B (ACK) | 32 B (alta) | 64 B (alarma larga) | Paquetes de 32 B por hora con el 10 % |
|---|---|---|---|---|
| SHORT_FAST | 43 ms | 55 ms | 81 ms | ~6 500 |
| MEDIUM_FAST | 140 ms | 191 ms | 263 ms | ~1 900 |
| LONG_FAST (por defecto) | 518 ms | 641 ms | 887 ms | ~560 |
| LONG_MODERATE | 1,5 s | 2,0 s | 3,1 s | ~180 |

Cuidado con dos efectos: cada salto **repite** el paquete (con 3 saltos, hasta 3–4 veces el tiempo de aire total), y con tráfico alto hay colisiones. Regla práctica: usar como mucho un tercio de esas cifras.

**Ejemplo IMV de 40 víctimas** (alta + 2 cambios + traslado + asignaciones ≈ 6 mensajes por víctima ≈ 240 subidas y 240 bajadas con ACK agrupados): en MEDIUM_FAST unos 90 s de aire en total en el RAK, muy por debajo de los 360 s por hora permitidos. En LONG_FAST serían unos 300 s: cabe, pero justo. Por eso se recomienda MEDIUM_FAST y agrupar ACK.

El **nodo del puesto de mando es el cuello de botella**, porque transmite todos los ACK y todas las órdenes. El puente lleva su propio contador de tiempo de aire y, si se acerca al 10 %, retrasa resúmenes y agrupa más.

## 6. Cambios por componente

### 6.1 Backend Django
- **Idempotencia general:** campo `id_cliente` (UUID) en las operaciones y tabla `OperacionRecibida` (uuid, clave_radio `nodo:evento:seq`, tipo, tarjeta, resultado, canal, hora). Sirve también para la cola HTTP actual, que hoy solo protege las altas por número de tarjeta.
- **Capa de servicios:** sacar la lógica de `api/views.py` (alta, retriaje, psa-in, salida, solicitar traslado, asignar hospital/ambulancia, exitus, alta in situ) a funciones reutilizables, para que HTTP y radio pasen exactamente por las mismas reglas.
- **Modelo `NodoRadio`:** número de nodo Meshtastic, nombre corto, usuario y función asignados, última vez visto, batería, RSSI/SNR. Pestaña nueva en `/administracion`.
- **Bandeja de salida `MensajeRadioSaliente`:** tipo, destino (nodo o difusión + máscara de funciones), carga, prioridad, estado (pendiente/enviado/confirmado/fallido), intentos, `seq`.
- **API interna** `/api/radio/` (solo desde `127.0.0.1` y con token de servicio): `POST entrada/` (el puente entrega un paquete ya decodificado), `GET salida/` (el puente recoge lo pendiente), `POST salida/<id>/estado/`, `POST nodos/` (telemetría). Así el puente no necesita Redis: los avisos en tiempo real siguen saliendo desde Daphne con la `InMemoryChannelLayer` actual.
- **Historial:** añadir campo `canal` (HTTP / LORA) y `nodo`.
- **Codec Python** `radio/codec.py` con pruebas y vectores comunes con el JS.

### 6.2 Servicio puente en la Raspberry
- Comando `python manage.py puente_lora --puerto /dev/ttyACM0` como servicio systemd (`deploy/puente_lora.service`), con reinicio automático si se desconecta el USB.
- Librería `meshtastic` de Python (la versión actual, 2.7.x, admite Python 3.9 a 3.14, así que vale para la Pi). Usa `SerialInterface` y la suscripción `meshtastic.receive`; filtra el puerto 256.
- Bucle de salida: cada 1–2 s pide `GET /api/radio/salida/`, envía por prioridad, controla el tiempo de aire y reintentos.
- Transporte intercambiable: `serie` (RAK real), `tcp` (un nodo por red o `meshtasticd`) y `simulado` (para pruebas sin hardware).
- Registro en `journalctl` y en `NodoRadio` (última vez visto, SNR) para el panel.
- Al usar Apache con Let's Encrypt en la Pi fuera de casa: servir imv.ortack.com en la red local con un DNS local (dnsmasq en la Pi o en el router 4G) que apunte el dominio a la IP de la Pi, para conservar HTTPS sin internet.

### 6.3 Frontend (PWA React)
- **Cola única de operaciones** en IndexedDB (sustituye a `imv_cola_altas` en localStorage): `uuid`, `seq`, tipo, datos completos, datos enviados por radio, estado por canal (HTTP / radio), intentos.
- **Módulo `radio/`:** `codec.js` (igual que el de Python), `transporteBle.js` (Web Bluetooth con la librería oficial de Meshtastic para JS), `transporteSimulado.js` (manda la carga a un endpoint de pruebas con retardo y pérdida configurables) y más tarde `transporteCapacitor.js`.
- **Emparejado:** pantalla "Radio" para buscar y conectar el T114, ver batería, señal y último ACK. El número de nodo queda ligado al usuario en `NodoRadio` la primera vez que conecta con red (o con el mensaje `HOLA`).
- **Estado visible:** el indicador `EstadoConexion` pasa a tener tres estados: en línea, solo radio, sin conexión. Cada tarjeta muestra "Confirmada por radio / pendiente de completar".
- **Recepción:** las bajadas actualizan la tarjeta local y reutilizan `Alarma.jsx` y `alarma.js` (sonido y vibración).
- **Funcionamiento sin red:** comprobar que la PWA arranca sin red (service worker, sesión guardada, catálogo del evento en caché).
- **Puesto de mando:** columna o icono "vía radio" en las tarjetas, panel de nodos (vistos, batería, SNR) y estado de los mensajes salientes.

### 6.4 Android con Capacitor (fase de producto)
- `@capacitor/core` 9 y `@capacitor-community/bluetooth-le` (versión actual 8.x; comprobar la compatibilidad con Capacitor 9 al empezar).
- Servicio en primer plano para mantener la conexión BLE con la pantalla apagada y permisos `BLUETOOTH_SCAN` y `BLUETOOTH_CONNECT` (Android 12 o superior).
- Solo un cliente BLE por nodo: la app oficial de Meshtastic tiene que estar desconectada del T114 mientras se usa IMV_T.

### 6.5 Configuración de los nodos
- Firmware Meshtastic de la **misma versión 2.7.x** en los 4 nodos.
- Región `EU_868`, preset `MEDIUM_FAST`, `hop_limit` 3, canal primario privado "IMV" con clave AES‑256.
- T114: rol `CLIENT`. RAK del puesto de mando: rol `CLIENT` (o `ROUTER` si se coloca alto y fijo). Dejar el Bluetooth del RAK apagado (va por USB).
- Desactivar el envío de posición del nodo y el uplink MQTT.
- Guardar la configuración exportada (`meshtastic --export-config`) sin la clave en `deploy/lora/`.

## 7. Pruebas de alcance con los 4 nodos

| Prueba | Cómo | Qué se mide | Aprobado si |
|---|---|---|---|
| 1. Mesa | 4 nodos a 1 m, script de 200 mensajes | pérdida, latencia, duplicados | 0 pérdidas tras reintentos, 0 duplicados |
| 2. Exterior en línea recta | RAK fijo, T114 alejándose cada 100 m | RSSI, SNR, % entregados (MEDIUM_FAST y LONG_FAST) | alcance útil ≥ 500 m con MEDIUM_FAST |
| 3. Edificio / garaje | RAK fuera, T114 dentro de planta baja y sótano | pérdidas con obstáculos | apuntar dónde falla |
| 4. Saltos | T114 sin visión directa del RAK, otro T114 en medio | que el salto funciona y la latencia | entrega en ≤ 2 saltos |
| 5. Carga | 3 T114 enviando 40 altas cada uno en 5 min | colisiones, tiempo de aire del RAK | sin pérdidas finales y RAK < 10 % |
| 6. Simulacro | Simulacro IMV con el guion de la demo y el móvil en modo avión | flujo completo en los dos sentidos | todas las tarjetas confirmadas y completadas al volver la red |

Una herramienta `prueba_alcance` (comando de Django más una pantalla de la app) envía paquetes numerados y guarda RSSI/SNR/GPS en CSV para comparar presets.

## 8. Fases y orden de trabajo

Estimación orientativa en días de trabajo con Claude, más tus pruebas físicas.

| Fase | Contenido | Hardware | Días |
|---|---|---|---|
| **F0** Preparación | Decidir dónde va la Pi, configurar nodos, canal privado, actualizar firmware | Sí | 0,5 |
| **F1** Protocolo | Codec Python + JS, vectores de prueba comunes, documento del formato | No | 1 |
| **F2** Backend | Idempotencia (`id_cliente`, `OperacionRecibida`), capa de servicios, `NodoRadio`, bandeja de salida, API interna, pruebas | No | 2–3 |
| **F3** Puente | `puente_lora` con transportes serie/tcp/simulado, airtime, reintentos, systemd | No (simulado) → Sí | 1,5 |
| **F4** App de campo | Cola única en IndexedDB, transporte simulado, Web Bluetooth, pantalla Radio, estados, recepción de alarmas | No → Sí | 3 |
| **F5** Puesto de mando | Indicadores "vía radio", panel de nodos y mensajes salientes | No | 1 |
| **F6** Pruebas de campo | Pruebas 1–6 de §7, ajuste de preset | Sí | 1–2 + salidas |
| **F7** Demo | Guion con radio real y modo simulado de respaldo | Sí | 0,5 |
| **F8** Capacitor Android | Empaquetado, plugin BLE, servicio en primer plano | Sí | 2–3 |
| **F9** iOS | Más adelante | — | — |

Orden: F1 → F2 → F3 (simulado) → F4 (simulado) → F5 → F0 → F3/F4 con hardware → F6 → F7 → F8. Así todo lo que no necesita radios se hace y se prueba antes de tocar los nodos.

## 9. Qué se puede probar sin hardware
- Codec: pruebas unitarias en Python y JS con los mismos vectores (el mismo mensaje da los mismos bytes en ambos).
- Backend: idempotencia (mismo `uuid`/`seq` dos veces = una sola tarjeta), completado posterior por HTTP, conflictos por hora, bandeja de salida.
- Puente: transporte simulado que inyecta paquetes con pérdida, retardo, duplicados y desorden configurables.
- App: transporte simulado en el navegador, modo avión del móvil, flujo completo con el comando `simular_imv`.
- Capacidad: simulación de tiempo de aire con el ejemplo de 40 víctimas en cada preset.
- Opcional: `meshtasticd` (firmware de Meshtastic para Linux) en modo simulado, para probar el puente contra un nodo "de verdad" por TCP.

## 10. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| La Pi no está en el lugar del IMV | La radio no sirve | Decidido: la Pi viaja al puesto de mando; preparar en F0 alimentación, router 4G y DNS local |
| Web Bluetooth se corta con la pantalla apagada | Mensajes retenidos | Capacitor + servicio en primer plano (F8); en la demo, pantalla siempre encendida |
| Saturación por duty cycle en el RAK | Retrasos en órdenes | MEDIUM_FAST, ACK agrupados, prioridades, contador de tiempo de aire |
| Alcance menor de lo esperado (edificios, túneles) | Zonas sin radio | Pruebas §7; T114 de repetidor en un punto alto; RAK en mástil |
| Catálogos desactualizados en los móviles | Índices de hospital erróneos | `CATALOGO_VER` en cada resumen; descarga al iniciar sesión |
| Duplicados o desorden entre radio y HTTP | Tarjetas dobles o estados incoherentes | Clave de idempotencia común y reglas por hora y máquina de estados |
| Un T114 se pierde o se cambia de móvil | Nodo sin dueño | `NodoRadio` reasignable desde administración; `HOLA` al conectar |
| Fuga de la clave del canal | Escucha de mensajes | Clave fuera del repo; rotación por evento; sin datos personales por radio |
| Batería de los T114 | Nodo apagado a mitad del IMV | Telemetría de batería en el panel; baterías de repuesto |
| Cambios de firmware de Meshtastic | Incompatibilidades | Fijar versión 2.7.x en nodos y librería; probar antes de actualizar |

## 11. Fuentes
- Meshtastic, configuración LoRa (región EU_868: 869,4–869,65 MHz, 10 % de duty cycle, 27 dBm, presets): https://meshtastic.org/docs/configuration/radio/lora
- Registro de puertos Meshtastic (PRIVATE_APP = 256, rango privado 256–511): https://d-central.tech/meshtastic-portnum-registry/
- Librería Python `meshtastic` en PyPI (2.7.11, Python ≥ 3.9): https://pypi.org/project/meshtastic/
- Plugin BLE de Capacitor: https://www.npmjs.com/package/@capacitor-community/bluetooth-le
