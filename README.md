# Informe final de Ingeniería del Software II

El trabajo final consiste en elaborar y defender un informe escrito grupal que
defina y justifique la arquitectura de la Plataforma de Telemedicina en Tiempo
Real. La entrega se limita al diseño. Este repositorio reúne el informe, las
decisiones de arquitectura y el material de referencia para fundamentarlas.

- [Índice del informe](tp/indice.md). Orden de lectura y enlace a la consigna.
- [Reglas de diseño y redacción](tp/AGENTS.md). Criterios para tomar decisiones
  y mantener el informe coherente entre colaboradores.
- [Wiki](wiki/indice.md). Conceptos de arquitectura con referencias a fuentes
  teóricas.
- [Catálogo](fuentes/catalogo.yaml). Material teórico y precedentes de otros
  finales.

El informe se edita en `tp/latex/secciones/` y se compila desde
`tp/latex/informe.tex`. Las decisiones que afectan varias secciones se
registran en `tp/decisiones/` y se enlazan desde el informe. Las figuras
se guardan en `tp/recursos/`.

## Incorporar material

Dejá material teórico pendiente en `fuentes/teoria-pendiente/` y ejemplos de
finales anteriores en `fuentes/practica-pendiente/`. La
[skill de ingesta](.agents/skills/incorporar-material/SKILL.md) incorpora los
originales y sus extractos a la carpeta procesada correspondiente. Los
extractos en Markdown facilitan la búsqueda. Para diagramas y otros detalles
visuales, se consulta el original.

## Verificar el repositorio

Con Python 3.11 o posterior, instalá las dependencias y ejecutá las
comprobaciones:

```bash
python -m pip install -r dependencias.txt
python herramientas/validar_repo.py
python -m unittest discover -s pruebas
```
