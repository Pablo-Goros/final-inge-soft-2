# Guía de estudio: Manuel (seguridad, firma, validación y vistas 4+1)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[mateo.md](mateo.md) y [lucas.md](lucas.md).

## 0. Base común (la sabe todo el equipo)

- [ ] Sistema: teleconsulta bajo demanda en Argentina, 1 paciente y 1 médico por
      consulta, sin grabación, datos clínicos en el país, nube pública solo IaaS.
- [ ] Carga: 700.000 consultas/año, 10 min de media, pico de **200 activas**
      (≈13,3 de promedio calendario). Cola: 1.000 pedidos/h con esperas de
      5/10/15 min dan 83/167/250 personas (ley de Little).
- [ ] Dos núcleos (AMBA y Córdoba), cada uno sostiene las 200 solo; testigo de
      quórum en Gran Mendoza.
- [ ] Núcleo clínico separado del plano de medios. El cliente usa tres
      conexiones: HTTPS con DPoP (clínica), WSS (señalización) y WebRTC (medios).
- [ ] Plazos: reserva 30 s · pedido desconectado 2 min · consulta en pausa 5 min ·
      saturación de medios 15 min · firma y observación diferida 24 h.
- [ ] Objetivos: boca a oído p95 ≤ 150 ms, jitter < 30 ms, sin congelamiento
      > 500 ms; recuperación de medios p95 ≤ 10 s y máximo 30 s ante la caída de
      un núcleo; RPO clínico 0.
- [ ] Orden de las 6 funciones y de los 10 atributos de calidad (ver
      `funcionalidad.tex` y `atributos-de-calidad.tex`).
- [ ] Qué dicen la introducción y la conclusión (qué se traduce de «cero
      fluctuación» y «protección absoluta», qué queda por medir).
- [ ] Colores C4: azul núcleo, verde medios, violeta zonas restringidas, gris
      punteado externos, línea gruesa = audio/video.
- [ ] Alcance: un acompañante presencial puede compartir el dispositivo del
      paciente; la farmacia dispensa y registra por fuera; no reemplaza la HC de
      otros efectores. Emergencias: el cliente muestra los contactos locales
      (cargados antes de la llamada) y el médico puede indicar derivación; el
      despacho es de los servicios locales; protocolo a validar por jurisdicción.
- [ ] Tareas de todo el equipo: carátula, índice, bibliografía, revisión final y
      PDF; cada persona le pasa a Lucas de 3 a 5 supuestos y riesgos de su
      bloque.

## 1. Tus secciones del informe

| Sección | Archivo |
|---|---|
| Atributos de calidad (los 10) | `atributos-de-calidad.tex` |
| Vista lógica (4+1) | `arquitectura.tex` §Vista lógica |
| Seguridad: identidad y control de acceso | `arquitectura.tex` |
| Seguridad: protección del tráfico | `arquitectura.tex` |
| Seguridad: modelo de amenazas | `arquitectura.tex` |
| Seguridad: custodia de claves y firma de recetas | `arquitectura.tex` |
| Registro y validación de recetas: portal y validación (no el registro) | `arquitectura.tex` |
| Marco regulatorio y condiciones de puesta en producción | `arquitectura.tex` |
| Punto crítico: caída del prestador de firma digital | `puntos-criticos.tex` |
| Validación de firma en farmacias (flujo, tabla de resultados, fallas) | `arquitectura.tex` §Recetas |
| Aprobación de las secuencias de todos (vistas de procesos y escenarios) | `puntos-criticos.tex` |

## 2. Identidad y control de acceso

- [ ] **Alta:** Mi Argentina o RENAPER una vez + credencial local después
      (passkey preferida, TOTP alternativa). Descartadas: alta enteramente
      local; Mi Argentina en cada ingreso (dependencia de disponibilidad).
- [ ] Profesionales: MFA + matrícula en REFEPS. Farmacias: cuenta individual,
      WebAuthn, vinculada a establecimiento REFES. Descartados: TOTP
      (capturable en sitio falso) y certificados por equipo.
- [ ] **Acceso al historial:** permiso por consulta evaluado en el mismo servicio
      (token firmado + prueba DPoP + OPA con reglas Rego en el proceso).
      Descartados: rol de médico solo; motor remoto (una llamada por decisión).
- [ ] Ciclo del permiso: reserva habilita llamada; **confirmación** habilita la
      lectura; el cierre lo revoca; 24 h para firmar el documento pendiente o
      registrar observación diferida, cada permiso limitado a su tarea. Sin
      lectura fuera de consulta, ni siquiera por urgencia.
- [ ] Qué pasa si cae Keycloak (validación local del token).
- [ ] **Auditoría:** registro en la misma transacción + lotes sellados con árbol
      de Merkle + raíz firmada en *bucket* WORM de Ceph RGW del otro sitio
      (Object Lock *compliance*, credenciales independientes). Descartadas:
      tabla común, cadena de hashes por operación (contención en la cabecera).
