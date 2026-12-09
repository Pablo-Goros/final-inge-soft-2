# Autoridad de asignación de medios

Diagrama del punto crítico «Falla del control de salas». Muestra qué
admite el sistema según haya o no autoridad para escribir la asignación
de las salas: al menos una réplica del orquestador y quórum del etcd de
medios. La conmutación de una sala a su reserva se muestra en la
[recuperación de medios](recuperacion-de-medios.md).

```mermaid
%% salida: estados-autoridad-medios.png
%%{init: {"layout": "elk"}}%%
stateDiagram-v2
    direction TB
    state "Con autoridad" as Con
    state "Sin autoridad" as Sin
    state "Recuperando" as Rec

    Con: Admite consultas, conmuta salas y reasigna reservas
    Sin: Medios sanos siguen<br/>Admisiones suspendidas<br/>Salas sin medios pasan a pausa
    Rec: Atiende primero reconexiones y conmutaciones pendientes<br/>Admisiones todavía suspendidas

    [*] --> Con
    Con --> Sin: Caen todas las réplicas del orquestador<br/>o el etcd de medios pierde el quórum
    Con --> Sin: El sitio queda del lado sin 2 de 3 votos
    Sin --> Rec: Vuelven una réplica y el quórum
    Rec --> Con: No quedan reconexiones pendientes
    Rec --> Sin: Se vuelve a perder el quórum
```

En una partición entre AMBA y Córdoba, el lado que conserva el voto del
testigo de Gran Mendoza sigue con autoridad. El otro lado mantiene sus
medios sanos, pero no admite ni conmuta.
