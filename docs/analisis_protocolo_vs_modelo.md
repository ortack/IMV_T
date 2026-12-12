# Protocolo IMV SUMMA 112 frente al modelo de datos de IMV_T

Fuentes: *Manual para el manejo de los IMV en la urgencia extrahospitalaria* (SUMMA 112) y la tarjeta de triaje Tassica (`anverso.jpg` / `reverso.jpg`).

## 1. Lo que dice el protocolo (resumen útil para la app)

**Flujo de la víctima**
Área de rescate → Zona de concentración de heridos (1er triage START, DUE/TES) → PSA: entrada con registro y filiación (TES), estabilización y 2º triage (médico, TRTS) → Área de evacuación (Responsable de Evacuación: filiación + recurso + hospital) → Hospital. Alternativas: alta in situ ("resuelto in situ") o exitus.

**Tarjeta de triaje (Tassica)**
- Categorías: EXITUS (negro), PRIORIDAD 0 (azul, expectante), PRIORIDAD I (rojo), PRIORIDAD II (amarillo), PRIORIDAD III (verde).
- 1er triage = START en 7 pasos (camina, respira tras abrir vía aérea, sin compatibilidad con supervivencia, FR > 30, pulso radial / relleno capilar > 2 s, no obedece órdenes, imposibilidad para caminar).
- Actuaciones inmediatas: control de hemorragias, abrir vía aérea, posición lateral, analgesia/valoración.
- Sexo (hombre/mujer) y grupo de edad (gestante, bebé, niño, adulto, anciano).
- Reverso: vía aérea, ventilación (FR, SpO2), circulatorio (TA, FC, pulsos), neurológico (GCS O/V/M, pupilas), lesiones en figura, medicación, advertencias, 2º triage, prioridad de evacuación, traslado, teléfono familiar, nombre.
- Número con código de barras tipo `TASSICA-2-0000`, repetido en las tiras de colores.

**Prioridades**: tratamiento P1/P2/P3, evacuación T1/T2/T3 (+ expectante).

**Roles (tarjetas de función)**
En foco: Jefe del Dispositivo Sanitario (1er médico, luego Jefe de Guardia), Mando de Triage (DUE), Responsable de Recursos (TES), Mando Médico del Área Asistencial, Responsable de Evacuación (DUE), Registro y Filiación (TES del MIR).
En SCU (Equipo Gestor del Incidente): médico, enfermero (camas y alerta a hospitales), locutores, operador.

**Evento**: nivel de activación 0-3 (≥ 10 víctimas = IMV), posibles varios focos, declaración y conclusión por el Jefe de Guardia, informe final con listado de pacientes e incidencias.

## 2. Diferencias con el modelo actual

| Tema | Modelo actual | Propuesta |
|---|---|---|
| Colores | VERDE, AMARILLO, ROJO, MORADO, NEGRO | VERDE, AMARILLO, ROJO, **AZUL** (Prioridad 0), NEGRO, como en la tarjeta |
| 1er triage | solo el color | guardar el paso START que decide el color y las actuaciones inmediatas; la app guía el START |
| Edad | número | añadir grupo de edad de la tarjeta (el número queda opcional) |
| Nº de tarjeta | texto libre | único por evento y legible por código de barras |
| Estados | PENDIENTE … ALTA LUGAR | TRIADO → EN_PSA → PENDIENTE_EVACUACION → EVACUADO → EN_HOSPITAL; además ALTA_IN_SITU y EXITUS |
| 2º triage | diagnóstico y tratamiento en texto | prioridad de tratamiento P1-P3, de evacuación T1-T3, constantes básicas (FR, SpO2, FC, TA, GCS) |
| Traslado | `traslada_por` texto | tipo de recurso (SVA/SVB/otros) + indicativo, hora salida y llegada |
| Roles | tabla `Roll` sin usuarios | grupos de Django con los roles del protocolo, asignados por evento |
| Historial | `__str__` roto, sin usuario | registro de cada cambio: quién, cuándo, qué, dónde |
| Evento | sin nivel ni estado | nivel 0-3, activo/concluido, horas de declaración y conclusión |

## 3. Fuera de alcance para la demo
Noria de ambulancias y gestión de recursos, búsqueda de camas hospitalarias, varios focos, NBQ, OCR de la tarjeta física.
