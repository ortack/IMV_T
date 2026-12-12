# Demo IMV · SUMMA 112

Guía para montar y enseñar la demo de la app de gestión de un Incidente de Múltiples
Víctimas según el procedimiento IMV del SUMMA 112.

## 1. Montarla en un PC (Windows)

Necesitas Python 3.10+ y Node 20+. Usa una base de datos SQLite propia
(`imv_demo.sqlite3`), así que no toca la base de datos real.

```bat
cd C:\REPOSITORIO\IMV_T
python -m venv .venv_demo
.venv_demo\Scripts\pip install -r requirements.txt
.venv_demo\Scripts\python manage.py migrate --settings=IMV_T.settings_demo
.venv_demo\Scripts\python manage.py cargar_demo --settings=IMV_T.settings_demo
.venv_demo\Scripts\python manage.py simular_imv --reset --confirmar-borrado --victimas 40 --settings=IMV_T.settings_demo
.venv_demo\Scripts\python manage.py runserver 0.0.0.0:8000 --settings=IMV_T.settings_demo
```

En otra ventana:

```bat
cd C:\REPOSITORIO\IMV_T\ortack_imv
npm install
npm run dev:https
```

- PC: https://localhost:5173
- Móvil o tablet en la misma wifi: https://IP-DEL-PC:5173 (Vite la muestra como *Network*).
- Usuarios (clave `demo1234`). Cada uno tiene su función asignada y entra directamente
  en el evento activo, sin elegir nada:

  | Usuario | Función | Entra en |
  |---|---|---|
  | `demo` | Jefe del Dispositivo Sanitario | Menú de inicio |
  | `triage` | Mando de Triage | *Nueva tarjeta* |
  | `registro` | Registro y Filiación | *Nueva tarjeta* |
  | `entrada_psa` | Entrada al PSA | *Llegada al PSA*: solo víctimas con el 1er triage; al pulsar una (o escanearla) se abre su *Entrada en PSA* y al confirmar vuelve a la lista |
  | `ccu` | Equipo Gestor del Incidente (CCU / SCU) | *Solicitudes de traslado*: al pulsar una elige hospital (propone el de más UVI libres para rojo/azul y más camas para amarillo) |
  | `noria` | Responsable de Noria | *Noria de ambulancias*: entrada de ambulancias, avisos de ambulancia asignada («Informada · enviada al PSA») y «Vuelve a noria» |
  | `asistencial` | Mando Médico del Área Asistencial | Inicio con los totales arriba y las víctimas que siguen en *su* PSA (PSA 1). Desde la ficha hace el 2º triage y asigna la evacuación |
  | `evacuacion` | Responsable de Evacuación | *Evacuación*: «Asignar ambulancia» (víctimas con hospital, elige una de la noria) y «Pendientes de salida» (confirma la salida cuando llega la ambulancia) |

  Los crea `python manage.py cargar_demo --settings=IMV_T.settings_demo`. La función de
  otros usuarios, y su PSA, se asignan en el admin de Django (Usuarios → *Función en el IMV*).

## Administración

El usuario `demo` (administrador) tiene un botón **Admin** en la cabecera del *Puesto de mando* que abre `/administracion`, con cuatro pestañas:

- **Eventos**: crear y editar (nombre, código, lugar, nivel, coordenadas), *Activar* (desactiva los demás) y *Concluir*.
- **PSA**: por evento, crear y editar (nombre, código, lugar, coordenadas, camas) y activar/desactivar.
- **Usuarios**: crear (usuario, nombre, clave), editar, cambiar la clave, asignar función y PSA, activar/desactivar y marcar como administrador.
- **Hospitales**: crear, renombrar, posición GPS, camas y camas UVI, y activar/desactivar.

No se borra nada: se desactiva. Pueden entrar los usuarios administradores y los que tienen la función *Jefe del Dispositivo Sanitario*. Solo
  hay un evento activo: al activar uno en el admin se desactivan los demás.

