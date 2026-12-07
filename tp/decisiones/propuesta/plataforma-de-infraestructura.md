# Plataforma de infraestructura

## Contexto

Esta decisión define el tipo de infraestructura en el que corre cada plano
del sistema:

- **Medios:** señalización, SFU y TURN.
- **Núcleo clínico:** historia clínica, registro de recetas y estudios.
- **Identidad y auditoría.**
- **Custodia de claves.**

Cuántos sitios hay y en qué modo opera cada uno se resuelve en
[despliegue geográfico y continuidad](despliegue-geografico-y-continuidad.md).

### Requisitos y restricciones que la motivan

- **Cero fluctuación, protección absoluta del tráfico y operación continua
  "ante cualquier eventualidad o fallas en zonas remotas"** en una plataforma
  **nacional** (PR-001, p. 2).
- **Solo IaaS:** si se usa nube pública, un servicio gestionado o privativo
  del proveedor implica reprobación automática (PR-001, p. 1; reiterado en
  PR-010).
- **Antecedentes de la cátedra:**
  - PR-005 penalizó dejar ambiguo por dónde pasa el tráfico y quién balancea.
  - PR-007 penalizó no cuantificar la disponibilidad y presentar una vista
    física que no mapea sistemas a hardware.
  - PR-003 (Liquidación de Haberes) eligió colocation con sala cofre por la
    sensibilidad de los datos, con un HSM por PKCS#11. Ese informe señala el
    SLA con el datacenter como el punto crítico (PR-003, §4.2.1).

### Hechos de base

Todos son conocimiento general y hay que verificarlos antes de la entrega.

- **Hiperescaladores:** no tienen una región completa en Argentina. Las más
  cercanas están en São Paulo y Santiago, con un RTT de unos 25–40 ms desde
  Buenos Aires.
- **AWS Local Zone en Buenos Aires:** tiene una sola zona y un catálogo
  reducido (VM, disco de bloque, red virtual). Depende del plano de control
  de la región padre.
- **Costo del egreso:** la IaaS factura el egreso por GB (≈ USD 0,08–0,15 en
  Sudamérica). En colocation, el tránsito se contrata con un compromiso por
  Mbps.
- **Ley 25.326:**
  - Los datos de salud son sensibles (arts. 2 y 7).
  - El art. 12 prohíbe transferirlos a países sin protección adecuada.
    Brasil y Chile no figuran en la Disposición DNPDP 60/2016.
  - El tratamiento no exige persistencia, así que un SFU que descifra
    DTLS-SRTP en el exterior es un tratamiento en el exterior.
- **Otras leyes:**
  - Ley 26.529: hace al custodio de la historia clínica responsable de su
    integridad.
  - CLOUD Act: alcanza a los proveedores con casa matriz en EE. UU.
- **HSM:** un HSM gestionado (CloudHSM, KMS) implica reprobación. Un HSM
  físico propio solo puede instalarse en un rack propio.
- **Conectividad nacional:** CABASE tiene IXP en varias provincias, y ARSAT
  opera un datacenter en Benavídez y la REFEFO.

### Supuesto de carga

A validar con el equipo.

- **Pico:** 10.000 consultas simultáneas, 1 a 1 por SFU
  ([topología](topologia-de-transmision-de-video.md)).
- **Egreso por consulta:** con video HD a ≈ 2,5 Mbps por sentido, el SFU
  emite ≈ 5 Mbps por consulta, unos **50 Gbps** en el pico.
- **Volumen mensual:** con 2 M consultas de 20 min por mes, el egreso es de
  unos **1,5 PB/mes**.
- **Costo:** a USD 0,10/GB son **≈ USD 150 k/mes** si todo el video sale de
  IaaS.

El costo y la latencia los domina el plano de medios. La normativa y la
custodia los domina el plano de datos. Por eso la plataforma se decide por
plano.

## Alternativas

### A. IaaS pública única (São Paulo o Santiago, más la Local Zone de Buenos Aires)

- **Ventajas:**
  - Elasticidad inmediata, con varias zonas de disponibilidad.
  - Sin capital inicial.
  - Un solo modelo operativo.
