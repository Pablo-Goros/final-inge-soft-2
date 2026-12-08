# Referencias para la carga de telemedicina

Estos datos externos sirven para proponer y comparar escenarios de carga.
Las cifras de diseño vigentes se registran en
[Requisitos de producto](requisitos-de-producto.md#carga-de-referencia-y-recuperación).

## 1. Demanda habitual y pico

| Prestador y período | Dato publicado | Qué se puede inferir |
| --- | --- | --- |
| IOMA, 2023–2024 | 686.844 solicitudes en 2023 y 994.119 en 2024. En los dos años hubo 1.382.531 teleconsultas efectivas, equivalentes al 82 % de las solicitudes. La guardia concentró el 88 % de la demanda. | En 2024 hubo unas 2.716 solicitudes diarias en promedio. El estudio no informa una distribución horaria ni concurrencia. [Giles y otros, resumen de COSAPRO 2025, Resultados](https://saludpublica.ms.gba.gov.ar/index.php/revista/article/view/447) |
| Llamando al Doctor, pandemia | El prestador informó más de 1.000 consultas diarias en la primera ola y hasta 5.000 en la segunda. El equipo llegó a contar con más de 300 médicos. | El máximo es diario y la dotación abarca todo el equipo. La ponencia no informa cuántos profesionales o consultas coincidieron en un momento. [Gordillo y Ricur, Jornadas de Informática en Salud 2021, p. 146](https://www.hospitalitaliano.org.ar/multimedia/archivos/noticias_archivos/11/Revista/11_LibrodeResumenesJISGoLive2021.pdf#page=157) |
| doc24, América Latina | Su web publica más de 13 millones de consultas realizadas, sin indicar el período. | Es una referencia regional de volumen acumulado. Para calcular un promedio diario hace falta conocer el intervalo que cubre. [doc24, Datos que nos respaldan](https://doc24.com.ar/) |
| Teladoc Health, 2025 | La empresa declaró 17,1 millones de visitas globales en sus canales a empresas y consumidores. | Equivale a 1,43 millones de visitas por mes como promedio aritmético. El total corresponde a un portafolio de servicios y no identifica visitas de video HD bajo demanda en Argentina. [Teladoc Health, Form 10-K 2025, parte I, ítem 1, p. 3](https://www.sec.gov/Archives/edgar/data/1477449/000147744926000022/a2025annualreport.pdf#page=8) |

Para el pico epidémico se tomó como referencia el máximo de 5.000 consultas
diarias de Llamando al Doctor. Si el 20 % comienza en la hora de mayor
demanda y la consulta dura 10 minutos en promedio, se estiman unas
167 consultas activas y se redondea el pico de diseño a 200. El 20 % es un
supuesto de trabajo. Para la demanda anual se adoptó un supuesto inicial
de 700.000 consultas completadas, distinguiéndolas de las solicitudes
publicadas por IOMA.

## 2. Duración, simultaneidad y cola

- En una guardia virtual de Carolina del Norte, las 389 consultas por
  video de la muestra duraron **9,0 minutos en promedio** (desvío estándar
  de 5,9 minutos) y tuvieron **24,6 minutos de espera en promedio**. La
  muestra corresponde a los primeros meses de la pandemia. [Khairat y otros, 2024, Wait Times and Visit Duration](https://ojphi.jmir.org/2024/1/e50962/)
- En **10.485** consultas por video de atención aguda del Hospital
  Israelita Albert Einstein, en São Paulo, la duración media global fue
  **10,13 minutos** (desvío estándar de 5,77). La media fue de 11,23
  minutos en el primer período y 9,49 en el segundo, tras incorporar una
  herramienta de apoyo a la prescripción. [Accorsi y otros, 2024, tabla 1](https://medinform.jmir.org/2024/1/e56681)
- Llamando al Doctor informa a sus pacientes que el sistema corta la
  conversación al superar los **7 minutos** y que para continuar deben
  volver a llamar al profesional. Para la cola, dice que suelen contestar
  en menos de dos minutos y pide esperar hasta 15 minutos cuando hay
  demanda alta. Son condiciones anunciadas por el prestador. [Llamando al Doctor, Preguntas frecuentes](https://www.llamandoaldoctor.com/paciente.html)
- doc24 anuncia **5 minutos de espera promedio**. Su página comercial no
  detalla población, ventana de medición ni duración de la consulta.
  [doc24, Datos que nos respaldan](https://doc24.com.ar/)

Como escenario ilustrativo, con **5.000 inicios distribuidos de manera
uniforme en 12 horas** se inician unas 417 consultas por hora. Una duración
media de 10 minutos implica unas **69 salas activas promedio** durante una
franja estable. Una duración media de 20 minutos implica unas **139**.
El pico real depende de cómo se concentran los inicios. Para estimar
pacientes en espera también hacen falta llegadas por intervalo, médicos
disponibles y abandonos. Con 10.000 salas sostenidas, se necesitarían unos
500 inicios por minuto a 20 minutos de media o 1.000 a 10 minutos.

## 6. Recetas

| Fuente y población | Dato publicado | Qué mide |
| --- | --- | --- |
| Llamando al Doctor, 2019 | 1.191 de 10.340 llamadas, **11,5 %**, aparecen con receta en la tabla descriptiva de 2019. El apéndice da **58,9 %** para la muestra del prestador y **69,5 %** para la submuestra de una aseguradora, que tenía más pacientes con condiciones preexistentes. | Proporción de llamadas que resultaron en una receta en las muestras correspondientes. La diferencia entre tablas justifica probar distintos supuestos de mezcla clínica. [Busso, González y Scartascini, 2022, tablas 1 y A4](https://onlinelibrary.wiley.com/doi/10.1002/hec.4523) |
| Guardia virtual de Carolina del Norte | **56 %** de las 389 videoconsultas (218) generó una o más recetas. La media fue de **0,84 recetas por videoconsulta**, incluyendo las que no generaron ninguna. | Permite distinguir frecuencia de prescripción de cantidad emitida. [Khairat y otros, 2024, Prescription Administration](https://ojphi.jmir.org/2024/1/e50962/) |
| Hospital Israelita Albert Einstein, São Paulo | **12.346 prescripciones de medicamentos en 10.485 consultas por video**, aproximadamente **1,18 por consulta**. | Cuenta prescripciones de medicamentos, con algunas consultas que emitieron varias. [Accorsi y otros, 2024, tabla 1 y Resultados](https://medinform.jmir.org/2024/1/e56681) |
| IOMA | **131.874 teleconsultas**, aproximadamente 10 %, se registraron por renovación de prescripción y receta. | Es el motivo de consulta. El estudio no informa la proporción total de consultas en que se prescribió. [Giles y otros, resumen de COSAPRO 2025, Resultados](https://saludpublica.ms.gba.gov.ar/index.php/revista/article/view/447) |

Se pueden ensayar **12 % y 60 % de consultas con receta** como escenarios
ilustrativos de sensibilidad. Para dimensionar la firma hay que multiplicar
las consultas completadas por intervalo por la fracción que prescribe y por
la cantidad media de documentos que se firman en cada consulta con receta.
Un documento puede agrupar varios medicamentos. Con 500 cierres por minuto,
60 % con receta y un documento firmado por consulta que prescribe, el
resultado son **5 firmas por segundo**. Para el portal de farmacias se
necesita un perfil propio de validaciones, con su demora desde la firma y
sus reintentos. Las fuentes consultadas no informan ese perfil.