- [ ] Lectura degradada (base en solo lectura): médico asignado, permiso vigente,
      2 de 3 réplicas locales de JetStream confirman la auditoría antes de
      entregar; aviso de hasta cuándo está actualizada la copia.
- [ ] Límites: sello solo detecta alteraciones posteriores; si cae el sitio
      operativo antes de replicar, puede perderse el evento.
- [ ] Revocación: cierre de los WSS en < 1 s; token del farmacéutico 5 min.

## 3. Protección del tráfico

- [ ] **SFrame** por cuadro de extremo a extremo + DTLS-SRTP por tramo; sin
      grabación. Descartado: solo DTLS-SRTP (el SFU lee) o directo entre
      dispositivos (cambia la topología).
- [ ] **MLS** para acordar claves; la señalización solo transporta mensajes y no
      puede agregar miembros; cada extremo verifica el certificado del otro y
      que corresponda al paciente o al médico asignado. Descartadas: clave por
      sala en el servidor, rotación fija o en cada corte.
- [ ] Cuándo se conservan las claves (mismo estado, dispositivos autorizados,
      dentro del plazo) y cuándo se re-acuerdan (pierde estado, cambia el
      dispositivo, cambia la autorización).
- [ ] Servicios internos: **mTLS** con TLS 1.3 y **OpenBao PKI** (autoridades
      separadas para servicios y para dispositivos de medios; raíz fuera de
      línea). Descartada: malla de servicios.
- [ ] **WireGuard** entre AMBA y Córdoba por rutas independientes.
- [ ] Metadatos: métricas agregadas 90 días; registro restringido por incidente
      7 días; IP solo en el ingreso de señalización; SFU y TURN no la guardan.
- [ ] Límites: dispositivo comprometido, tamaño y tiempos de paquetes, DTX, sin
      indicador de nivel de audio; certificados que vencen si OpenBao no emite
      (renovación con anticipación).
- [ ] Coordinar con Mateo el cifrado de la llamada y el rechazo de clientes
      incompatibles.

## 4. Modelo de amenazas
- [ ] Activos y límites de confianza (Internet → señalización/TURN/DMZ →
      servicios → datos; dispositivos, bus y certificadores como dominios
      separados).
- [ ] Las 7 filas: intermediario/TURN/SFU, señalización comprometida, cuenta o
      dispositivo robado, QR/PDF/receta falsificada, estudio malicioso,
      credencial de servicio, agotamiento; control, ensayo y riesgo residual de
      cada una.

## 5. Custodia de claves y firma de recetas

- [ ] Flujo: el médico confirma con WebAuthn; se vincula a la huella del PDF; se
      guarda el pedido en los dos sitios; `firma` revalida matrícula y pide la
      firma remota a un certificador licenciado; ensambla el PDF en la
      plataforma; el paciente recibe la receta cuando la emisión está en los
      dos sitios.
- [ ] **Firma del médico:** dos certificadores remotos. Descartados: token
      físico; custodiar las claves del médico en el HSM de la plataforma
      (demostrar control exclusivo).
- [ ] **Claves de plataforma:** HSM (2 por sitio, claves separadas por uso: AC
      intermedias, tokens de consulta, raíces de auditoría) + OpenBao para
      secretos y credenciales de corta duración; OpenBao se desbloquea con el
      HSM. Descartados: solo HSM, solo OpenBao.
- [ ] **Evidencia de revocación** incorporada al emitir: PAdES B-LT (+ B-LTA con
      sellos de archivo); OCSP, CRL en caché si la política lo admite; B-T solo
      si la política lo autoriza. Descartada: consultar en cada presentación.
- [ ] Qué exige a los certificadores: API para firmar la huella, consultar estado
      por identificador y recuperar la firma.
- [ ] **Punto crítico:** respuesta perdida → recuperar el estado del trámite
      antes de usar el respaldo (no duplicar la firma); segundo certificador
      solo si nunca se envió o se confirmó fin sin firma; receta pendiente 24 h;
      estados *Vencida sin emitir* y *Firma en verificación*; cortacircuitos;
      fallas con el acuse remoto faltante.
- [ ] Riesgo: caen los dos certificadores (el médico puede cerrar, firma en 24 h).

## 6. Validación de recetas en farmacias

- [ ] **Cómo se presenta la receta:** Q2 QR con CUIR + hash del PDF (elegida).
      Descartadas: Q1 subir el PDF (mayor superficie de ataque, un PDF
      reguardado deja de validar), Q3 API con cada software de farmacia.
- [ ] **Alcance:** solo verificar (portal de solo lectura salvo auditoría); la
      farmacia dispensa y registra. Costo: doble dispensa posible (se mitiga con
      aviso al paciente y verificación del DNI del portador en controlados).