- **Desventajas:**
  - El video entre dos argentinos sale del país: dos usuarios en Córdoba
    suman ≈ 60–80 ms de RTT.
  - Un corte de los enlaces internacionales o una caída regional deja sin
    servicio a todo el país.
  - Es el esquema de egreso más caro.
  - No admite HSM propio.
  - La historia clínica queda fuera del país.
  - Tiene la mayor superficie para colar un servicio gestionado (ALB,
    Route 53, NAT gateway).

### B. Solo colocation nacional (2–3 datacenters)

- **Ventajas:**
  - Latencia mínima y *peering* local.
  - Costo de tránsito plano y predecible.
  - Admite HSM físico.
  - Los datos quedan en el país.
  - Sin proveedor de nube, el riesgo de usar un servicio gestionado es cero.
  - El informe de Liquidación de Haberes eligió colocation para alojar
    datos sensibles y señaló el SLA con el operador como condición para
    la continuidad (PR-003, §4.2.1).
- **Desventajas:**
  - No hay elasticidad: hay que comprar para el pico más un margen N+1 por
    sitio, con plazos de compra de semanas o meses.
  - Un tercer sitio solo para el quórum es caro.
  - Implica más operación física.
  - Un pico imprevisto (epidemia, catástrofe) satura el plano de medios.

### C. Híbrido: núcleo y medios base en colocation nacional, más IaaS acotada

- **Colocation nacional:**
  - El núcleo sensible va en colocation nacional.
  - La capacidad base de medios va en esos sitios y en nodos de borde
    provinciales.
- **IaaS:** para el desborde de SFU/TURN, con la opción de alojar el
  testigo de quórum si no es viable ubicarlo en un sitio nacional independiente.
- **Ventajas:**
  - Latencia y costo de B en el caso base.
  - Elasticidad de IaaS para absorber picos de demanda de medios, incluso
    si coinciden con la caída de un sitio.
  - Un sitio independiente puede alojar el testigo de quórum en una VM,
    sin agregar una tercera réplica clínica.
  - El HSM y los datos quedan en el país.
  - La superficie de nube pública se reduce a un inventario corto.
- **Desventajas:**
  - Hay dos modelos operativos.
  - Hacen falta túneles propios entre la IaaS y la colocation.
  - El desborde solo sirve si la imagen del SFU está probada.

### D. Dos proveedores IaaS

- **Ventajas:** independencia ante la falla de un proveedor.
- **Desventajas:**
  - No resuelve la latencia, la residencia de datos, el HSM ni la
    dependencia de los enlaces internacionales.
  - Duplica la superficie de servicio gestionado y la operación.
- Descartada.

### E. On-premise propio

- **Desventajas:** no aporta nada sobre B y exige construir y operar el
  edificio, la energía y la climatización.
- Descartada. ARSAT puede ser uno de los sitios de colocation.

### Variante: IaaS con región en Argentina

Algún proveedor podría tener una región local (a verificar). Tendría una sola
región y el HSM seguiría siendo gestionado. No sirve como base; se admite como
destino del desborde, igual que la Local Zone de Buenos Aires.

## Elección

**Opción C. Arquitectura híbrida con colocation nacional e IaaS acotada.**
La nube aporta capacidad para absorber picos de videollamadas. La
capacidad nacional sostiene la operación habitual y la recuperación de
las consultas en curso dentro de la carga prevista para esa contingencia.

- **Colocation nacional.** En dos centros de datos de operadores distintos
  se alojan la historia clínica, las recetas, los estudios, la identidad,
  la auditoría y la custodia de claves de plataforma (PKI, HSM y OpenBao).
  También corren la señalización y parte de la capacidad base de SFU/TURN.
- **Bordes provinciales.** Completan la capacidad base de SFU/TURN para
  reducir el tiempo de ida y vuelta entre los participantes y su servidor
  de medios. La ubicación y el número de nodos se definen en
  [despliegue geográfico y continuidad](despliegue-geografico-y-continuidad.md).