El certificado es autofirmado: la primera vez el navegador avisa. Pulsa
*Configuración avanzada → Continuar*. Hace falta HTTPS para que el móvil deje usar
micrófono, cámara (código de barras) y GPS. Si el móvil no carga, permite Node.js en el
firewall de Windows (red privada).

Para volver a empezar con datos limpios:
`python manage.py simular_imv --reset --confirmar-borrado --victimas 40 --settings=IMV_T.settings_demo`
(`--victimas 0 --reset --confirmar-borrado` deja el evento vacío).

## 2. Guion (10-15 minutos)

Reparto: una persona con el **móvil** (equipo de triage en el foco) y otra con el
**PC** proyectado (puesto de mando). Antes de empezar: `simular_imv --reset --confirmar-borrado --victimas 40`.

1. **Contexto (1 min).** Simulacro de descarrilamiento en Atocha, nivel 1. Hoy el
   registro va en papel con la tarjeta Tassica; la app sigue la misma tarjeta y el
   mismo procedimiento IMV del SUMMA 112.
2. **Puesto de mando (2 min).** PC → *Puesto de mando*. Contadores por color, mapa con
   víctimas y PSA, lista por prioridad con tiempo de espera (en rojo si un rojo o
   amarillo lleva más de 30 min), reparto por hospital y últimas evacuaciones.
3. **1er triage en el foco (3 min).** Móvil → entrar como `triage`: abre directamente
   *Nueva tarjeta*, con *Elegir color* seleccionado (el *Guiado START* está en la otra pestaña).
   - Escanear el código de barras de una tarjeta Tassica (o escribir el número).
   - Pestaña *Guiado START*: «¿Camina?» No → «¿No respira…?» No → «¿FR > 30?» Sí → **Rojo, paso 4**.
   - Marcar *Control de hemorragias*, sexo, grupo de edad. El GPS se rellena solo.
   - *Registrar*. **En el PC aparece al instante** en el mapa y en la lista.
4. **Dictado por voz (2 min).** *Nueva tarjeta* → 🎤 *Dictar* y decir:
   «Tarjeta doscientos doce, no camina, respira más de treinta, mujer embarazada,
   treinta años, hemorragia». El formulario se rellena solo. *Registrar*.
5. **Sin conexión (1 min).** Poner el móvil en modo avión, registrar otra tarjeta:
   queda guardada en el móvil («1 por enviar»). Quitar el modo avión: se envía sola
   y aparece en el PC.
6. **Recorrido en el PSA (3 min).** Buscar la tarjeta del paso 3 → *Entrada en PSA*
   (filiación) → *2º triage* (P1 / T1, constantes, Glasgow) → *Asignar evacuación*
   (hospital, SVA, indicativo). La víctima sigue en el PSA.
   Entrar como `evacuacion`: la víctima aparece en *Pendientes de salida*. Pulsarla (o
   escanearla) abre la ventana de confirmación con el hospital y el equipo; se puede
   corregir el recurso o el indicativo → *Confirmar salida hacia el hospital*. Desaparece
   de la lista y en el PC pasa a *Últimas evacuaciones* y al reparto por hospital.
   *Llegada al hospital* la marca con ✓.
7. **Trazabilidad (1 min).** En la ficha, *Historial*: quién hizo cada paso, con qué
   función (la asignada a su usuario) y a qué hora.
8. **Cierre (1 min).** Siguiente fase: app instalable en Android/iOS (Capacitor) con
   dictado nativo sin conexión, informe final del incidente y gestión de recursos.

## 3. Comprobaciones antes de la demo

- [ ] `simular_imv --reset --confirmar-borrado` ejecutado y el PC muestra datos.
- [ ] Móvil en la misma wifi, abre `https://IP-DEL-PC:5173` y acepta el certificado.
- [ ] El navegador del móvil tiene permiso de micrófono, cámara y ubicación.
- [ ] Dictado: si sale «se puede descargar para usar sin conexión», pulsar *Descargar*
      con wifi antes de la demo (Chrome reciente). Si no hay dictado, se puede escribir la frase.