- [ ] Verificar firma además del estado: por qué (una alteración del registro no
      pasa inadvertida) y costo (≈ 300 ms, supuesto).
- [ ] **Librería PAdES:** EU DSS 6.4 (LGPL-2.1) + PDFBox. Descartadas: pyHanko
      (otro runtime; solo CI), iText (AGPL), PDFBox + BouncyCastle propios.
- [ ] Verificación dentro del proceso con *bulkhead* y límites (1 MB, 4 págs.,
      4 revisiones, 3 firmas, sin JS/XFA/adjuntos, 2 s); por qué no un pool de
      procesos aislados.
- [ ] Rol `validacion`: sin permisos directos; tres funciones `SECURITY DEFINER`
      (`consultar_por_hash`, `consultar_por_cuir_y_dni`, `validar`).
- [ ] «Hash primero»: sin hash registrado no se abre ningún PDF.
- [ ] Respaldo manual: CUIR + DNI (hash del DNI); misma respuesta que receta
      inexistente.
- [ ] Reglas por jurisdicción como datos versionados en paquete firmado (clave en
      un *slot* propio del HSM, dos aprobaciones de *compliance*), no un motor de
      reglas; OPA queda para autorización.
- [ ] SPA en Svelte 5 + TypeScript: por qué (no HTML en servidor, no JS sin
      framework, no React/Vue), CSP estricta, lector 2D USB en modo teclado,
      cámara con `@zxing/browser`, caracteres neutros en el QR.
- [ ] Flujo de 7 pasos y las seis respuestas: *Vigente*, *Anulada o vencida*,
      *Firma digital verificada · Vigencia sin confirmar*, *Vigencia sin
      confirmar*, *No emitida*, *Validación rechazada*.
- [ ] Fallas (10 filas), verificación (11 pruebas), debilidades (código de
      terceros en el proceso, anclajes de la AC Raíz a mano, perfil de carga del
      portal sin medir, preguntas legales).
- [ ] Objetivo «al instante»: p95 < 2 s del escaneo al resultado (a 120
      validaciones/min con un sitio).

## 7. Marco regulatorio (5 párrafos)
- [ ] Datos personales y acceso a la historia clínica (Ley 25.326).
- [ ] Derechos del paciente y custodia (Ley 26.529: 10 años, copia autenticada en
      48 h, inalterabilidad).
- [ ] Receta electrónica y firma digital (Leyes 27.553 y 25.506).
- [ ] Registro e interoperabilidad de la receta: ReNaPDiS, CUIR, repositorio,
      índice nacional, acceso de cualquier farmacia habilitada, mínimo 3 años,
      habilitación REFEPS para subtipos restringidos.
- [ ] Condiciones de alta: ensayar con el entorno oficial; bloquear tipos de
      receta cuya habilitación no se pueda verificar; libro recetario digital a
      cargo del director técnico.

## 8. Vistas 4+1 que armás
- [ ] **Lógica:** responsabilidades de atención, HC, recetas y estudios; la
      autorización se comprueba donde se entregan los datos; auditoría con la
      operación.
- [ ] **Desarrollo** (la explica Pablo, la cruzás con C4).
- [ ] **Física** (con los servidores, protocolos y zonas que te pasa Pablo).
- [ ] **Procesos y escenarios:** las secuencias de los puntos críticos de todos;
      verificar que nombres de componentes y estados coincidan con las
      decisiones y la plantilla.

## 9. Atributos, riesgos, supuestos y trade-offs
- [ ] Atributos que lideras: Seguridad y Auditabilidad (y los umbrales de los
      10, que editás).
- [ ] Riesgos de seguridad (5): misma receta en dos farmacias; caen los dos
      certificadores; vulnerabilidad en DSS/PDFBox; dispositivo comprometido;
      pérdida del evento de lectura degradada.
- [ ] Supuestos/pendientes: clientes con SFrame y MLS; acceso a RENAPER/Mi
      Argentina, REFEPS y REFES; margen de renovación de certificados;
      costo PAdES; perfil del portal; lector QR; firma remota; integración Java.
- [ ] Trade-offs: confidencialidad sobre continuidad (compartido con Mateo);
      continuidad de la atención sobre inmediatez de la receta (con Lucas).

## 10. Preguntas que te van a hacer
1. ¿Quién puede leer la llamada? ¿Y los metadatos?
2. ¿Qué pasa si un médico pide el historial de un paciente que no es suyo, o
   por urgencia?
3. ¿Cómo sabés que una receta no fue alterada? ¿Y si se alteró el registro?
4. ¿Por qué QR y no subir el PDF? ¿Y si el QR no se lee?
5. ¿Qué pasa si el certificador no contesta después de firmar?
6. ¿Para qué el HSM si ya está OpenBao?
7. ¿Cómo se detecta un administrador que modifica la historia?
8. ¿Qué exige la ley para entregar una copia de la historia?