- **IaaS.** Aloja SFU/TURN de desborde y, como alternativa de ubicación,
  el testigo de quórum de etcd. Se usan VM, discos de bloque, red virtual,
  IP públicas y grupos de seguridad. Los nodos usan credenciales efímeras
  limitadas al propio nodo. Los datos clínicos persistentes y las claves
  del HSM se conservan en los sitios nacionales. El software se opera de
  forma propia, según la restricción de IaaS (PR-001, p. 1).

### Capacidad de medios y admisión en picos

La capacidad nacional cubre la demanda habitual y reserva margen para
recuperar consultas en curso ante la caída de un sitio. Los SFU/TURN en
IaaS absorben los picos de demanda, incluso si el pico coincide con esa
caída. Se solicita el alta del desborde antes de que se agote la capacidad
nacional, con margen para el tiempo de arranque. Si el desborde todavía
no está disponible o resulta insuficiente, se preservan las consultas
activas, se da prioridad a sus reconexiones y los nuevos ingresos quedan
en espera hasta que haya capacidad.

La reserva nacional, el umbral de activación y el tiempo tolerable de
espera quedan por validar con el perfil de carga y los objetivos de
[despliegue y continuidad](despliegue-geografico-y-continuidad.md).

### Ubicación, cifrado y quórum

- **Orden de asignación de medios.** Se prioriza el borde, luego el núcleo
  nacional disponible y, si hace falta desborde, primero la IaaS nacional.
  Para usar un SFU del exterior, ambos clientes deben confirmar que el
  cifrado de medios de extremo a extremo está activo, como prevé la
  [topología de video](topologia-de-transmision-de-video.md). El uso en el
  exterior queda sujeto a la revisión de metadatos y condiciones con el
  proveedor que contempla la [protección del tráfico](proteccion-del-trafico.md).
- **Cercanía de los nodos.** Se toma como supuesto un RTT p95 de hasta 40 ms
  entre cliente y SFU nacional y de hasta 80 ms en desborde. Si las sondas
  de una región superan el umbral nacional, se evalúa agregar un nodo de
  borde. La demora boca a oído se mide por separado en
  [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md).
- **Testigo de quórum.** Se prefiere ubicarlo en un sitio nacional
  independiente de los dos núcleos, con Cuyo como ubicación candidata.
  Si ese sitio no es viable, se evalúa una VM en una región IaaS del
  exterior con independencia de fallas respecto de los dos núcleos. El
  testigo participa en las votaciones de etcd y usa mTLS y un túnel
  propio. No aloja PostgreSQL ni almacena información clínica.
- **Pérdida de quórum.** Si cae un sitio núcleo y el sobreviviente pierde
  acceso al testigo, la base queda en solo lectura y se rechaza la
  dispensa. Esta concesión protege la consistencia de las recetas. El
  comportamiento por operación se detalla en
  [despliegue geográfico y continuidad](despliegue-geografico-y-continuidad.md).

## Justificación

- **Disponibilidad:**
  - La capacidad nacional sostiene la operación habitual ante una caída
    del proveedor IaaS. Con demanda por encima de la capacidad disponible,
    la política de admisión protege las consultas en curso (PR-001, p. 2).
  - Dos operadores de colocation distintos evitan un dominio de falla común
    de energía, tránsito o contrato.
- **Rendimiento.** En operación habitual, el video se cursa dentro del
  país. El *peering* en las IXP regionales y los nodos de borde acortan el
  tramo a las zonas remotas.
- **Costo:** en el caso base, el egreso masivo sale por tránsito con
  compromiso en lugar de facturarse por GB. Medido con el supuesto de carga,
  esto evita la mayor parte de los ≈ USD 150 k/mes.
- **Seguridad y cumplimiento:**
  - Los datos sensibles, la historia clínica y las claves quedan en el país
    y en hardware propio (Leyes 25.326 y 26.529).
  - El HSM físico queda disponible para la
    [custodia de claves](custodia-de-claves-y-firma-de-recetas.md).
- **Riesgo de reprobación:** el núcleo no toca la nube pública. La nube se
  reduce a una lista cerrada de tipos de recurso, verificable automáticamente
  (PR-001, p. 1).

## Consecuencias

