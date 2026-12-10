# Guía de estudio: Manuel (seguridad, firma, validación y vistas 4+1)

Esta guía lista **qué tenés que saber** para defender tu bloque. No resume el
informe: te dice dónde mirar (`tp/latex/secciones/…`) y qué preguntas tenés que
poder contestar sin leer. Cada ítem es una casilla: marcala cuando puedas
explicarlo en voz alta, con las alternativas descartadas y el motivo.

Las otras tres guías están en esta carpeta: [pablo.md](pablo.md),
[mateo.md](mateo.md) y [lucas.md](lucas.md).

## 0. Base común (la sabe todo el equipo)

- [ ] Teleconsulta bajo demanda en Argentina. Un paciente y un médico por
      consulta, sin grabación. Los datos clínicos persisten en el país y, si
      se usa nube pública, es IaaS para el desborde de medios.
- [ ] Carga de diseño: 700.000 consultas/año, 10 min de media y **200 activas**
      en el pico. Son unas 13,3 activas en promedio calendario. Con 1.000
      pedidos/h, esperas medias de 5/10/15 min implican 83/167/250 en cola.
- [ ] Dos núcleos activos, AMBA y Córdoba, con capacidad propia de 200 cada
      uno. Gran Mendoza es la ubicación elegida para el testigo, sujeto a
      comprobar la independencia del establecimiento y sus rutas.
- [ ] Tres conexiones: HTTPS con DPoP para datos clínicos, WSS para
      señalización y WebRTC para medios. La llamada puede seguir si se pierde
      el control y los medios permanecen sanos.
- [ ] Plazos que hay que distinguir: 30 s de reserva, 2 min para conservar la
      antigüedad del pedido desconectado, 5 min para retomar con el médico
      asignado, 15 min de espera por saturación y 24 h después del cierre
      para la observación diferida o la firma pendiente.
- [ ] Perfil nominal: 720p30, al menos 2,5 Mbps por sentido y RTT de hasta
      40 ms por tramo al SFU. Boca a oído p95 ≤ 150 ms, jitter < 30 ms y
      ningún congelamiento > 500 ms por consulta.
- [ ] Disponibilidad: 99,95 % mensual de reservas elegibles con medios
      cifrados en ambos sentidos dentro de 30 s desde la reserva. Desde el
      primer intento se propone 99 % de pedidos elegibles con medios en
      15 min, con hasta 1.000 pedidos/h y dotación acorde. Los pedidos que
      no se reservan también cuentan. Recuperación de medios tras perder
      un núcleo: p95 ≤ 10 s, máximo 30 s. RPO 0 para las escrituras clínicas
      confirmadas ante la pérdida de un sitio.
- [ ] Seis funciones en orden: videollamada, historia clínica, emisión de
      recetas, validación en farmacias, estudios e identidad. Atributos:
      seguridad, disponibilidad, rendimiento, tolerancia a fallas,
      confiabilidad, auditabilidad, escalabilidad, interoperabilidad,
      usabilidad y mantenibilidad.
- [ ] Alcance: un acompañante puede compartir el dispositivo del paciente.
      La farmacia valida en el portal y registra la dispensa en su sistema.
      La plataforma conserva su historia y consulta la Red Nacional con
      autorización. Si hay una emergencia, orienta y deriva. Los servicios
      locales despachan y atienden.
- [ ] Para la defensa, explicar qué condiciones convierten «cero fluctuación»
      y «protección absoluta» en objetivos observables, y qué falta medir
      antes del alta operativa.

## 1. Tus secciones del informe

| Sección | Archivo |
|---|---|
| Atributos de calidad (los 10) | `atributos-de-calidad.tex` |
| Vista lógica (4+1) | `arquitectura.tex` §Vista lógica |
| Vista de desarrollo (4+1) | `arquitectura.tex` §Vista de desarrollo |
| Diagramas de despliegue (vista física de 4+1) | `vista-fisica.tex` |
| Seguridad: identidad y control de acceso | `arquitectura.tex` |
| Seguridad: protección del tráfico | `arquitectura.tex` |
| Seguridad: modelo de amenazas | `arquitectura.tex` |
| Seguridad: custodia de claves y firma de recetas | `arquitectura.tex` |
| Registro y validación de recetas: portal, flujo, resultados y ensayos | `arquitectura.tex` §Registro y validación de recetas |
| Marco regulatorio y condiciones de puesta en producción | `arquitectura.tex` |
| Punto crítico: caída del prestador de firma digital | `puntos-criticos.tex` |
| Revisión de secuencias (vistas de procesos y escenarios) | `puntos-criticos.tex` |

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
- [ ] Antes de confirmar, el médico puede cargar los recursos estáticos del
      visor. El servidor prepara los estudios, pero entrega informes,
      imágenes, manifiestos y URL firmadas solo tras autorizar su apertura.
- [ ] Qué pasa si cae Keycloak (validación local del token).
- [ ] **Auditoría:** registro en la misma transacción, árbol de Merkle por
      lote, raíz enlazada con la anterior y firmada en un *bucket* WORM de
      Ceph RGW del otro sitio (Object Lock *compliance*, credenciales
      independientes). Descartadas:
      tabla común, cadena de hashes por operación (contención en la cabecera).
