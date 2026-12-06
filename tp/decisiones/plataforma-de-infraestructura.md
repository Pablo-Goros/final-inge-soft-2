# Plataforma de infraestructura

**Estado:** propuesta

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
  - Hay antecedente favorable en PR-003.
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
- **IaaS:** solo para el desborde de SFU/TURN y para el testigo de quórum.
- **Ventajas:**
  - Latencia y costo de B en el caso base.
  - Elasticidad de IaaS para picos y para cubrir la caída de un sitio.
  - El tercer votante de quórum cuesta solo unas VM chicas.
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

**Recomendada por el debate: C (híbrido).** Los dos arquitectos llegaron a C
por caminos distintos. El de rendimiento y operación la eligió por la
latencia, el costo del egreso y la continuidad ante un corte internacional.
El de seguridad y cumplimiento la eligió por la residencia de los datos, el
HSM propio y el menor riesgo de reprobación.

> Lo que guarda datos en reposo o claves corre en **dos colocation
> nacionales de operadores distintos**: historia clínica, recetas, estudios,
> identidad, auditoría, PKI, HSM y OpenBao. Ahí corren también la
> señalización y la capacidad base de SFU/TURN, que se completa con **nodos
> de borde provinciales**.
>
> En IaaS solo corren el **SFU/TURN de desborde** y el **testigo de quórum de
> etcd**, sin datos ni credenciales de larga vida o de alcance mayor que el
> propio nodo (ver [orquestación](orquestacion-y-despliegue.md)). En IaaS solo se usan VM, disco de bloque,
> red virtual, IP pública y grupos de seguridad.

Así se resolvió cada objeción:

- **SFU de desborde fuera del país.**
  - *Objeción (S):* el SFU descifra DTLS-SRTP, y eso es tratamiento de datos
    sensibles en el exterior (Ley 25.326, art. 12).
  - *Resolución:* el SFU de desborde va en territorio argentino (Local Zone
    de Buenos Aires o una región local). Fuera del país solo se admite en
    salas con E2EE, si la [protección del tráfico](proteccion-del-trafico.md)
    la adopta. TURN de desborde puede ir en cualquier región porque reenvía
    SRTP sin tener las claves.
  - *Actualización posterior:* la
    [topología](topologia-de-transmision-de-video.md) hizo obligatorio el
    E2EE en todas las salas, así que el caso "sin E2EE" ya no existe. El
    orden de preferencia (borde, núcleo vivo, Local Zone, región
    sudamericana) lo fija el
    [despliegue geográfico](despliegue-geografico-y-continuidad.md).
- **Testigo de quórum en IaaS.**
  - *Objeción (S):* un testigo comprometido puede forzar elecciones de líder
    espurias o negar el quórum.
  - *Resolución:* el testigo es solo un miembro votante de etcd, sin
    PostgreSQL, datos ni secretos; las credenciales viven en OpenBao, en
    colocation. Se conecta con mTLS de la PKI propia y por un túnel
    WireGuard/IPsec, con solo los puertos de etcd abiertos hacia los sitios
    núcleo.
  - *Actualización posterior:* el
    [despliegue geográfico](despliegue-geografico-y-continuidad.md) lo ubica
    en el borde de Cuyo (fuera del AMBA y de Córdoba) o, si no, en una región
    IaaS del exterior; nunca en la Local Zone, que cae junto con el núcleo
    AMBA.
  - Modo de falla aceptado: si cae un colocation y además se corta el enlace
    al testigo, no hay quórum. La base pasa a solo lectura y se rechaza la
    dispensa: se prioriza la consistencia sobre la disponibilidad.
- **Nodos de borde provinciales.**
  - *Objeción (R):* costo y operación.
  - *Resolución:* los nodos solo corren SFU/TURN con la misma imagen
    inmutable. Se agrega un nodo en una región cuando el RTT p95 de sus
    capitales supera el umbral de la verificación.
- **Umbral de cercanía.**
  - *Propuesta (S):* ≤ 150 ms de una vía.
  - *Resolución:* se descartó, porque los 150 ms de ITU-T G.114
    (conocimiento general) son el presupuesto boca-oído de punta a punta, con
    dos tramos de red. Se adoptó RTT p95 ≤ 40 ms (nacional) y ≤ 80 ms
    (desborde). La métrica boca-oído p95 ≤ 150 ms pasa a la
    [adaptación a conectividad limitada](adaptacion-a-conectividad-limitada.md).
- **Solo colocation más borde (B).**
  - *Propuesta (S):* se podría prescindir de la IaaS si la capacidad
    colocada alcanza.
  - *Resolución:* S la retiró. La IaaS aporta el desborde para el pico
    imprevisible y el tercer votante del quórum a bajo costo.

## Justificación

- **Disponibilidad:**
  - Un corte de los enlaces internacionales o la caída del proveedor IaaS
    solo elimina el desborde; el servicio nacional sigue funcionando
    (PR-001, p. 2).
  - Dos operadores de colocation distintos evitan un dominio de falla común
    de energía, tránsito o contrato.
- **Rendimiento:** el video entre argentinos no sale del país. El *peering*
  en las IXP regionales y los nodos de borde acortan el tramo a las zonas
  remotas.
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
- **Conflicto con decisiones existentes.**
  [Asignación de servidores de medios](asignacion-de-servidores-de-medios.md)
  menciona "GeoDNS" y "LB L7", y
  [balanceo de señalización](balanceo-de-senalizacion.md) depende de ese
  mismo flujo de entrada. Ninguna de las dos dice con qué se implementan.
  Deben nombrar software propio:
  - **GeoDNS:** PowerDNS con GeoIP como autoritativo propio en los sitios
    núcleo, o anycast BGP propio.
  - **LB L7:** HAProxy o Envoy.

  Route 53, ELB y servicios equivalentes reprueban (PR-001, p. 1). Queda
  pendiente revisarlas en la ola 3.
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
| Simulacro de corte de los enlaces internacionales | 0 consultas nacionales caídas; solo se pierde el desborde | derivado de PR-001, p. 2 |
| Simulacro de caída de un colocation en hora pico | las consultas nuevas se aceptan por el otro sitio y el desborde | derivado de PR-001, p. 2 |
| Política en CI sobre el plan de OpenTofu: rechaza cualquier recurso IaaS fuera de la lista (VM, disco de bloque, red virtual, IP pública, grupo de seguridad) | 0 recursos fuera de la lista | PR-001, p. 1 |
| Escaneo de volúmenes IaaS en busca de datos clínicos | 0 | regla de la elección |
| Escaneo de claves y secretos: ninguna clave privada, credencial de larga vida o de alcance mayor que el nodo, ni material del HSM en VMs de IaaS | 0 | regla de la elección |
| Salas con SFU fuera de Argentina sin E2EE activa | 0 | Ley 25.326, art. 12 (conocimiento general) |

## Votación del equipo

Cada integrante indica qué alternativa prefiere (por su letra o nombre en la
sección Alternativas, o "la recomendada por el debate") y la justifica en
pocas líneas.

### Lucas

**Voto:**

**Justificación:**

### Mateo

**Voto:**

**Justificación:**

### Manu

**Voto:**

**Justificación:**

### Pablo

**Voto:**

**Justificación:**
