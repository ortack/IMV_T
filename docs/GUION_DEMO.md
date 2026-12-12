# Guion de la demo · IMV SUMMA 112

Duración: unos 20 minutos.

Datos: los de `deploy/demo_mysql.sql` y `deploy/demo_victimas_mysql.sql`. Es el simulacro *Simulacro Atocha*:
descarrilamiento de un tren de cercanías, nivel 1. Tiene 40 víctimas en todas las fases, el PSA 1 con 20 camas,
5 hospitales y 14 ambulancias.

Web: `https://imv.ortack.com`. Todos los usuarios tienen la clave `demo1234`.

## Preparación

Abre cada función en un dispositivo o en una pestaña distinta: así se ve el tiempo real y suenan las alarmas.

| Dónde | Usuario | Función | Pantalla al entrar |
|---|---|---|---|
| PC proyectado | `demo` | Jefe del Dispositivo (administrador) | Puesto de mando |
| Móvil 1 | `triage` | Mando de triage | Nueva tarjeta |
| Móvil 2 | `entrada_psa` | Entrada al PSA | Llegada al PSA (búsqueda) |
| Tablet o PC | `asistencial` | Mando asistencial del PSA 1 | Víctimas del PSA 1 |
| PC | `ccu` | CCU (Equipo Gestor del Incidente) | Asignar hospital |
| Tablet o PC | `evacuacion` | Responsable de evacuación | Evacuación |
| Móvil 3 | `noria` | Responsable de noria | Noria de ambulancias |

Las alarmas (aviso rojo, pitido y vibración) necesitan que se haya tocado la pantalla una vez.
En cada pantalla se pueden silenciar.

Víctimas preparadas que se usan en el guion:

| Tarjeta | Color | Situación | Para qué |
|---|---|---|---|
| TASSICA-2-1002 | Amarillo | Triada en el foco, aún no ha llegado al PSA | Recorrido completo desde la entrada al PSA |
| TASSICA-2-1000 | Amarillo | En el PSA (A1), traslado solicitado con SVB | Alarma del CCU |
| TASSICA-2-1018 | Amarillo | En el PSA (A1), hospital asignado (H. Gregorio Marañón), sin ambulancia | Propuesta de plazas libres |
| TASSICA-2-1001 | Amarillo | En el PSA (B2), en la SVB 36 (1 de 2 plazas) hacia el H. Gregorio Marañón; noria aún no la ha avisado | Aviso a la noria y salida |
| TASSICA-2-1010 | Rojo | En el PSA (B5), en la UVI 28 hacia el H. Gregorio Marañón | Aviso a la noria de un rojo |
| TASSICA-2-1008 | Verde | En el PSA (C3) | Alta in situ |

---

## 1. Contexto (1 min) · PC

Hoy el registro se hace en papel con la tarjeta Tassica. La app sigue la misma tarjeta y el procedimiento IMV
del SUMMA 112: 1er triage en el foco, PSA con 2º triage y evacuación coordinada con el CCU y la noria de
ambulancias. Cada función ve solo su trabajo, y todos ven los cambios al momento.

## 2. Puesto de mando (2 min) · `demo`

- Muestra los contadores por color y por estado: triados, en PSA, pendientes de evacuación, evacuados, en
  hospital, alta y exitus.
- En el mapa salen las víctimas, el PSA 1 con su ocupación (17 de 20 camas) y los 5 hospitales, con sus
  camas, camas UVI y pacientes recibidos.
- La lista sale por prioridad, con el tiempo de espera. Se pone en rojo si un rojo o un amarillo lleva más de
  30 minutos.
- Debajo, los traslados por fase (solicitado, hospital asignado, ambulancia asignada, en camino) y las
  ambulancias por estado, con las plazas ocupadas.
- Deja esta pantalla proyectada: todo lo que se haga después aparece aquí al momento.

## 3. 1er triage en el foco (3 min) · `triage`

1. Entra como `triage`: se abre *Nueva tarjeta*. Escanea el código de barras de una tarjeta Tassica o escribe
   un número nuevo, por ejemplo `TASSICA-2-2001`.