- [ ] Lectura degradada (base en solo lectura): médico asignado, permiso vigente,
      2 de 3 réplicas locales de JetStream confirman la auditoría antes de
      entregar; aviso de hasta cuándo está actualizada la copia.
- [ ] Límites: sello solo detecta alteraciones posteriores; si cae el sitio
      operativo antes de replicar, puede perderse el evento.
- [ ] Revocación: cierre de los WSS de la consulta en < 1 s. Distinguir
      revocar la autorización de cerrar el transporte o esperar que expire
      el token.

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
- [ ] Filas para repasar: intermediario/TURN/SFU, señalización comprometida, cuenta o
      dispositivo robado, QR/PDF/receta falsificada, estudio malicioso,
      credencial de servicio, agotamiento; control, ensayo y riesgo residual de
      cada una.

## 5. Custodia de claves y firma de recetas

- [ ] Flujo: el médico confirma con WebAuthn; se vincula a la huella del PDF; se
      guarda el pedido en los dos sitios; `firma` revalida matrícula y pide la
      firma remota a un certificador licenciado; ensambla el PDF en la
      plataforma; el paciente recibe la receta cuando la emisión está en los
      dos sitios.
- [ ] **Firma del médico:** certificador remoto licenciado y un segundo
      certificador con habilitación independiente del médico. Descartados: token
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
- [ ] Si fallan ambos certificadores, el médico puede cerrar la consulta.
      Las 24 h son el plazo para firmar con el permiso acotado. Un trámite
      enviado a tiempo puede seguir en verificación hasta conciliarse.

## 6. Validación de recetas en farmacias

- [ ] **Cómo se presenta la receta:** QR con CUIR y SHA-256 del PDF
      custodiado. Subir un PDF abriría el proceso a archivos de terceros,
      y una API por software de farmacia multiplicaría las integraciones.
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
- [ ] El flujo y las seis respuestas: *Vigente*, *Anulada o vencida*,
      *Firma digital verificada · Vigencia sin confirmar*, *Vigencia sin
      confirmar*, *No emitida*, *Validación rechazada*.
- [ ] Separar firma válida y estado actualizado. Aunque la réplica tenga la
      receta, la vigencia se comprueba en el primario autorizado en la
      transacción que registra el resultado. Si falta la receta en una
      réplica atrasada y el primario es inaccesible, se informa *Vigencia sin
      confirmar*. Si se verifica la firma pero falta estado actualizado,
      se informa *Firma digital verificada · Vigencia sin confirmar*. El
      caso para defender es una anulación aún ausente de la réplica:
      con primario se informa *Anulada* y sin primario la firma puede
      comprobarse con vigencia sin confirmar.
- [ ] En modo degradado, la respuesta requiere dos acuses locales de
      JetStream. Si falta auditoría, se rechaza.
- [ ] Ensayos de hash, enumeración, evidencia, saturación y auditoría.
      Límites: bibliotecas de terceros en el proceso, mantenimiento de
      anclajes raíz y perfil de carga del portal todavía sin medir.
- [ ] Objetivo «al instante»: p95 < 2 s del escaneo al resultado (a 120
      validaciones/min con un sitio).

## 7. Marco regulatorio y condiciones de puesta en producción
- [ ] Datos de salud sensibles, finalidad del tratamiento, acceso autenticado,
      rectificación como asiento nuevo y autorización separada para el bus.
- [ ] Derechos del paciente y custodia: 10 años desde la última actuación,
      copia autenticada en 48 h salvo emergencia, integridad de los asientos.
- [ ] Firma digital de la receta: autoría, integridad y evidencia de
      certificado válido al firmar, emitido por un certificador licenciado.
- [ ] Registro e interoperabilidad de la receta: ReNaPDiS, CUIR, repositorio,
      índice nacional y acceso de cualquier farmacia habilitada ante un pedido
      de dispensa. Guarda mínima de 3 años para los subtipos archivados o
      restringidos. Estos últimos requieren habilitación específica en REFEPS.
- [ ] Condiciones de alta: ensayar con el entorno oficial; bloquear tipos de
      receta cuya habilitación no se pueda verificar; libro recetario digital a
      cargo del director técnico.

## 8. Vistas 4+1 que armás
- [ ] **Lógica:** responsabilidades de atención, HC, recetas y estudios; la
      autorización se comprueba donde se entregan los datos; auditoría con la
      operación.
- [ ] **Desarrollo:** una versión del núcleo, imágenes OCI por rol, imágenes
      reducidas para `validacion` y `firma`, CI, registro propio y promoción
      por digest con Quadlet. Cruzar componentes y nombres con C4 y el
      despliegue explicado por Pablo.
- [ ] **Física:** dos diagramas, sitios y enlaces nacionales por un lado,
      zonas, nodos y protocolos de un núcleo por el otro. Pablo defiende
      inventario y dimensionamiento.
- [ ] **Procesos y escenarios:** las secuencias de los puntos críticos de todos;
      explicar qué interacción cubre cada una y qué cambia cuando falla
      un participante, un servicio o un sitio.

## 9. Atributos, riesgos, supuestos y trade-offs
- [ ] Atributos que liderás: Seguridad y Auditabilidad (y los umbrales de los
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
9. ¿Qué muestra el portal si la firma es válida y la réplica aún dice
   «vigente» para una receta que se acaba de anular?
10. ¿Qué habilita la reserva y qué cambia cuando se confirma la consulta?