- **Dos modelos operativos.** Se mitiga con la misma automatización para
  colocation e IaaS: imagen de SO `mkosi` idéntica, Ansible y OpenTofu (Terraform y Packer
  tienen licencia BSL; ver [orquestación](orquestacion-y-despliegue.md)). Esto
  condiciona la [orquestación y el despliegue](orquestacion-y-despliegue.md):
  el SFU/TURN debe desplegarse igual en bare metal y en una VM de IaaS.
- **Enlaces entre IaaS y colocation:** túneles WireGuard/IPsec propios, no
  VPN gestionada. El detalle queda en la
  [protección del tráfico](proteccion-del-trafico.md).
- **Despliegue geográfico.** La
  [decisión correspondiente](despliegue-geografico-y-continuidad.md) define
  tres cosas:
  - los sitios de colocation y sus operadores;
  - qué nodos de borde provinciales hay, según el criterio de RTT;
  - dónde va el testigo de quórum.
- **Asignación de SFU.** El orquestador de la
  [asignación de servidores de medios](asignacion-de-servidores-de-medios.md)
  debe:
  - distinguir la capacidad nacional de la de desborde y preferir la
    nacional;
  - no asignar un SFU fuera del país a una sala sin E2EE.
- **Ingreso.** Se opera PowerDNS con GeoIP para DNS y HAProxy para balanceo
  de capa 7, de acuerdo con la propuesta de
  [balanceo de señalización](balanceo-de-senalizacion.md) y la restricción
  de IaaS (PR-001, p. 1).
- **Persistencia.** La pérdida de quórum pone la base en solo lectura. La
  [historia clínica](historia-clinica-alcance-y-persistencia.md) y el
  [registro de recetas](registro-y-validacion-de-recetas.md) deben definir su
  comportamiento en ese modo.
- **Operación física:** reemplazo de hardware, *remote hands* y SLA de cada
  datacenter con energía, climatización y tránsito redundantes (PR-003,
  §4.2.1).
- **Revisión:** si las mediciones de un año muestran que el desborde se usa
  menos del 1 % del tiempo y nunca fue crítico, se evalúa eliminar la IaaS
  para simplificar la operación.

## Verificación

| Qué | Umbral | Origen |
|---|---|---|
| RTT p95 cliente → SFU asignado desde capitales provinciales (sondas en ISP regionales) | ≤ 40 ms con capacidad nacional; ≤ 80 ms en desborde | supuesto derivado del reparto de ITU-T G.114 (conocimiento general) |
| Fracción mensual del egreso de medios servida desde IaaS | ≤ 10 % | supuesto (control de costo) |
| Tiempo de alta de un SFU de desborde (de la imagen a la sala asignable) | ≤ 5 min | supuesto |
| Simulacro de corte de los enlaces internacionales con carga habitual | 0 consultas activas en servidores nacionales interrumpidas por el corte. Si el testigo es externo, se registra la pérdida del voto y se comprueba el quórum | derivado de PR-001, p. 2 y de la elección |
| Pico de medios con desborde disponible | El alta se solicita antes de agotar la capacidad nacional. Los nuevos ingresos se asignan al desborde una vez listo | regla de la elección |
| Pico de medios con IaaS demorada o indisponible | 0 consultas en curso interrumpidas por admitir nuevas. Al agotarse la capacidad de admisión, los nuevos ingresos quedan en espera | regla de la elección |
| Caída de un colocation en hora pico con IaaS indisponible | Se prueba la recuperación de consultas en la reserva nacional y se mide el tiempo de reconexión. Las nuevas esperan cuando se agota el margen de admisión | regla de la elección. Objetivos en despliegue y continuidad |
| Política en CI sobre el plan de OpenTofu: rechaza cualquier recurso IaaS fuera de la lista (VM, disco de bloque, red virtual, IP pública, grupo de seguridad) | 0 recursos fuera de la lista | PR-001, p. 1 |
| Escaneo de volúmenes IaaS en busca de datos clínicos | 0 | regla de la elección |
| Escaneo de VMs en IaaS en busca de material del HSM, claves privadas de plataforma o credenciales de larga vida o de alcance mayor que el nodo | 0 | regla de la elección |
| Salas con SFU fuera de Argentina sin E2EE activa | 0 | regla de la elección |