2. En la pestaña *Guiado START*, responde «¿Puede caminar?» No → «¿No respira tras abrir la vía aérea?» No → «¿FR > 30?» Sí. Sale **Rojo, paso 4**.
3. Marca *Control de hemorragias*, el sexo y el grupo de edad. El GPS se rellena solo. Pulsa *Registrar*.
   **En el PC aparece al momento** en el mapa y en la lista.
4. **Dictado:** en *Nueva tarjeta*, pulsa 🎤 *Dictar* y di «Tarjeta dos mil dos, no camina, respira más de
   treinta, mujer, treinta años, hemorragia». El formulario se rellena solo.
5. **Sin conexión:** pon el móvil en modo avión y registra otra tarjeta. Queda «1 por enviar». Al quitar el
   modo avión se envía sola.

## 4. Llegada al PSA (1 min) · `entrada_psa`

1. Entra como `entrada_psa`: se abre la búsqueda en modo *Llegada al PSA*. Solo salen víctimas con el 1er triage.
2. Busca **TASSICA-2-1002** (amarilla) → *Entrada en PSA*: pon la posición `A2` y el nombre.
3. En el PC, la víctima se mueve al PSA en el mapa y la ocupación del PSA sube.

## 5. Mando asistencial del PSA (3 min) · `asistencial`

1. Su inicio no tiene *Nueva tarjeta*. Arriba están los totales del PSA 1 («PSA 1 · 18/20 camas») y debajo la
   lista de víctimas que están en **su** PSA.
2. Abre **TASSICA-2-1002** → *2º triage*: P2 / T2, constantes y Glasgow. Pasa a *pendiente de evacuación*.
3. *Solicitar traslado*: propone **SVB** porque es amarilla (para rojo o azul propondría SVA). Confirma.
   La víctima queda «Traslado solicitado».
4. **Alta in situ:** abre **TASSICA-2-1008** (verde, C3) → *Alta in situ*. La víctima sale del PSA, libera la
   cama y la pantalla vuelve a la lista.

## 6. CCU asigna el hospital (2 min) · `ccu`

1. En la pantalla del CCU **salta la alarma** con TASSICA-2-1002. Ya estaba esperando TASSICA-2-1000.
2. Abre **TASSICA-2-1002** → *Asignar hospital*. Cada hospital indica sus camas y camas UVI libres. Viene
   propuesto el que tiene más camas libres (para un rojo o azul, el que tiene más camas UVI libres). Confirma.
3. Haz lo mismo con **TASSICA-2-1000** y asígnale el **H. Gregorio Marañón**.

## 7. Evacuación asigna la ambulancia (2 min) · `evacuacion`

1. En *Asignar ambulancia* **salta la alarma** con las víctimas que ya tienen hospital: TASSICA-2-1002,
   TASSICA-2-1000 y TASSICA-2-1018.
2. Abre **TASSICA-2-1002**. Las ambulancias del tipo pedido (SVB) salen con sus plazas:
   - libres en la noria: «SVB 61 · 2 plazas», «SVB 62 · 2 plazas», «SVB 63 · 2 plazas»;
   - y las que ya llevan pacientes pero aún no han salido, por ejemplo «SVB 36 · 1/2 plazas ocupadas».
3. Elige **SVB 61**. La víctima pasa a «Ambulancia asignada».
4. **Dos pacientes en la misma ambulancia:** abre **TASSICA-2-1000** y elige también **SVB 61**, que ahora
   aparece como «SVB 61 · 1/2 plazas ocupadas». Una ambulancia lleva varios pacientes hasta llenar sus plazas,
   pero no tiene por qué ir llena.

## 8. Noria (3 min) · `noria`

1. **Avisos:** **salta la alarma**. Cada aviso muestra la ambulancia con **todos** sus pacientes: color,
   tarjeta, PSA, posición y hospital, por ejemplo:
   - **SVB 61** con TASSICA-2-1002 y TASSICA-2-1000;
   - **SVB 36** con TASSICA-2-1001 (B2 → H. Gregorio Marañón);
   - **UVI 28** con TASSICA-2-1010 (roja, B5);
   - UVI 33 y SVB 34.