- [ ] Las teselas del mapa necesitan internet en el PC.
- [ ] Tarjetas Tassica físicas a mano para escanear.

## 4. Limitaciones conocidas

- El dictado sin conexión depende del navegador (Chrome/Edge recientes con el paquete de
  español descargado). Con la app empaquetada con Capacitor usará el reconocedor del sistema.
- El lector de código de barras usa `BarcodeDetector` (Chrome Android). En iPhone se
  escribe el número; con Capacitor se usará un lector nativo.
- Los roles se eligen al entrar; todavía no limitan qué acciones puede hacer cada usuario.

## Posición de la víctima y camas

- Al registrar la **entrada en PSA** la víctima pasa a la posición del PSA, y al confirmar la **salida hacia el hospital** a la del hospital (si tienen GPS; si no, no se mueve). El historial guarda de dónde a dónde.
- Ocupación calculada: PSA = víctimas en PSA o pendientes de evacuación frente a sus camas; hospital = víctimas evacuadas allí (y graves, rojo o azul, frente a las camas UVI).
- En el *Puesto de mando* el mapa muestra los hospitales (H azul, con camas, UVI y recibidos) y la ocupación del PSA; en *Asignar evacuación* cada hospital indica sus camas y UVI libres; el inicio del mando asistencial muestra «PSA 1 · 16/20 camas».
- Demo: los 5 hospitales tienen su posición aproximada y camas de ejemplo; el PSA 1 tiene 20 camas.

## Traslado: solicitud → CCU → ambulancia → noria → salida

1. **asistencial** abre una víctima de su PSA → *Solicitar traslado* (propone SVA para rojo/azul y SVB para amarillo).
2. **ccu** recibe la alarma (aviso rojo, pitido y vibración) y asigna el hospital.
3. **evacuacion** recibe la alarma en *Asignar ambulancia* y elige una ambulancia **de la noria**.
4. **noria** recibe la alarma, avisa a la ambulancia de la tarjeta que lleva y pulsa *Informada · enviada al PSA*.
5. **evacuacion** ve la víctima «Ambulancia en camino al PSA» en *Pendientes de salida* y, cuando llega, confirma la salida hacia el hospital (la ambulancia pasa a *Trasladando*).

Abre cada usuario en una pestaña o dispositivo distinto para verlo en tiempo real. El sonido de las alarmas se puede apagar en cada pantalla. En la demo ya hay víctimas en cada fase y 6 ambulancias libres en la noria. Una ambulancia puede llevar **varios pacientes en el mismo viaje**: al darle entrada en la noria se indican sus plazas (por defecto 2 en SVB y 1 en el resto). Evacuación puede asignarle pacientes mientras no haya salido del PSA y le queden plazas; no hace falta que vaya llena. Noria la avisa de todos sus pacientes a la vez (y otra vez si le añaden uno cuando ya iba de camino). Al confirmar la salida de uno, por defecto salen todos los de esa ambulancia; la ambulancia pasa a *Trasladando* cuando han salido todos. Las ambulancias no se dan de alta en la administración: entran en la noria al llegar, y una misma ambulancia puede hacer varios traslados en el evento (al volver, «Vuelve a noria» o una nueva entrada con el mismo indicativo).

**Aprovechar plazas libres.** Al confirmar una salida, si a la ambulancia le quedan plazas y hay víctimas del mismo PSA con hospital asignado al mismo hospital esperando ambulancia, la ventana lo avisa y propone añadirlas (marcadas hasta completar las plazas, primero las más graves). *Añadir y confirmar salida* las sube y salen todas juntas; *Confirmar salida sin añadirlos* sale solo con la suya, y *Cancelar (no cambia nada)*, la ✕ o Esc cierran sin cambiar nada. En la demo: entra como `evacuacion`, en *Pendientes de salida* pulsa la víctima de **SVB 36** (1/2 plazas, H. Gregorio Marañón) y verás la propuesta. El guion completo de la demo, con las víctimas preparadas, está en `docs/GUION_DEMO.md`.