2. En **SVB 61**, pulsa *Informada · enviada al PSA*: la noria avisa a la ambulancia de las dos tarjetas a la
   vez y la ambulancia pasa a *Hacia el PSA*. Haz lo mismo con **SVB 36**.
3. **Entrada de una ambulancia:** en *Entrada de ambulancia*, elige SVB, escribe `SVB 70` y deja 2 plazas (se
   pueden cambiar). Pasa a la lista de libres en la noria y ya se puede asignar.
4. Abajo: las ambulancias que van hacia el PSA (SVB 18, UVI 31, SVB 16, UVI 24), las que están trasladando, con
   *Vuelve a noria*, y el recuento de viajes y pacientes de cada una.

## 9. Salida hacia el hospital (2 min) · `evacuacion`

1. En *Pendientes de salida*, abre **TASSICA-2-1001** (SVB 36, «ambulancia en camino»).
2. La ventana **avisa**: «Quedan 1 plaza libre en SVB 36 y hay víctimas esperando ambulancia para
   H. Gregorio Marañón». Propone **TASSICA-2-1018**, ya marcada.
3. Pulsa **Añadir 1 y confirmar salida (2 pacientes)**: las dos salen juntas en la SVB 36. En el PC se mueven al
   hospital y la SVB 36 pasa a *Trasladando*.
   - *Confirmar salida sin añadirlos* sale solo con la suya.
   - *Cancelar (no cambia nada)*, la ✕, Esc o pulsar fuera cierran sin cambiar nada.
4. Abre **TASSICA-2-1002** (SVB 61). La ventana ofrece que **salgan también** los otros pacientes de la
   SVB 61 (TASSICA-2-1000). Confirma: salen los dos y la SVB 61 pasa a *Trasladando* cuando han salido todos.
5. En la noria, **SVB 36** → *Vuelve a noria*. Queda libre de nuevo, con «2 viajes».

## 10. Trazabilidad y cierre (2 min) · PC

1. En el puesto de mando, abre **TASSICA-2-1002** → *Historial*. Se ve cada paso, quién lo hizo, con qué
   función y a qué hora: alta, entrada al PSA, 2º triage, traslado solicitado, hospital asignado, ambulancia
   asignada, ambulancia hacia el PSA y salida.
2. **Admin** (botón en la cabecera): eventos (activar o concluir), PSA y camas, usuarios (función y PSA) y
   hospitales (GPS, camas y camas UVI). No se borra nada: se desactiva.
3. **Siguiente fase:** app instalable en Android e iOS con dictado sin conexión, informe final del incidente y
   gestión de recursos.

---

## Si algo falla

- **«Reconectando…» en la cabecera:** el tiempo real no conecta. Recarga la página. Si sigue, revisa el
  WebSocket de Apache (`/ws/`).
- **No salta la alarma:** toca la pantalla una vez (el navegador lo exige para el sonido) y comprueba que no
  está silenciada.
- **Cámara, micrófono o GPS no funcionan:** hace falta HTTPS sin avisos del certificado y permisos en el
  navegador.

## Repetir la demo

Los scripts SQL no vuelven atrás lo que ya se ha cambiado: solo añaden lo que falta. Para empezar de cero con
las mismas víctimas (en la Pi):

```bash
python manage.py simular_imv --victimas 40 --reset --confirmar-borrado
python manage.py shell -c "from tarjetas.models import Ambulancia; print(Ambulancia.objects.filter(evento__codigo='SIM-ATO').delete())"
python manage.py cargar_demo
```

Borra las tarjetas, su historial y las ambulancias del evento *Simulacro Atocha* (también las que se dieron de
entrada a mano, como la SVB 70), y `cargar_demo` las vuelve a crear como al principio. No toca otros eventos.
Los usuarios ya existen y conservan su clave: `cargar_demo` no la cambia.
