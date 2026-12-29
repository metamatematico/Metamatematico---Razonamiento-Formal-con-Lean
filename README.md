# METAMATEMÁTICO — Razonamiento Formal con Lean 4

[![Lean 4](https://img.shields.io/badge/Lean-4-blue.svg)](https://lean-lang.org/)
[![Python](https://img.shields.io/badge/Python-3.10+-yellow.svg)](https://python.org/)
[![Tests](https://img.shields.io/badge/Tests-3035_passing-brightgreen.svg)](#8-tests-y-guardianes)
[![Fidelidad](https://img.shields.io/badge/Banco_de_fidelidad-8%2F8_medidos-brightgreen.svg)](#6-lo-que-está-medido)
[![Hechos](https://img.shields.io/badge/Hechos_indexados-183_433-8b5cf6.svg)](#4-la-lista-183-433-hechos)
[![Grafo](https://img.shields.io/badge/Grafo-367_nodos-8b5cf6.svg)](#3-el-grafo-de-qué-consta)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Leonardo Jiménez Martínez · BIOMAT · Centro de Biomatemáticas**

Una IA matemática que **no confía en el modelo de lenguaje para decidir si algo
es cierto**. El LLM formaliza en Lean 4, el kernel verifica, y sólo entonces se
traduce el resultado.

Alrededor de esa cadena hay **dos capas de conocimiento** con trabajos
distintos: un grafo pequeño y curado que dice *de qué habla* algo, y una lista
grande y extraída de Mathlib que dice *qué es cierto*. Ninguna de las dos
decide la verdad — eso es Lean, siempre.

> **Documentación visual completa** — [Metamatemático por dentro](https://claude.ai/artifact/HvRhJLUKDkxrQW7GjLhZrg):
> las dos capas, el grafo dibujado, la arquitectura de hoy, lo que está medido,
> **lo que se midió y se quitó**, y los instrumentos rotos que hubo que cazar
> por el camino. Fuente en [`docs/arquitectura_nle.html`](docs/arquitectura_nle.html).

---

## Índice

1. [El flujo, de la entrada a la salida](#1-el-flujo-de-la-entrada-a-la-salida)
2. [Las dos capas](#2-las-dos-capas)
3. [El grafo: de qué consta](#3-el-grafo-de-qué-consta)
4. [La lista: 183 433 hechos](#4-la-lista-183-433-hechos)
5. [Lean: cinco caminos, ocho veredictos](#5-lean-cinco-caminos-ocho-veredictos)
6. [Lo que está medido](#6-lo-que-está-medido)
7. [El lazo por pasos](#7-el-lazo-por-pasos)
8. [Tests y guardianes](#8-tests-y-guardianes)
9. [Lo que se midió y se quitó](#9-lo-que-se-midió-y-se-quitó)
10. [El flujo de trabajo](#10-el-flujo-de-trabajo)
11. [Instalación y uso](#11-instalación-y-uso)
12. [Estructura del repositorio](#12-estructura-del-repositorio)
13. [Lo que no está](#13-lo-que-no-está)

---

## 1. El flujo, de la entrada a la salida

Hay **cuatro entradas**. Las tres primeras acaban en Lean; la cuarta es una conversación, y lo
dice:

| entrada | qué hace | por dónde pasa |
|---|---|---|
| **una consulta** (el chat) | el **demostrador**: formaliza la pregunta en Lean 4, Lean la verifica y la respuesta se traduce | `Nucleo.process(texto)` — el flujo de esta sección |
| **un documento** (Verificador) | el mismo demostrador, **enunciado por enunciado**: saca los enunciados del documento entero, formaliza y demuestra cada uno, y da un PDF con todos | `Nucleo.demostrar`, sin historial |
| **una prueba escrita por la persona** (Verificador · «Revisar una demostración») | el **revisor**: no escribe otra prueba; Lean decide **cada paso de la suya** | `nucleo/revisor/` — [sección 5bis](#5bis-el-revisor-de-pruebas-la-prueba-de-la-persona-paso-a-paso) |
| **una duda** (el chat, con un archivo abierto o sin él) | **conversa**: explica, da una pista sin la solución, aclara un paso, cuenta qué dice el archivo. Lean no interviene, y la respuesta empieza por decirlo | `nucleo/conversacion.py` — [más abajo](#no-todo-es-un-teorema) |

La consulta pasa por `Nucleo.process(texto)`. **Los alumnos preguntan en español y
todo el aparato es inglés**, así que el flujo empieza y acaba en una frontera de
idioma.

<p align="center">
  <img src="docs/img/00-flujo-real.svg" alt="Flujo del sistema de la entrada a la salida. La consulta entra en español o en inglés y cruza la frontera del idioma: si viene en español se traduce al inglés para buscar —lo hace el modelo que la persona eligió; el local, de respaldo—, se formaliza lo que escribió la persona, y el inglés pasa directo. Después pasa por un clasificador que decide si es matemática; si no lo es va al LLM conversacional, que responde sin verificación formal. Si lo es, el grafo aporta al prompt los conceptos activados con sus nombres de Mathlib verificados. El LLM formaliza. Antes de verificar, la cabecera de imports lleva el módulo de cada nombre ofrecido. Lean verifica y abre cuatro caminos: si falta un módulo se repara el encabezado y se reintenta una vez; si el error es semántico el error vuelve al modelo, máximo dos rondas; si queda un sorry entra la cascada de doce tácticas, ordenadas por un clasificador de la forma del objetivo y probadas sobre una sesión viva de Lean; y si Lean acepta se pasa directo al veredicto. Los caminos confluyen en un veredicto final de ocho estados, que el LLM traduce antes de la respuesta, con el veredicto siempre delante del texto." width="100%">
</p>

| paso | quién | qué hace | ¿aporta? |
|---|---|---|---|
| 1 | **grafo** | nombres de Mathlib verificados al prompt | **sí — 14,8× sobre el azar** |
| 2 | LLM | escribe Lean 4 — no juzga si es correcto | — |
| 3 | **grafo** | el módulo de cada nombre que el paso 1 ofreció | **imprescindible — sin él, 282 de 284** |
| 4 | **Lean** | verifica · su veredicto es inapelable | — |
| 5 | **cascada** | 12 tácticas si queda un `sorry`, en una sesión viva de Lean | **sí — los fallos, 276 s → 40,4 s** |
| 6 | LLM | traduce el código que Lean aceptó | — |

La última columna sale de medir cada punto por separado. **No hay un veredicto
único sobre «el núcleo»**: el vocabulario del prompt aporta, el módulo de cada
nombre ofrecido es imprescindible, y lo que el grafo hacía después de la
frontera —proponer módulos vecinos, ordenar las tácticas por área— se midió, no
batió a su nulo y **ya no está en el código**. El detalle está en la
[sección 6](#6-lo-que-está-medido) y los negativos, con su cifra, en la
[9](#9-lo-que-se-midió-y-se-quitó).

### No todo es un teorema

Hasta el 28-12-2026 el chat tomaba por un enunciado casi todo lo que se le escribía. «Dame una
pista, no la solución» o «¿qué falla en la demostración del Lema 2?», con el archivo abierto,
acababan en un teorema de Lean que nadie había pedido. Ahora lo primero es leer **qué se pide**,
en las palabras de la persona y sin modelo (`nucleo/peticion.py`):

| lo que se escribe | lo que pasa |
|---|---|
| «Demuestra que…», «Calcula…», «¿Es 17 primo?» | lo de siempre: el demostrador, con Lean |
| «Demuestra el Teorema 3», con un archivo abierto | se busca ese enunciado en el archivo, por su número o por su nombre, y va a Lean con las definiciones y supuestos que tiene delante. La respuesta enseña **lo que dice el archivo** al lado de lo que Lean comprobó |
| «Dame una pista», «no entiendo este paso» | una pista y no la solución; o ese paso, explicado |
| «¿De qué trata?», «¿qué falla en el Lema 2?» | el modelo lee el archivo entero y contesta. Lo que Lean comprobó de él, si se revisó en el Verificador, sale aparte y lo escribe el código desde el registro: el modelo no puede decir que Lean aprobó algo |
| «¿Qué sabes hacer?», «¿dónde reviso mi tarea?» | la ficha de lo que hace cada página |

En la duda, sin archivo se formaliza y con archivo se conversa. El archivo viaja aparte y no se
queda en el historial. Lo que se conversa acaba avisando de
que Lean no comprobó nada de ello.

**Medido.** De 160 peticiones escritas como las de un alumno (`data/peticiones_2026-12-28.json`),
antes iban por el buen camino 72 y ahora las 160. La mitad se guardó para el final: a la primera
fueron 75 de 76. Cautela: la lista y las reglas las escribió la misma mano. En el otro sentido, de
12 874 problemas de un banco que piden demostrar o calcular, uno se iría a conversar.

### La frontera del idioma

Los seis pasos no llevan idioma propio: **lo llevan sus datos, y son todos
ingleses** — las 4 805 palabras clave del grafo, los 183 433 hechos de Mathlib,
los ejemplos few-shot de miniF2F y el propio Lean. Un alumno que escribe
«¿Es 17 un número primo?» no toca ninguna de esas palabras.

Así que la consulta se traduce **una vez, al entrar**, y el inglés pasa directo. Con
dos reglas, desde el 19-12-2026:

**La traducción sirve para buscar, y para nada más.** La leen el grafo, los mapas de
Mathlib y los ejemplos. Lo que se formaliza es **lo que escribió la persona**, con la
traducción detrás y rotulada como tal; y qué pide —demostrar, enunciar, definir, una
prueba visual o que le revisen algo— se lee en sus palabras (`nucleo/peticion.py`).
Antes se leía todo en la traducción: «Enuncia el teorema…» no se reconocía nunca, y un
«cuerpo» traducido como *body* cambiaba lo que se demostraba. De 40 peticiones escritas
como las de un alumno se entiende qué piden en las 40; antes, en 21.

**Traduce el modelo que la persona eligió**, con una llamada corta. El traductor local
(`Helsinki-NLP/opus-mt-es-en`, 74 M de parámetros, sin API) queda de respaldo: si no hay
clave o la llamada falla. Medido sin gastar:

| quién traduce | la búsqueda llega a la declaración del tema, en 60 preguntas | le cambia las matemáticas al enunciado, en 100 de ProofNet |
|---|---|---|
| nadie: el español tal cual | 16 | — |
| el traductor local | 44 | 27 |
| una traducción correcta | **53** | — |
| Claude Sonnet 5 | — | **0** |
| Haiku 5.5, el de la app (20-12-2026) | **52** | **0** de los 27 que estropea el local |

53 contra 44 son 9 a 0 en las preguntas en que difieren, *p* = 0,004
(`scripts/buscar_segun_quien_traduce.py`). La traducción correcta está escrita a mano: es
lo más que puede dar un modelo. Haiku se queda a una: en «cono saliente» dice *pointed
cone*, un sinónimo, y Mathlib lo llama *salient*; contra el local, 8 a 0, *p* = 0,008. Las
60 llamadas costaron 0,0013 $, y las 27 de los enunciados, 0,0015 $
(`data/traductor_haiku_los_27.json`; el juicio, uno a uno contra el original, es de un solo
lector). No se ha medido cuánto cambia lo que Lean acepta.

**En el traductor local la notación se protege, y no es opcional.** Medido sobre el modelo
desnudo:

```
$x^2 - 5x + 6$          →  $x^2 - 5x + $6
\mathbb{R}$             →  \mathbb{R$
\int_0^\infty ... dx$   →  int_0=infty ... dx$    (destruido)
\sin x                  →  \without x
```

El último lo explica todo: `\sin` es el seno, y «sin» en español es una
preposición. Se saca la notación, se sustituye por marcas que sobreviven al
tokenizador, y se devuelve a su sitio.

**Y la frontera se cruza de vuelta.** Si preguntó en español, la respuesta sale
en español, fijado en el prompt. Lo que se le enseña como «pregunta original» es **la
suya**, no la traducción, y el historial guarda lo que él escribió.

---

## 2. Las dos capas

|  | el grafo | la lista |
|---|---|---|
| **qué guarda** | conceptos — *de qué habla* | hechos — *qué es cierto* |
| **tamaño** | 367 nodos | 183 433 entradas |
| **cómo se hizo** | 221 a mano + 124 generados | extraída del fuente, entera |
| **¿puede equivocarse?** | **sí** — es curación humana | no sobre sí misma |
| **estructura** | categórica: colímites, orden, pilares | plana, indexada |
| **en el flujo** | pasos 1 y 3 — *el 3 reusa el emparejamiento del 1* | alimenta el índice de premisas, y se alcanza por `classify_query`, **no** por el grafo |

**El puente existe en los datos, pero no está tendido en el código.** Cada
hecho de la lista lleva su `concepto` —`Algebra.Order`, `Data.Set`— y ésos son
exactamente los identificadores de los 124 nodos generados. La correspondencia
no hay que inventarla: está en la ruta del módulo.

Pero en el runtime **las dos capas no se hablan**. Medido: `nucleo/lean/premisas.py`
tiene *cero* menciones del grafo. Su único parámetro de contexto es un nombre de
área, y ese nombre sale de `classify_query()` — un clasificador de palabras clave
que no toca el grafo en ningún punto.

Y **tenderlo al grafo lo empeoraría**, que es la parte que no era obvia. Medido
sobre 3 000 consultas etiquetadas, con su modelo nulo al lado:

| | exactitud cruda | exactitud equilibrada |
|---|---|---|
| `classify_query` | 60,3 % | **62,1 %** |
| área del 1.er concepto elegido¹ | 18,8 % | 32,5 % |
| *nulo: responder siempre «algebra», sin leer el enunciado* | *88,6 %* | *33,3 %* |

¹ Desde el 28-10-2026 el emparejador no elige módulos ni lee los comandos LaTeX. En 1 109 de las 3 000 consultas no elige ningún concepto, y la fila se mide sobre las 1 405 evaluables en que elige alguno, donde el nulo crudo es 85,1 %: en equilibrada queda por debajo del nulo. Con los módulos, hasta el 28-10: 31,5 % y 39,1 %.

El nulo es la fila que hay que mirar primero, y durante meses no estuvo puesta:
**el banco es 89 % `algebra`**, así que una constante gana a las dos medidas en
crudo. La cifra que dice algo es la equilibrada —la media de los aciertos
dentro de cada área—, donde el nulo se hunde al 33,3 % y `classify_query` se
pone casi veintinueve puntos por encima.

La conclusión no cambia, se refuerza: conectar la lista al grafo sería cambiar
el clasificador bueno por el malo, y con la medida honesta la distancia entre
los dos es *mayor* (62,1 contra 32,5), no menor. Lo que falta no es el cable,
es un motivo medido para tenderlo.

### Por qué hacen falta las dos

Medido: de los 225 nombres que el grafo puede llevar hoy al prompt, **ninguno es
un teorema ni un lema**: 198 son tipos, estructuras y clases, y 27 definiciones
como `Real.exp`. El grafo da los sustantivos.

Y ahí no es donde el modelo falla. De los 28 nombres que propuso de memoria, los
21 inexistentes eran *todos* lemas — `tsum_geometric_two`, `Subgroup.isCyclic`,
`isOpen_union`. El modelo acierta razonablemente los sustantivos e inventa los
hechos. **La lista existe para cubrir esa mitad.**

Y la otra mitad estaba casi vacía. El extractor de hechos justificaba dejar
fuera `def`, `structure` y `class` con «son sustantivos y *ya los cubre el
grafo*». Contado sobre el fuente: Mathlib tiene **34 084 sustantivos** y el
grafo inyecta 225 — el **0,66 %**. La frase estaba equivocada por un factor de
150, justo en la mitad donde el reparto dice que el grafo aporta.

`data/sustantivos_mathlib.jsonl` la construye, y los nombres se **leen de la
declaración** en vez de deducirse de la ruta: `#check` sobre una muestra da
**200 de 200 existentes**, frente al 49,4 % de los deducidos. Lo que no
funciona es la vía de inyectarlos — el módulo de un nodo generado es un rincón
de su área, y a volumen igualado pierde. Está medido en §7 del reporte.

---

## 3. El grafo: de qué consta

<p align="center">
  <img src="docs/img/10-grafo-real.svg" alt="El grafo del runtime dibujado como árbol radial: 367 nodos que salen de los cuatro pilares fundacionales del centro hacia las sub-ramas de fuera, con el ángulo repartido por tamaño de subárbol para que ningún nodo tape a otro. Los 124 generados desde Mathlib y los 22 de área van en tono más claro porque no están interpretados categóricamente. Las nueve tácticas se dibujan aparte abajo porque son casi sumideros: reciben 597 aristas y sólo emiten 11, todas hacia las estrategias." width="100%">
</p>

| pieza | cuántos | qué es |
|---|---|---|
| nodos curados | 221 | con veredicto categórico: «un objeto es un grupo, las flechas son homomorfismos» |
| nodos de área | 22 | la **puerta de entrada**: `Algebra`, `Topology`, `OrderTheory`… Cada una abre 9,5 miembros directos de mediana |
| nodos generados | 124 | leídos de la taxonomía de Mathlib. Dicen *dónde vive* algo, no qué es. Marcados `interpretado=False` |
| dependencias | 633 | la lectura de Lean —para escribir b hace falta a—, y **acíclicas**: eran 1156 con 4 ciclos, el mayor de 80 nodos |
| flechas de estudio | 97 | el orden de estudio: lo que Lean no ve y hace navegable el grafo. Acíclico también, porque la flecha de estudio manda sobre la dependencia contraria |
| traducciones | 583 | entre pilares — Curry-Howard, conjuntos↔categorías |
| analogías | 7 | correspondencias débiles, marcadas como tales |
| identidades | 367 | una por objeto, como exige la definición de categoría |

```bash
python scripts/dibujar_grafo.py     # regenera la figura desde el grafo real
```

### Las nueve tácticas son sumideros

`tactic-simp`, `tactic-ring` y las otras siete reciben **597 aristas y sólo
emiten 11**, todas hacia las seis estrategias. Por eso están dibujadas aparte: dentro convertían el grafo en un
embudo donde cualquier recorrido terminaba.

Es una categoría-error del mismo tipo que se corrigió con la homología. Una
táctica no es una *cosa*, es una transformación de estado de prueba: como nodo
es un sumidero, como flecha compondría y tendría dominio y codominio.
**Identificado y sin arreglar.**

### Eran dos grafos, y ahora son uno

Medido antes de coserlos: **cero aristas** entre los curados y los 125 generados, sin contar
el enganche al pilar. `mathlib-linearalgebra-basis` alcanzaba 81 nodos hacia
arriba y **ni uno era curado** — no pasaba por `linear-algebra`, ni por
`module-theory`, ni por `ring-theory`, que existen.

La jerarquía ya estaba escrita en el **anidamiento de módulos** de Mathlib, y va
de lo general a lo especial — la misma dirección que el grafo curado seguía con
`group-theory → ring-theory → field-theory`.

```
                              antes    después
aristas que cruzan                0        124
generados con área curada      0/125    121/124
la lógica alcanza               158     366 de 367
```

**Dos de esas cifras bajaron al arreglar la puerta, y es correcto que bajen.**
`124 de 125` se midió cuando el grafo tenía 4 ciclos y una componente fuerte de
80 nodos: casi todo alcanzaba a casi todo. Los generados que no comparten área
con ningún curado fueron 16, en `computability`, `logic` y `ordertheory`; hoy
son 3, todos en `logic`, de cuya puerta **no cuelga ni un solo nodo hecho a
mano**. Es un hueco de los curados, y se ve.

Y faltaba **`fol-deduction → zfc-axioms`**: ZFC es una teoría de primer orden,
sus axiomas son fórmulas de primer orden con igualdad. Sin esa arista, la lógica
alcanza 44 de los 367 nodos: casi todo el grafo se queda sin ella detrás. Una arista en vez de
trescientas. Es *curada*, no derivada — Mathlib no construye ZFC sobre
`Logic.Basic`.

**Lo que el esqueleto no da:** generados y curados son *hermanos* bajo un área,
no descendientes. La profundidad del módulo no ordena la generalidad —
`LinearAlgebra.Basis` está a profundidad 2 y `LinearAlgebra.Matrix.Defs` a 3, y
sin embargo el álgebra lineal es más general que la noción de base.

### Los ciclos son de la agregación, no de la matemática

**El grafo del sistema no tiene ciclos de dependencia**: `DEPENDENCY` es un DAG,
y el orden de estudio también.
Los «134 ciclos» que se llegaron a citar como suyos son de otro objeto. El DAG
oficial de Mathlib es **acíclico** —Lean prohíbe imports circulares— pero al
colapsar 7 747 módulos en 1 358 conceptos de dos niveles, aparecen 134.

```
Topology.Instances → Analysis.Asymptotics → Analysis.Complex → Topology.Instances
```

Son tres desarrollos distintos, no un recorrido. **El ciclo marca dónde la
división en ramas deja de funcionar.**

> **Un resultado negativo sobre las «áreas».** Se intentó definirlas por
> componentes fuertemente conexas, para que el corte lo dictara la estructura.
> No funciona: da una mega-área con 918 de los 1 358 conceptos. A nivel de
> fichero Mathlib es un DAG limpio; en cuanto se agrupa por ramas, casi todo
> queda entrelazado. **La descomposición en ramas no es recuperable de las
> dependencias** — el orden de construcción no respeta la frontera entre
> álgebra, topología y análisis.

### Lo que ve el alumno de su propia consulta

En *Visualizaciones → Traza*, el alumno ve **el subgrafo que el sistema asignó
a la consulta que acaba de hacer en el chat**: qué nodos enganchó, de qué
dependen y a qué tácticas de Lean llegan.

Dos cosas que la vista dice en voz alta y antes callaba:

**De dónde sale la subred.** Son tres casos y no dan igual, así que van
etiquetados: *tu consulta del chat* —los nodos exactos que se usaron para
responder—, *consulta nueva* —se le pregunta al emparejador real del núcleo— o
*simulación* —el núcleo no está arrancado y sale de un mapa de palabras de la
propia página—. Antes caía al tercer caso en silencio, así que se podía estar
mirando una subred que el sistema no calculó nunca.

**Qué llegó al prompt.** El dibujo enseña qué se *activó*; debajo hay una tabla
con qué se *ofreció*, que es otra cosa y es donde el grafo se juega su medida.
De los nodos enganchados sólo unos pocos ganan una de las plazas del prompt:
los demás enrutan y se callan — las 33 ramas, por diseño, no aportan ningún
nombre. Que un nodo se active no significa que hable.

> **Colores.** El fondo es casi negro, así que un color oscuro no queda feo:
> desaparece. `tests/test_contraste_visualizaciones.py` exige 3,0:1 contra el
> fondo —el mínimo de WCAG para gráficos—, que ninguna arista repita el color
> de un nodo, y que la figura no escriba colores sueltos fuera de la paleta.
> Cazó tres fallos al estrenarse: las aristas de dependencia iban a 2,51:1
> —las más numerosas, o sea que la estructura era lo que peor se veía—, las de
> analogía usaban el mismo verde que los nodos-táctica, y las etiquetas se
> dibujaban centradas sobre el nodo, ilegibles sobre el dorado.

### Cada concepto, anclado en Mathlib

El grafo curado es el que lee la consulta; Mathlib es donde vive la
formalización tipada. Lo que los une es, para cada concepto, **qué es en
Lean** y, para cada flecha, **qué contraparte formal tiene** — y eso lo dice
Lean, no una lectura del texto:

```bash
python -m scripts.anclas --sondear   # una carga de Mathlib (~2 min) -> data/anclas.json
python -m scripts.anclas --reusar    # si sólo cambiaron flechas: segundos, sin Lean
```

La ficha junta dos sondas (`contrapartes_formales`, `categorias_del_grafo`)
con la huella del grafo y el commit de Mathlib, y `tests/test_anclas.py` la lee
sin Lean. Destapó dos cosas el día que se montó (28-09-2026):

- **`brownian-motion` ofrecía al prompt un nombre que esta Mathlib no tiene**
  (`ProbabilityTheory.IsBrownianReal`, de una Mathlib de septiembre). Estaba
  apuntado aparte para que no se ofreciera y nada leía esa tabla. Ahora un
  test comprueba, nodo a nodo, que todo lo que llega al prompt es una
  constante de esta Mathlib.
- **Dos dependencias iban al revés** leídas como prerrequisitos —la lectura
  con la que el prompt las usa—: `sheafed-space-complexes → arithmetic-geometry`
  (`Scheme` extiende `SheafedSpace`) y `homological-algebra-cat →
  homological-algebra` (`DerivedCategory` pide `[Abelian C]`). Corregir la
  primera retiró **el único objeto de orden 3**, que descansaba en ella: el
  orden máximo del grafo es 2.

### La verdad del grafo, decidida por Lean

Lean ve lo que ya es Lean: módulos, declaraciones, estados, tácticas y
enunciados. Hasta el 30-09-2026 verificaba la **forma** del modelo —orden,
colímites— sobre la instancia que Python le pasaba, pero no su **verdad**.
Ahora decide también la verdad, con dos condiciones:

- **cada extremo está ligado a términos de Lean.** Un concepto se *denota*
  por constantes (`finite-sums` es `Finset.sum` y `Finset.prod`), un área y un
  nodo de módulo por prefijos de módulo (`area-algebra` es `Mathlib.Algebra`),
  y `zfc-axioms` por los axiomas de ZFC tal como están en Mathlib: teoremas
  sobre el tipo `ZFSet`. El nodo **es** su denotación; las palabras del
  emparejador son su índice, y ése se mide contra bancos;
- **cada arista es una relación que Lean comprueba.** Una dependencia
  `a → b` es verdadera si alguna constante de `b` **extiende** o **usa** a
  alguna de `a` (`Field` extiende `Ring`; la definición de `Finset.sum` usa
  `Finset`). Una arista de un área a un concepto, si el concepto se
  **declara** en un módulo del área; de un área a un módulo, si los módulos
  están **contenidos** en el área.

```bash
python -m scripts.verdad_en_lean       # el informe (~2 min de Lean) y los certificados
python -m scripts.readme_de_la_verdad  # esta sección, desde lo que Lean dijo
```

Las relaciones están en `MetamathProver/Verdad/Relaciones.lean`. Lo que Lean
da por verdadero queda en `MetamathProver/Verdad/Certificados.lean`, que entra
en la compilación por defecto: si cambia Mathlib o un ancla y una flecha deja
de ser verdad, `lake build` falla con su nombre. Cada clase de verdad va con su
nombre y nunca se mezclan: `afirma` (78), `afirma_grano` (3),
`afirma_teorema` con su teorema testigo (26), `pertenece` (158) y
`afirma_contiene` (124).

**La puerta se escribió antes de medir**: una relación que casi cualquier par
cumple no certifica nada. Sobre 600 pares que el grafo no une, la relación sale
verdadera en el 1,2 %; en las 203 dependencias curadas que Lean puede juzgar, en el
38,4 % — factor 32,3. Pasa, y el resultado es este:

```
flechas a mano                        295 pares
  dependencias: la lectura de Lean    199
    verdaderas                         76     certificadas: afirma
    de grano                            3     certificadas: afirma_grano
    de teorema                         26     certificadas: afirma_teorema, con su testigo
    al revés                            2     field-extensions→finite-fields, zfc-classes→zfc-sets
    misma denotación                    1     algebraic-geometry y schemes: un solo objeto
    sin denotación                     91     ramas, fundamentos del pilar TYPE y tácticas
  orden de estudio: Lean no lo juzga   96
    navegación                         77     ni definición, ni grano, ni teorema
    narrativa conjuntista              16     salen de zfc-axioms o de sets: se muestran
    enseñanza contra Lean               1     homological-algebra ⇒ homological-algebra-cat
    verdaderas                          2     certificadas: afirma (algebraic-geometry ⇒ arithmetic-geometry, complex-analysis ⇒ upper-half-plane)
pertenencias área→concepto            158     todas verdaderas · nulo 0,7 %
área → módulo                         124     todas contenidas · nulo 0,0 %
```

Lo que dice, más allá del recuento:

- **Dos lecturas, dos tipos de flecha.** Hasta el 02-10-2026 una sola clase de
  flecha cargaba dos lecturas: «para escribir b en Lean hace falta a» y «a se
  estudia antes que b». Las 96 que Lean no ve pasaron a `STUDY`, el orden de
  estudio, y `DEPENDENCY` quedó con la lectura de Lean. No sobran: son las que
  hacen navegable el grafo. Volvió además una de enseñanza que se había
  perdido, `homological-algebra ⇒ homological-algebra-cat`: Lean construye al
  revés, y en el orden de estudio manda ella. Dos guardas vigilan la
  separación: que ninguna dependencia de Lean sea navegación, y que ninguna
  flecha de estudio la confirme Lean (2). La primera se cumple.
- **La narrativa conjuntista se muestra, y Lean la respalda por dentro.**
  `sets → monoids` o `zfc-axioms → area-algebra` no son dependencias que Lean
  vea: Mathlib construye sobre tipos, y los axiomas de ZFC no son su suelo
  sino teoremas que demuestra sobre `ZFSet`. Pero es la narrativa del
  estudiante, y se marca como tal, no se borra. Lo que Lean sí hace es
  demostrarla, y decir en qué paso entra el tercero excluido (abajo).
- **Muchas «sin relación» son de grano del ancla**, no de flecha mala:
  `Set.Icc` pide `Preorder`, no `PartialOrder`; `IsStrictOrderedRing` pide
  `Semiring`, no `Ring`. Desde el 02-10 eso lo decide y lo certifica Lean.
- **Lo compartido**: 11 dependencias no se podían juzgar porque el padre
  ofrecía en su vocabulario todo lo que denota el hijo (`group-theory` ofrece
  `Subgroup`). Con la regla del 02-10 se juzgan; y `algebraic-geometry` y
  `schemes` resultan ser dos nodos para un solo objeto de Lean, `Scheme`.
- **Ampliar la definición de verdad por otro lado gana poco.** Admitir «b es
  instancia de a» añadiría 6 flechas (nulo 2,7 %); «de a se construye b»,
  10 (nulo 2,9 %); las dos juntas, 14, con un nulo del 4,2 %. Las tres
  pasarían la puerta, y ninguna se adopta: están medidas en `data/verdad.json` y
  no certifican nada.
- **La proyección a la base, vista por Lean**: en 106 conceptos el área
  declarada coincide con la de los módulos donde se declaran sus anclas; en 63
  no, casi siempre porque la categoría curada es más gruesa (`algebra` frente a
  `RingTheory`, `GroupTheory`, `LinearAlgebra`…).
- **Forma y verdad juntas, en cada orden**: de los 33 colímites que el grafo registra, sólo
  8 lo siguen siendo si el orden contiene únicamente aristas verdaderas; 9
  con el grano certificado y 11 con grano y teorema. Son los del orden de
  estudio. El orden de Lean tiene los suyos, calculados en él: 16, de los que
  11 valen también en el de estudio y 13 se sostienen solo con aristas
  certificadas. El kernel los confirma todos (abajo, «La forma, sobre la verdad»).
- **La lista de hechos ya es una fibra** con la regla «el enunciado del lema
  menciona la constante»: de 312 346 teoremas, cada concepto recibe los que
  mencionan su ancla.

Fuera de esta pasada, con su motivo: las 579 aristas de un concepto a una
táctica afirman que la táctica *cierra* enunciados de ese concepto, y eso se
decide ejecutándola en la categoría de estados de prueba.

Y para **crecer el grafo curado desde Mathlib**, el mapa de huecos:

```bash
python -m scripts.huecos_de_curacion   # -> data/huecos_de_curacion.json
```

Por cada rama de Mathlib con 200 teoremas o más, cuánto cubren *de verdad*
los curados —los teoremas bajo sus módulos ancla, no la rama entera— y qué
sustantivos de la rama, con nombre que existe, no ofrece aún ningún concepto.
El 79,8 % de cobertura cuenta una rama como cubierta si un concepto toca un
módulo dentro; bajo un ancla curada cae el **7,1 %**. Las ramas con más
territorio sin ancla: `Algebra.Order`, `Algebra.Group`,
`Analysis.SpecialFunctions`. Qué entra lo decide una persona: la marca, las palabras en
español y su sitio entre los demás son lo que Mathlib no puede dar.

### Lo que Lean no confirma: grano, teorema, narrativa o navegación

«Sin relación» no decía por qué. Desde el 02-10-2026 Lean lo separa con dos
relaciones más (`#volcar_clases` en `Relaciones.lean`), con la puerta de
siempre y cada regla escrita en la cabecera de `scripts/verdad_en_lean.py`
antes de medir:

- **grano**: la dependencia existe un escalón más arriba o más abajo en la
  jerarquía de estructuras (`extends`). Mathlib enuncia cada cosa con la
  estructura más débil que basta: `IsStrictOrderedRing` pide `Semiring`, no
  `Ring`.
- **teorema**: el vínculo no está en ninguna definición sino en un
  enunciado. En la teoría de tipos de Lean el tipo de un teorema *es* la
  proposición que afirma, y su prueba es un término de ese tipo que el kernel
  ya comprobó al compilar Mathlib; por la irrelevancia de las pruebas, todo lo
  que el teorema dice está en su tipo, y sólo el tipo se mira. La forma que
  pasa: un teorema cuya conclusión es la propiedad de uno de los dos, que
  menciona al otro fuera del contexto de instancias, y que es **de b** —se
  declara en su territorio—. Abel–Ruffini, `solvableByRad.isSolvable`, une
  `solvable-groups` y `galois-theory`.
- **narrativa**: sale de `zfc-axioms` o de `sets` y Lean no la sostiene así.
  Es la narrativa conjuntista del estudiante: se muestra.
- **navegación**: ni definición, ni grano, ni teorema así. Puede ser orden de
  estudio o matemática que Mathlib aún no formaliza; Lean no distingue entre
  las dos.

```
relación ampliada «verdadera o X»     dependencias      nulo   factor
grano, un escalón                        39,9 %      2,5 %     15,6   pasa   
grano, toda la jerarquía                 41,9 %      5,4 %      7,7   no pasa   
teorema, en el tipo                      76,3 %     20,8 %      3,7   no pasa   
teorema, fuera de las instancias         69,0 %     15,7 %      4,4   no pasa   
teorema, como conclusión                 53,2 %      6,3 %      8,4   no pasa   
teorema, como conclusión, de b           51,2 %      2,9 %     17,9   pasa   nulo nuevo
teorema, como conclusión, del directorio   46,8 %      2,0 %     23,1   pasa   nulo nuevo
```

**El grano de un escalón pasa, y se certifica**: `afirma_grano` decide en cada
compilación 3 dependencias más. **La relación de teorema pasa en la forma
T4** —un teorema de b que concluye la propiedad de uno y menciona al otro—, y
como esa forma se pensó después de ver el nulo de T3, se midió contra un nulo
NUEVO de 600 pares: 51,2 % frente a 2,9 %. Se certifica con `afirma_teorema`,
que nombra su teorema testigo; Lean vuelve a comprobar en cada compilación que
ese enunciado une a los dos. Las formas más laxas no pasan: Mathlib tiene
enunciados que relacionan demasiados pares. Las 122 «sin relación» quedan en
3 de grano, 26 de teorema, 16 de narrativa y 77 de navegación.

#### Las 21 aristas que tumban los colímites

De los 33 colímites, 8 siguen siéndolo sobre aristas verdaderas, 1 cae
sólo por falta de denotación (`homotopy-type-theory`: `cic` no denota nada) y
**24 caen por 21 aristas** que Lean juzgó y no confirmó con la verdad estricta.
Estos colímites son los del orden de estudio —dependencias, especializaciones
y flechas de estudio—, que es el del sistema. De esas 21, 1 son de
grano y 6 de teorema —certificadas desde el 02-10, y con ellas sobreviven
11 colímites— y 14 son de navegación:

| arista | clase | certificada | colímites que tumba | testigo |
|---|---|---|---|---|
| `ring-theory → ordered-rings` | grano | sí | 1 | `IsStrictOrderedRing` necesita `Semiring`, antepasada de `Ring` |
| `point-set-topology → ergodic-theory` | teorema | sí | 3 | `MonoidHom.ergodic_of_dense_iUnion_preimage_one` |
| `exact-sequences → derived-category` | teorema | sí | 2 | `DerivedCategory.HomologySequence.exact₃` |
| `exact-sequences → homological-algebra` | teorema | sí | 2 | `HomologicalComplex.cycles_left_exact` |
| `field-extensions → number-fields` | teorema | sí | 1 | `NumberField.of_intermediateField` |
| `linear-algebra → convexity` | teorema | sí | 1 | `Submodule.convex` |
| `solvable-groups → galois-theory` | teorema | sí | 1 | `solvableByRad.isSolvable` |
| `algebraic-number-theory → arithmetic-geometry` | navegación | no | 9 | ningún teorema menciona a los dos |
| `field-theory → arithmetic-geometry` | navegación | no | 6 | 6 teoremas los mencionan; ninguno concluye uno desde el otro |
| `algebraic-topology → derived-category` | navegación | no | 3 | ningún teorema menciona a los dos |
| `homological-algebra → derived-category` | navegación | no | 3 | 17 teoremas los mencionan; ninguno concluye uno desde el otro |
| `probability-theory → ergodic-theory` | navegación | no | 2 | ningún teorema menciona a los dos |
| `algebraic-number-theory → number-fields` | navegación | no | 1 | 327 teoremas los mencionan, uno solo como instancia |
| `complex-analysis → complex-geometry` | navegación | no | 1 | 1 teorema los menciona; no concluye uno desde el otro |
| `differential-geometry → complex-geometry` | navegación | no | 1 | 44 teoremas los mencionan, uno solo como instancia |
| `functional-analysis → operator-theory` | navegación | no | 1 | 1 teorema los menciona, uno solo como instancia |
| `functors → algebraic-geometry` | navegación | no | 1 | 200 teoremas los mencionan; ninguno concluye uno desde el otro |
| `functors → operator-theory` | navegación | no | 1 | 1 teorema los menciona; no concluye uno desde el otro |
| `ideals-quotient-rings → affine-varieties` | navegación | no | 1 | ningún teorema menciona a los dos |
| `ordered-rings → convexity` | navegación | no | 1 | 140 teoremas los mencionan, uno solo como instancia |
| `ordinals → descriptive-set-theory` | navegación | no | 1 | ningún teorema menciona a los dos |

Una arista «tumba» un colímite si está en un camino de una de sus patas, y
esa pata, quitadas las aristas que Lean juzgó y no confirmó, ya no llega al
ápice. Las de navegación se decidieron el 02-10: son flechas de estudio, el
grafo las conserva porque lo hacen navegable, y los colímites que sostienen
son hechos del orden de estudio, no de Lean. Los del orden de Lean se
calculan aparte (abajo).

### La narrativa conjuntista, mostrada en Lean

El estudiante aprende matemáticas en la narrativa de conjuntos: todo es un
conjunto, un objeto unido a su complemento completa el universo, ZFC es el
suelo. Lean construye sobre otra cosa —universos, tipos de función
dependientes y tipos inductivos, con un núcleo de lógica intuicionista—, y el
propio Lean declara en su preludio el axioma de elección (`Classical.choice`)
y deduce de él, en `Init/Classical.lean`, el tercero excluido (`Classical.em`,
por el teorema de Diaconescu); Mathlib lo usa con libertad. Las dos narrativas no
se excluyen: `MetamathProver/Verdad/Narrativa.lean` escribe cada hecho de la
conjuntista como un teorema de Lean, con la prueba más corta posible, y Lean
dice de cada uno de qué axiomas depende su prueba. Entra en la compilación por
defecto.

```bash
python -m scripts.narrativa_en_lean   # -> data/narrativa.json
```

| hecho de la narrativa | teorema | su prueba usa el tercero excluido | axiomas |
|---|---|---|---|
| Un conjunto de elementos de `α` ES un predicado sobre `α` | `conjunto_es_predicado` | no | ninguno |
| Pertenecer es cumplir el predicado | `pertenecer_es_cumplir` | no | ninguno |
| Un objeto y su complemento no se cortan | `inter_compl_vacio` | no | `propext`, `Quot.sound` |
| Un objeto unido a su complemento completa el universo | `union_compl_universo` | **sí** | `propext`, `Classical.choice`, `Quot.sound` |
| Todo conjunto está dentro del complemento de su complemento | `sub_compl_compl` | no | ninguno |
| El complemento del complemento es el conjunto | `compl_compl_es` | **sí** | `propext`, `Classical.choice`, `Quot.sound` |
| Extensionalidad | `zfc_extensionalidad` | no | `propext`, `Quot.sound` |
| Conjunto vacío | `zfc_vacio` | no | `propext` |
| Par | `zfc_par` | no | `propext`, `Quot.sound` |
| Unión | `zfc_union` | no | `propext`, `Quot.sound` |
| Partes | `zfc_partes` | no | `propext`, `Quot.sound` |
| Separación | `zfc_separacion` | no | `propext`, `Quot.sound` |
| Reemplazo | `zfc_reemplazo` | no | `propext`, `Quot.sound` |
| Infinito | `zfc_infinito` | no | `propext`, `Quot.sound` |
| Regularidad | `zfc_regularidad` | **sí** | `propext`, `Classical.choice`, `Quot.sound` |

3 de los 15 tienen una prueba que pasa por `Classical.choice`, que es
por donde entra el tercero excluido. La frontera que el estudiante tiene que
ver: la prueba de `s ∩ sᶜ = ∅` no lo usa y la de `s ∪ sᶜ = univ` sí —para cada
`x` decide si `x ∈ s`—; de los 9 axiomas de ZF que hay aquí, 8
tienen una prueba sin él; la de `zfc_regularidad` lo usa. `#print axioms` dice lo que la prueba usa,
no lo que el enunciado necesita, y eso último aquí no está demostrado. Las
pruebas son mínimas a propósito: las de Mathlib pasan casi siempre por
estructuras clásicas, y `Set.inter_compl_self` depende de `Classical.choice`
aunque su enunciado no lo necesite.

### La cadena de la prueba, paso a paso

Un teorema es una definición cuyo tipo es una proposición, y eso al alumno no
le basta: tiene que ver que la prueba es una cadena lógica consistente y
entender cada paso. `nucleo/lean/cadena.py` se la pide a la sesión de Lean
(el `allTactics` del REPL) sobre una prueba ya verificada, y devuelve, paso a
paso, lo que se tenía —hipótesis ⊢ meta—, la táctica, el hecho de la
biblioteca o la regla lógica que usó **con su enunciado**, y lo que quedó. Lean
imprime los objetivos con la notación de conjuntos, así que la cadena se lee
en la narrativa del estudiante; y cada paso dice si razonó clásicamente.

```bash
python -m scripts.cadena_de_la_prueba   # dos leyes de De Morgan -> data/cadena_ejemplo.json
```

En `(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ` ningún paso es clásico. En `(A ∩ B)ᶜ = Aᶜ ∪ Bᶜ` uno lo
es, y Lean lo señala:

```
Paso 5 · `by_cases ha : x ∈ A`
  usa:       by_cases — ∀ {p q : Prop}, (p → q) → (¬p → q) → q
  CLÁSICO:   este paso usa Classical.propDecidable (tercero excluido)
```

El paso que traduce conjuntos a lógica sale con sus tres enunciados —
`x ∈ sᶜ ↔ x ∉ s`, `x ∈ a ∪ b ↔ x ∈ a ∨ x ∈ b`, `x ∈ a ∩ b ↔ x ∈ a ∧ x ∈ b`—, y
cada regla lógica con la suya (`Iff.intro`, `Or.inl`, `And.intro`). La cadena
no certifica: el sello sigue saliendo del fichero. Todavía no llega al alumno
en el camino servido.

### La forma, sobre la verdad

Los teoremas de `CategoryFoundations/` demuestran la forma —ser colímite es
ser join en un preorden delgado— para cualquier grafo. Desde el 02-10-2026 hay
dos órdenes sobre los mismos objetos (`nucleo/graph/ordenes.py`), y cada
colímite dice en cuál vale. `scripts/forma_sobre_verdad.py` los calcula en cada
uno y a cada colímite que afirma se lo pide al kernel con `decide`:

| orden | aristas del orden | colímites | el kernel confirma |
|---|---|---|---|
| de estudio, el del sistema | 722 | 33 | 33 |
| de Lean | 627 | 16 | 16 |
| de Lean, solo lo certificado | 263 | 13 | 13 |

Y los del orden de estudio, restringido a lo que Lean certifica, en tres niveles:

| nivel de verdad | aristas del orden | colímites que siguen | el kernel confirma |
|---|---|---|---|
| estricta | 235 | 8 | 8 |
| con grano | 238 | 9 | 9 |
| con grano y teorema | 264 | 11 | 11 |

Al hacerlo apareció un fallo del verificador: el enunciado que se le daba a
Lean miraba aristas DIRECTAS y Python decide sobre CAMINOS. Así refutaba un
colímite correcto cuya pata es un camino, y —peor— confirmaba uno incorrecto
cuya cota rival solo se alcanza por un camino. Desde el 02-10 viaja el orden
delgado entero, y dos tests fijan los dos sentidos.

### La emergencia de Ehresmann, buscada en todo el grafo: no aparece

> Fuera del marco del proyecto desde el 26-10-2026: ni la complexificación ni
> la emergencia de Ehresmann cuentan como criterio ni como vocabulario. La
> sección se conserva como registro de lo que se buscó y de lo que Lean dijo.

Lo que el grafo llamaba emergencia aparecía y desaparecía con cada flecha
corregida: un objeto de orden 3 cayó el 28-09 y uno de orden 2 el 02-10. Era
el modelo, no la matemática. En Ehresmann, un objeto emerge cuando su orden de
complejidad sube porque un enlace COMPLEJO —compuesto de enlaces simples a
través de un objeto multifacético, que no es simple— impide aplanar su
descomposición. Tres resultados en Lean dicen dónde puede estar eso y dónde no:

- en una categoría delgada nada sube de orden 1: el colímite es el supremo y el
  supremo es asociativo (`Complexificacion.lean`, `lub_de_lubs`);
- la complexificación LIBRE, con pregavillas, tampoco: todo enlace que entra en
  el objeto nuevo pasa por una componente, dos descomposiciones del mismo
  objeto están conectadas y, por densidad, todo es colímite de la base
  (`ComplexificacionLibre.lean`);
- un cluster de Ehresmann es un morfismo entre los objetos libres de dos
  patrones, y con ligaduras DECLARADAS todo es un `MESData`: la multiplicidad
  no se construye, se declara, y un enlace complejo la exige
  (`MultiplicidadDeclarada.lean`).

`nucleo/graph/multiplicidad_declarada.py` lo calcula sobre TODO el grafo, sin
delgadez: un morfismo es la firma de un camino —solo las 15 aristas de
construcción, como H_* y H^* o los tres funtores de grupos a anillos,
distinguen caminos—, los enlaces distinguidos de una descomposición son los de
su lectura y las áreas no son partes. Con tres declaraciones de qué es una
descomposición:

```bash
python -m scripts.construcciones_en_lean   # las construcciones de Mathlib (~1 min de Lean)
python -m scripts.emergencia_de_ehresmann  # las tres declaraciones y su nulo
```

| descomposiciones | cuántas | multifacéticos | enlaces complejos | emergentes | bloqueados sin explicar |
|---|---|---|---|---|---|
| los colímites de cada orden | 49 | `arithmetic-geometry`, `ergodic-theory`, `field-theory`, `ring-theory` | 0 | 0 | 2 |
| predecesores en cada lectura | 69 | `ergodic-theory`, `homological-algebra` | 9 | 0 | 13 |
| decididas por Lean | 29 | `linear-algebra`, `universal-properties` | 1 | 0 | 13 |

- **Lo que declaraba la maquinaria delgada** —los colímites de cada orden— da
  objetos multifacéticos pero ningún enlace complejo.
- **Lo que declaramos nosotros** —cada concepto, colímite de sus predecesores
  en cada lectura— da 9 enlaces complejos, ninguno dentro de un patrón: no
  emerge nada. Y no bate a su nulo, escrito antes de mirar: con la lectura de
  cada flecha barajada, la mediana es 2 y el percentil 95 20.
- **Lo que decide Lean** —los predecesores certificados y las construcciones
  que Mathlib demuestra equivalentes, leídas con `#volcar_construcciones` en
  `Verdad/Construcciones.lean`— da 2 objetos multifacéticos, `linear-algebra` y `universal-properties`: cada uno tiene
  varias descomposiciones que Mathlib demuestra equivalentes, sin cluster
  entre ellas. Sus testigos: `linear-algebra`: `CharacterModule.homEquiv`, `dualTensorHomEquiv`, `dualTensorHomEquivOfBasis`; `universal-properties`: `CategoryTheory.Limits.Cocone.isColimitYonedaEquiv`, `CategoryTheory.Limits.Cone.isLimitCoyonedaEquiv`, `CategoryTheory.Limits.IsLimit.postcomposeHomEquiv`, `CategoryTheory.Limits.IsLimit.postcomposeInvEquiv`, `CategoryTheory.Limits.PullbackCone.isLimitCoyonedaEquiv`, `CategoryTheory.Limits.PushoutCocone.isColimitYonedaEquiv`, `CategoryTheory.WithTerminal.isLimitEquiv`. Por `universal-properties` pasa un enlace complejo, de `duality-theory` a `topos-theory`. No emerge nada.

«Bloqueado sin explicar» es un orden alto que bloquea un enlace que no es
simple ni complejo: estructura que falta declarar, no emergencia. Se publica
aparte para que nunca se confunda con ella.

**K cortada.** Una construcción está en un ciclo del carcaj, y los Hom de K
que pasan por él son infinitos: `multiplicidad_declarada.py` corta las firmas
en 4 construcciones. Las filas «los colímites de cada orden» y «predecesores
en cada lectura» valen hasta ahí y no están certificadas.

### El grafo de conceptos, su transcripción y el mapa de Lean

Lean no decide aquí la estructura entera, y es a propósito. Lo que construimos
es un **grafo de conceptos**. Como objeto matemático es un carcaj —conceptos y
flechas entre ellos— que presenta tres categorías de conceptos. Leído en `Cat`
de Mathlib, cada concepto es una categoría y cada flecha pide un funtor: esa
lectura es la **metacategoría de conceptos**, y Lean comprueba qué flechas lo
tienen (`CategoryFoundations/CarcajEnCat.lean` y
`Verdad/CarcajEnCatCertificado.lean`). Los conceptos, el orden de estudio y la
narrativa son nuestros. Lean y Mathlib son los mapas que lo robustecen:
arbitran si lo que afirma de la matemática es verdad, señalan lo que le falta
y dejan ver lo que es solo suyo.

Un **carcaj** (*quiver*) es lo mínimo que hace falta para hablar de flechas:
unos objetos, y unas flechas entre ellos, cada una con un origen y un destino.
Puede haber varias entre los mismos dos objetos y no hay regla para
componerlas: todavía no es una categoría, pero las **presenta**. La primera es
la de sus caminos, en la que componer es encadenar flechas y la identidad de
cada objeto es el camino vacío. Las demás salen de decidir qué caminos cuentan
como el mismo: si todos los que tienen el mismo origen y destino, un
**orden**, una categoría delgada; si solo los que pasan por las mismas
construcciones, **K**, la categoría de firmas, que no lo es. El nuestro es un
carcaj etiquetado —cada flecha lleva su tipo, y algunas su construcción— y
presenta tres: el orden de estudio (dependencias y flechas de estudio), el
orden de Lean (solo las dependencias) y K.

Hay tres objetos, y conviene no mezclarlos:

| | qué es | de quién |
|---|---|---|
| **el carcaj** | el grafo vivo que carga el runtime (`nucleo/pillars/math_domains.py`): 367 objetos y 1 320 flechas —633 de dependencia, 97 de estudio, 583 traducciones y 7 analogías— | nuestro |
| **su transcripción a Lean** | el mismo carcaj como datos de Lean (`Verdad/LasDosCategorias.lean`), generado desde el grafo vivo con su huella: 367 nombres, 722 flechas en el orden de estudio, 627 en el de Lean y 1 320 en K, cada una con su firma | nuestra, escrita en Lean; no es parte de Mathlib |
| **el mapa de Lean** | las declaraciones de Mathlib y lo que el kernel comprueba entre ellas: una estructura extiende a otra, una definición usa otra, una instancia realiza una clase. En la jerarquía algebraica, 70 clases en un orden parcial | de Mathlib: no lo hicimos, lo leemos |

En un orden, las flechas paralelas cuentan una vez: las 633 dependencias dan
627 flechas en el orden de Lean porque las 4 de `group-theory` a `ring-theory`
son una sola, y también las 4 de `ring-theory` a `field-theory`. En K siguen
siendo distintas, porque cada una lleva su construcción.

**Por qué Lean tiene que leer nuestro carcaj.** «El orden de estudio es un
orden parcial» es un enunciado matemático sobre un objeto concreto: estos 367
conceptos y estas 722 flechas. Python lo calcula, pero calcular no es
demostrar, y Lean solo demuestra cosas de objetos escritos en Lean: por eso el
carcaj se transcribe. Desde entonces es un teorema que el kernel vuelve a
comprobar en cada compilación (`estudio_delgada`, `lean_esqueletica`,
`K_no_es_delgada`). Y en una misma demostración caben nuestra categoría y la
de Mathlib: así se demostró que la correspondencia que las une, la denotación
F, no es un funtor (`F_no_es_funtor`).

**El triángulo conmuta.** Del carcaj a Mathlib hay dos caminos. El directo, F,
es el que usa el sistema: Python nombra cada flecha y Lean la decide sobre las
constantes que denotan sus extremos. El otro pasa por la transcripción, τ:
Lean lee sus propios datos y aplica ahí la misma denotación, F′. Si dan lo
mismo —F = F′ ∘ τ—, lo que Lean demuestra de la transcripción vale para el
carcaj. `#triangulo` (`Verdad/Triangulo.lean`) lo comprueba: los 367 objetos
de la transcripción son los del carcaj, sin repetir; en el orden de Lean, las
627 flechas tienen el mismo veredicto por los dos caminos y no falta ninguna;
en el de estudio coinciden las 722, y la única que el camino directo juzgó y
ese orden no tiene es `homological-algebra-cat → homological-algebra`: la
anula la flecha de estudio que va al revés —en ese orden manda ella—, y sigue
en el orden de Lean. Si deja de conmutar, `lake build` falla con el nombre de
la flecha.

```bash
python -m scripts.dos_categorias_en_lean   # la transcripción y sus teoremas
python -m scripts.triangulo_en_lean        # el triángulo (~1 min de Lean)
```

Ninguna librería de teoría de categorías en Python: la categoría, los
funtores, los colímites, la complexificación y los clusters son código del
proyecto, y lo que afirman está demostrado en Lean. En Lean sí se usa Mathlib,
y ahí cada paso lo verifica el kernel.

### La primera tanda desde el mapa: once conceptos, cinco hablan

El mapa de huecos señaló el núcleo —conjuntos, órdenes, sumatorias, funciones
elementales— y de ahí salieron **once conceptos**, cada uno con su veredicto
categórico y sus nombres preguntados a Lean: `sets`, `monoids`,
`partial-orders`, `ordered-rings`, `finite-sets`, `finite-sums`, `intervals`,
`convexity`, `exponential-logarithm`, `trigonometric-functions` y
`monoidal-categories`. Con sus padres entran cuatro flechas hacia conceptos que
ya estaban: `monoids → group-theory`, `ordered-rings → real-analysis`,
`convexity → convex-optimization` y `finite-sums → sequences-series`.

**La puerta se escribió antes de medir, y dijo que no.** En los bancos
restringidos a los 26 módulos de la tanda:

```
                        sin la tanda      con ella       aciertos
docstrings de su zona      1,76 %    →     3,77 %        10 → 25
Herald de su zona         20,45 %    →    19,75 %       246 → 280
ProofNet                  23,88 %    →    23,91 %       230 → 231
```

La puerta pedía que ninguna precisión bajara, y la de Herald baja 0,70 puntos.
Pero esos bancos casi no contienen el terreno de la tanda —sumatorias,
exponenciales, desigualdades—, y **un banco que no contiene el fenómeno no
puede medirlo**. Se midió entonces sobre 4 000 problemas de concurso de
LeanWorkbook, concepto a concepto, con el resto de la tanda callado:

```
                                  precisión   aciertos
la tanda entera, callada            7,41 %       334
  + finite-sums                     7,97 %       367
  + trigonometric-functions         7,61 %       347
  + exponential-logarithm           7,48 %       339
  + finite-sets                     7,46 %       337
  + convexity                       7,40 %       334
  + intervals                       7,39 %       335
  + sets, monoids, partial-orders,
    ordered-rings o monoidal-cat.   7,41 %       334     no cambian nada
```

**Hablan cinco y callan seis.** Lo decidió una persona con las dos mediciones
delante, y quedó escrito con su coste en `data/puerta_tanda.json`: hablan
`finite-sums`, `trigonometric-functions` y `exponential-logarithm`, que ganan
en concurso, y `finite-sets` y `convexity`, que ganan en su zona. Los otros
seis están en el grafo con sus flechas, su veredicto y sus palabras clave, pero
**no ofrecen nombres al prompt** —`CALLAN_EN_EL_PROMPT`, que el runtime y los
bancos leen con la misma función, `ofrece_nombres()`— hasta que un banco que
contenga su terreno diga que aportan. Con los cinco, LeanWorkbook pasa de 334 a
388 aciertos (7,41 → 8,26 %) a cambio de los 0,70 puntos de Herald.

**Y en el global, la segunda condición del criterio de aceptación** —que la
tanda no baje la cifra del banco entero—, sube en los dos:

```
                              sin la tanda   con ella    aciertos
docstrings, Mathlib entero       5,01 %   →   5,18 %     6 029 → 6 336
Herald entero                   10,56 %   →  11,02 %    14 109 → 15 519
```

La caída de Herald es local a la zona de la tanda; fuera de ella, lo que se
gana en sumatorias, funciones elementales y conjuntos finitos pesa más.

Lo que la tanda movió en el grafo, además del vocabulario:

- **Un objeto nuevo de orden 2.** `convexity` es colímite de `linear-algebra`
  y `ordered-rings` —un conjunto convexo vive en un espacio vectorial sobre un
  cuerpo ordenado— y es el tercer objeto de orden 2, con `affine-varieties` y
  `graded-objects`. El orden máximo sigue en 2. No es emergente, aunque aquí
  se dijo hasta el 15-10-2026: lo que impide aplanarlo es un enlace sin
  explicar, no uno complejo (sección de Ehresmann).
- **Los conos de área crecieron, y la guardia se revisó.** `ordered-rings →
  real-analysis` une álgebra y análisis: el cono de `area-algebra` pasó de 77
  a 132 nodos, y un nodo cae de media en 2,22 conos de área (antes 1,54). La
  guardia de `tests/test_aciclicidad.py` medía conos y se rompió; ahora mide lo
  que el runtime usa —los miembros directos: 9,5 de mediana, 36 el mayor, 1,00
  áreas por nodo— y otro test comprueba la premisa: nada en `nucleo/` recorre el
  cono entero de un área.
- **El DAG de imports no puede juzgar estas flechas.** Las 15 curadas nuevas que
  se pueden medir salen todas confirmadas, y aun así el factor baja de 2,43× a
  2,09×: a `sets`, `monoids` o `partial-orders` los importa el 100 % de los
  módulos, así que su nulo es del 100 % y confirmarlas no dice nada, ni a favor
  ni en contra.
- **Los viajes pasaron de 0,91× a 1,45× en bruto (29-09-2026).** Su nulo iba
  escrito a mano; medido, eran 108 de 1 439 contra un 8,3 % de azar (0,91×) y
  pasaron a 166 de 1 651 contra un 7,0 % (1,45×). Los nuevos los sostienen `sets` y la
  puerta `area-ordertheory`. (Esa razón la inflaban los pares mutuos, que al
  barajar abundan y donde no hay viaje posible. Medidos el 11-12-2026 donde un
  viaje es posible, son 161, sólo 18 cartesianos, y salen por encima de un
  reparto al azar del tamaño de cada área —entre 1,7× y 2,1× a igualdad de
  población, en tres tandas de 200 barajas—, sin alcanzar el criterio de
  `scripts/nulo_estratificado.py`. Y ese exceso lo ponen las dos áreas a las
  que llevan `sets` y la puerta: SetTheory recibe 46 viajes donde el azar
  daría 6,2, y OrderTheory 31 donde daría 5,1; sin ellas, 84 contra 84,3, lo
  del azar:
  `data/nulo_estratificado.json` y la cabecera de `nucleo/graph/viaje.py`.)
- **Queda un desajuste abierto.** `partial-orders` e `intervals` cuelgan de la
  puerta de `OrderTheory` pero declaran área `SetTheory`, porque ninguna
  categoría curada da `OrderTheory`. Es el desajuste que ya tenían otros 60
  conceptos; con estos, 62.

```bash
python -m scripts.proponer_tanda              # los candidatos, sondeados en Lean
python -m scripts.puerta_de_tanda --antes     # la puerta, con el grafo de antes
python -m scripts.puerta_de_tanda --despues   #   y con el de después
python -m scripts.puerta_de_concurso          # LeanWorkbook, concepto a concepto
```

### La tercera tanda: la jerarquía algebraica de Mathlib, entera

El piloto de las dos categorías leyó de Lean las 70 clases de un argumento de
`Mathlib.Algebra.{Group,GroupWithZero,Ring,Field}.Defs`, y el grafo nombraba 8.
La tanda 3 (03-10-2026) las asoció **todas** a conceptos, con reglas escritas
antes de medir en `scripts/tanda_3.py`:

- **Cuatro conceptos nuevos**, cada uno una familia de clases: `semigroups`
  (14), `monoids-with-zero` (7), `semirings` (9) y `division-rings` (2). Con
  ellos entran **siete dependencias, y Lean da por verdaderas las siete**, cada
  una por un `extends` de Mathlib: `Monoid` extiende `Semigroup`,
  `MonoidWithZero` extiende `Monoid`, `Semiring` extiende `MonoidWithZero`,
  `Ring` extiende `Semiring`, `DivisionRing` extiende `Ring` y
  `MonoidWithZero`, y `Field` extiende `DivisionRing`.
- **Las otras 30 clases, como anclas** de `monoids`, `group-theory`,
  `ring-theory` y `field-theory`: `AddMonoid`, `AddGroup`, `NonUnitalRing`,
  `Semifield`… Un ancla es un canal nuevo de la etiqueta (`Etiqueta.anclas`):
  denota el concepto para la correspondencia F y **no llega al prompt** ni al
  selector de módulos.
- **Diez conceptos que no denotaban nada, anclados** —`yoneda-lemma`,
  `compactness-theorem`, `quadratic-residues`…— con constantes que Lean
  comprobó, y **diez que se quedan sin ancla, cada uno con su motivo**: ramas
  cuyos temas ya son nodos propios (`computability-theory`,
  `enumerative-combinatorics`), un objeto que Mathlib no tiene
  (`homotopy-theory`, decidido como Top[W⁻¹]), un teorema que no está en
  Mathlib (`prime-number-theorem`).

**Hoy las 70 clases tienen concepto, y 172 de los 204 conceptos curados
denotan algo en Lean** (antes, 158 de 200).

La puerta se escribió antes de medir, con la regla «neutra»: los cuatro
conceptos callan en el prompt, así que lo que se ofrece al modelo tenía que
quedar igual. Quedó igual hasta el decimal:

```
                        sin la tanda      con ella
ProofNet                   23,91 %    →    23,91 %    231 aciertos
docstrings de su zona       3,57 %    →     3,57 %
Herald de su zona           0,00 %    →     0,00 %
```

Lo que **la puerta no mide** se midió aparte, y obligó a una corrección. Los
cuatro primeros conceptos eligen los módulos que importa Lean, y los cinco
primeros van de contexto al prompt. El concepto de los monoides con cero se
llamaba `groups-with-zero`, y el token «groups» lo metía entre las cuatro
primeras en 7 de los 371 ejercicios de ProofNet, todos de grupos: ganaba los
empates porque es de nivel 1, y el cargador ordena por nivel. Se llama
`monoids-with-zero`, que es lo que su etiqueta dice que es su objeto, y ya no
entra en ninguno.

Lo que la tanda movió en el grafo:

- **F sigue sin ser un funtor, por otra razón, y está demostrado.** Con
  conceptos que denotan varias clases ya no basta con que `Group` no esté
  debajo de `Ring`: group-theory puede elegir `AddGroup`. `F_no_es_funtor`
  demuestra que ninguna elección de una clase por concepto respeta a la vez
  `monoids → monoids-with-zero`, que pide un monoide multiplicativo, y
  `monoids → group-theory → abelian-groups → ring-theory`, que pide uno
  aditivo. Cada flecha, sola, admite alguna elección.
- **Vuelve el orden 3, y esta vez no es una flecha al revés.** `ring-theory`
  pasa a ser colímite de `{group-theory, semirings}` y de `{abelian-groups,
  semirings}`; `ordered-rings` sube a 2 y `convexity` a 3. Los colímites
  registrados pasan de 28 a 32 sin perder ninguno, y el kernel confirma los
  nuevos sobre aristas certificadas.
- **Lean juzga flechas que antes no podía.** Al anclar, 13 dependencias se
  juzgaron por primera vez: 3 verdaderas (`functors → yoneda-lemma`, `limits →
  universal-properties`, `modular-arithmetic → quadratic-residues`), 3 por un
  teorema y **7 que Lean no veía como prerrequisito** (`model-theory →
  compactness-theorem`, `divisibility-gcd → prime-factorization`…). Pasaron a
  estudio el 04-10-2026 (ver abajo).
- **Ehresmann: un multifacético más, cero emergentes.** En lo que decide Lean,
  `universal-properties` admite cinco descomposiciones sin grupo común —una es
  la caracterización de los colímites por Yoneda— y aparecen 13 enlaces
  complejos, todos por él. Dos de esas descomposiciones metían a
  `arithmetic-geometry` solo por `CategoryTheory.Over`, una constante genérica
  de su denotación: era un artefacto, y el 04-10-2026 salió (ver abajo).

**Las cuatro decisiones del 04-10-2026.** La tanda dejó cuatro preguntas que
eran del usuario, y las contestó él con lo que Lean midió:

- **Las 7 dependencias que Lean no veía pasan a `STUDY`**, con la regla del
  02-10 para la navegación. Antes se midió a qué distancia está cada una
  (`tmp/sonda_siete.lean`, la misma regla de `menciona`): dos son
  prerrequisitos de verdad pero a tres pasos —la compacidad habla de
  `IsSatisfiable`, que usa `ModelType`, que usa `Structure`; la ley fuerte pide
  `IdentDistrib`, que usa `AEMeasurable`, que usa `Measurable`— y la relación de
  Lean es de un paso a propósito; las otras cinco no tienen relación ni a
  cuatro pasos, en ningún sentido. `test_en_el_orden_de_lean_no_queda_navegacion`
  impide que vuelva a quedar una flecha así sin decidir.
- **El diamante de los cuerpos, declarado** en
  `no_delgado.RELACIONES_DECLARADAS`: el anillo de un cuerpo es el mismo por
  `CommRing` que por `DivisionRing`, y Lean lo da por `rfl`
  (`JerarquiaCategoria.lean`). Se cierra el hueco que abrió `division-rings`:
  `field-theory` es colímite de {commutative-algebra, ring-theory,
  division-rings}, el único colímite que necesita una relación declarada (en la
  categoría libre es solo cota superior, y el test lo nombra).
- **`CategoryTheory.Over` sale de `arithmetic-geometry`.** Sin nada en su lugar
  el concepto denotaría solo `AlgebraicGeometry.Scheme`, lo mismo que
  `algebraic-geometry`: para Lean, el mismo nodo. Lo distingue lo que dice su
  objeto, «separado y de tipo finito», con dos anclas
  (`AlgebraicGeometry.IsSeparated`, `LocallyOfFiniteType`). Resultado: los
  enlaces complejos de Ehresmann bajan de 13 a 1 —doce eran el artefacto—, Lean
  confirma una flecha de estudio, `algebraic-geometry ⇒ arithmetic-geometry`, y
  ProofNet sale idéntico al decimal. `Over` vuelve al grafo en su sitio: la rama
  `CategoryTheory.Comma` se quedó sin concepto que la cubriera, y el generador
  le dio su nodo, `mathlib-categorytheory-comma` (367 nodos).
- **El mapa de módulos, al día.** Llevaba sin rehacerse desde antes de la tanda
  2: `exponential-logarithm` ofrecía `Real.exp` y `trigonometric-functions`
  `Real.sin` sin su módulo —el fallo «nombre ofrecido sin import»—, y los cuatro
  conceptos nuevos no estaban. No cambia lo que importa Lean para lo que callan:
  solo se importa el módulo de lo que el prompt ofrece. El guardián
  `test_quien_da_nombre_al_prompt_tiene_que_dar_modulo` baja su tope de 8 a 2,
  los dos que no tienen módulo en esta Mathlib.

Y una corrección de instrumento: el kernel no daba veredicto sobre un colímite
del orden de estudio —`ring-theory` sobre {abelian-groups, group-theory,
semirings}, 404 morfismos consultados— porque `decide` agotaba el presupuesto
de cómputo por defecto (`maxHeartbeats`). Con el presupuesto subido lo confirma:
era un límite de recursos, no de lógica.

```bash
python -m scripts.tanda_3                      # verifica en Lean las 96 constantes
python -m scripts.puerta_de_tanda --despues --propuesta data/tanda_3_propuesta.json \
       --salida data/puerta_tanda_3.json --filas data/_puerta_tanda_3_filas.json
python -m scripts.dos_categorias_en_lean       # F_no_es_funtor, para toda elección
```

---

## 4. La lista: 183 433 hechos

```
121 756  theorem        54 MB en disco
 50 835  lemma          1 102 conceptos distintos
 10 842  instance       3 sin enunciado utilizable (0,0 %)
```

```bash
python scripts/construir_lista_lemas.py --escribir
python scripts/construir_banco_lemas.py          # el banco de evaluación
```

### El DAG oficial, que no hubo que reconstruir

Mathlib trae la herramienta hecha, en `.lake/packages/importGraph`:

| comando | qué da |
|---|---|
| `lake exe graph` | el DAG completo — 21 446 aristas, 7 747 módulos, **0 ciclos** |
| `#min_imports` | los imports mínimos que necesita una declaración |
| `#find_home` | en qué módulo debería vivir una declaración |
| `#import_diff` | diferencia entre dos conjuntos de imports |

Al compararlo con el extractor propio apareció un fallo: el lector del fuente
metía unas 2 800 aristas falsas y con ellas un ciclo imposible de 1 255 módulos.
El oficial da cero, como debe.

### Mathlib no etiqueta por rama — etiqueta por táctica

Se buscó una anotación de área y no existe. Lo que sí hay, en 83 111 líneas y
162 atributos distintos, es qué herramienta puede usar cada lema:

```
@[simp]        40 736      @[gcongr]       575      @[continuity]  255
@[norm_cast]    2 257      @[grind]        547      @[mono]        244
@[fun_prop]     1 796      @[aesop]        286      @[measurability]
```

Es un índice *herramienta → lemas* curado por los mantenedores, y sirve: el
**42,1 %** de las premisas que citan las pruebas ya llevan `@[simp]`, y `simp`
las conoce sin que nadie se las pase. Filtrarlas movió la selección de premisas
de empatar con un prior de frecuencia (9,4 % contra 9,2 %) a superarlo
(14,0 % contra 11,7 %).

---

## 5. Lean: cinco caminos, ocho veredictos

Hay que separar dos cosas que se confundían. Lo que Lean dice abre **cinco
caminos**, y cuatro de ellos siguen trabajando; sólo al final hay un veredicto.

| lo que dice Lean | qué pasa después |
|---|---|
| falta un módulo | se repara el encabezado y se reintenta, **hasta tres rondas** |
| un error que sigue | se compila otra vez con `import Mathlib` **entero**, antes de gastar en la revisión; si así compila, la consulta sigue con Mathlib entero |
| error semántico | el error vuelve al LLM, **máximo 2 rondas**; si lo que escribe da error, otra vez con Mathlib entero |
| queda un `sorry` | entra la cascada de 12 tácticas, sobre la sesión viva de Lean; si cierra **todos**, la prueba compuesta se compila entera y el veredicto sale de ella. Si no, y tampoco lo arregla [otro intento](#otro-intento-un-aviso-y-memoria), una última búsqueda en **toda** Mathlib |
| acepta el archivo | pasa directo al veredicto |

Los reintentos **sólo se aceptan si mejoran**: nunca se sustituye un
resultado por otro peor.

El reintento con Mathlib entero existe porque la cabecera recortada —la que
hace compilar en ~15 s en vez de ~61 s— no trae todo, y lo que falta no
siempre da un error que lo nombre: una instancia (`UniformSpace ℝ`) da «failed
to synthesize», una notación (`∫`) da «expected token». Medido el 07-11-2026
sobre los 40 ERROR de la campaña del 29-10
(`data/reintento_con_mathlib_entero_2026-11-07.json`); lo gobierna el decisor
como `mathlib_entero_ante_error`.

Y que Lean compile no significa que haya demostrado lo que se preguntó. El
veredicto final tiene ocho estados, y va **delante** del texto.

| veredicto | qué significa |
|---|---|
| **`verificado`** | hay teorema y Lean acepta su prueba entera; vale igual si los `sorry` del modelo los cerró la cascada. Que ese teorema sea lo preguntado Lean no lo puede decir: [lo que sigue](#otro-intento-un-aviso-y-memoria) |
| **`parcial`** | la estructura compila y queda algún `sorry` que la cascada no pudo cerrar |
| **`refutado`** | Lean verificó la **negación** del enunciado |
| **`sin_teorema`** | Lean aceptó el archivo, pero no contiene ningún teorema |
| **`vacuo`** | hay teorema y compila, pero su conclusión es `True`: no dice nada |
| `no_verificado` | Lean lo rechazó, o el sistema no lo mandó o no lo dio por bueno, y los reintentos no lo arreglaron |
| `timeout` | Lean no terminó dentro del límite |
| `sin_entorno` | no hay `lake` instalado — no es un fallo de lógica |

`sin_teorema`, `refutado` y `vacuo` existen porque los tres se dieron: el sistema llegó a estampar
«verificado» sobre un archivo de `#check` sin teoremas, sobre la negación de lo
que se había pedido, y sobre `theorem t : True := trivial` — que compila con
exit 0 y sin una sola línea de salida. Ninguna la encontraron los tests: las dos
primeras las encontró correr el sistema contra un banco de consultas reales, y la
tercera una auditoría del camino del veredicto.

**Y lo que Lean acepta sin que quiera decir lo que parece (29-12-2026).** Hasta ese día
el chat habría dado por `verificado` que 5 < 3 de tres maneras: apagando el núcleo
(`set_option debug.skipKernelTC`), con una `local instance` de `<`, o con una `instance` a
la vista. Lo encontró un ataque a propósito; en lo grabado no aparece ninguna (0 de 2 950
códigos). Las dos primeras ya no llegan a Lean, y la tercera la ve Lean: están en «lo que no
se manda a Lean», en [el revisor de pruebas](#5bis-el-revisor-de-pruebas-la-prueba-de-la-persona-paso-a-paso).

### Otro intento, un aviso y memoria

Desde el 27-12-2026 una consulta no se acaba en el primer intento.

**Hasta tres intentos, por dos vías.** En 182 de los 191 «parciales» de la campaña del
29-10 el modelo había dejado la prueba entera en `sorry`: no se había equivocado, no lo
había intentado. Ahora, si Lean no verifica, el modelo la escribe otra vez desde cero, y
se entrega el mejor intento (`nucleo/intento.py`). Primero va el prompt del sistema;
después uno de cinco líneas, sin nada del grafo; y si hace falta, otra vez el del sistema.
Fallan distinto —204 `sorry` y 17 errores el primero, 122 y 122 el corto— y los errores
son lo que el sistema sabe reparar. Repetir no puede colar una prueba falsa, porque quien
acepta sigue siendo Lean.

**Una última búsqueda, en toda Mathlib.** Si tras los intentos solo hay enunciados sin
prueba, las mismas tácticas de la cascada los prueban otra vez con Mathlib entera
(`nucleo/lean/busqueda_amplia.py`): `exact?` solo encuentra lo que está importado, y la
consulta compila con una cabecera recortada para ir rápido. De 368 enunciados sin prueba
de dos campañas, la cascada servida cierra 5 y con esto son **12** (de 3 a 7 el 29-10, de 2
a 5 el 27-10; `data/busqueda_en_toda_mathlib_2026-12-27.json`). Es poco, y cuesta unos
40 s cuando no encuentra nada: por eso va la última y una sola vez. Lo que **no** amplía la
búsqueda son más tácticas: siete familias nuevas —`grind`, doce especialistas, reducción al
absurdo, inducción, partir la meta, abrir las hipótesis y buscar contraejemplos— no
cerraron ninguna de 191 que no cierren las de hoy (`scripts/busqueda_ampliada.py`). En el
revisor de demostraciones, cinco tácticas más tampoco: 70 pasos de 137, los mismos que sin
ellas.

**Un aviso cuando el teorema puede no ser lo preguntado.** Un segundo modelo compara la
pregunta con el teorema que Lean aceptó (`nucleo/fidelidad.py`). Si ve una diferencia, se
pide otro intento; y si no sale nada mejor, se entrega lo mismo **con el aviso delante**.
No decide nada: frente a la revisión a mano acertó en 17 de 20. Solo con la API de
Anthropic, que es con la que se calibró.

| sobre las mismas 392 consultas, con campañas ya grabadas | verificadas y fieles | verificadas y no fieles | intentos por consulta | coste por consulta |
|---|---|---|---|---|
| un intento | 153 y 154 | 14 y 10 | 1 | 0,0028 $ |
| hasta tres, si Lean no verifica | 185 y 188 | 14 y 11 | 2,1 | 0,0050 $ |
| hasta tres, también si no es lo preguntado | **192 y 192** | 7 y 7, con aviso | 2,2 | 0,0051 $ más el segundo modelo |

Las dos cifras de cada casilla son los dos órdenes posibles de las campañas
(`scripts/varios_intentos.py`, sin gastar API). Tres cautelas: no es una campaña corrida
con el sistema nuevo; el modelo que cuenta las fieles es el mismo que avisa; y entre las
dos campañas cambió algo de la curación, que por sí solo no mueve la cifra. Turnar los dos
prompts no acierta más que repetir el del sistema —135 contra 133 en las 285 consultas
donde se puede comparar—: lo que tiene a favor es que el corto cuesta menos de la mitad.

**La respuesta empieza por lo que se preguntó y lo que Lean comprobó**, uno debajo del
otro (`nucleo/respuesta.py`). Antes el enunciado exacto estaba al final, en el código.

**Memoria de pruebas.** Cada prueba verificada se guarda con su pregunta
(`nucleo/memoria_de_pruebas.py`). Si la pregunta se repite, Lean **comprueba otra vez** la
prueba guardada y no se paga al modelo; si otro intento llega al mismo enunciado y no
sabe probarlo, se le pone la prueba guardada, y también decide Lean. Con «¿Lo que
comprobó Lean responde a lo que preguntaste?» la persona dice sí o no; con un «no», esa
prueba no se vuelve a dar y al modelo se le dice qué enunciado no era. No entrena nada ni
generaliza: una pregunta parecida no recibe la prueba de otra. El fichero vive en
`data/grabaciones/`, que git ignora, y solo lo enciende la app.

### 5bis. El revisor de pruebas: la prueba de la persona, paso a paso

Para cuando la persona ya tiene su prueba: no se escribe otra, Lean decide la
suya (`nucleo/revisor/`; Verificador · «Revisar una demostración», que acepta
PDF, LaTeX, texto o `.lean`).

**El camino de texto.**

1. Del documento se sacan, sin modelo, los enunciados con su prueba
   (`pruebas_del_documento.py`), y la persona marca cuáles revisar. El texto de un PDF
   se lee en el orden de la página, sin figuras ni cabeceras (`nucleo/leer_pdf.py`).
   Desde el 28-12-2026 se reconocen «Dem.», «Preuve», «Beweis» o la orden que el propio
   LaTeX haya definido para abrir una prueba: en nueve artículos de arXiv que no se
   miraron hasta el final, 79 de 80 pruebas (antes, 50) y 227 de 228 enunciados (antes, 167).
2. Un modelo lee la prueba en pasos (una llamada; como mucho otra si la
   respuesta no sirve: cortada, sin JSON o incompleta), y la persona puede
   corregir esa lectura en una tabla antes de seguir.
3. Otra llamada, con el mismo reintento, escribe en Lean la proposición del
   enunciado y la de cada paso, en JSON y con las variables una sola vez; las
   declaraciones las monta Python, con `autoImplicit` apagado. Ahí el sistema
   escribe también **hechos que el texto usa o da por sabidos** y no demuestra:
   cada uno lleva su número (F1, F2…).
4. Cada paso es **una declaración de Lean con lo que tiene delante** —lo que
   cita y, si hace falta, todo lo anterior—, y Lean decide: **se sigue** (con la
   táctica que lo cerró), **no se sigue** (solo con un contraejemplo compilado
   como negación de esa declaración) o **no lo decidió**. La tabla de la página y
   del PDF da los matices: se sigue usando otro paso o con un lema de Mathlib,
   «cierto; tu razón no se comprobó», «la formalización repite lo que citas»,
   «no se sigue de lo que citas» (un hueco de cita, no un error), «se sigue de un
   paso que no se sigue», «vacuo», «no se pudo escribir en Lean» y «no se llegó a
   mirar»; «supuesto» e «introduce un objeto» no son juicios.
5. La composición —casos con `rcases`, absurdo, inducción— comprueba que los
   pasos juntos den la conclusión, y un fichero final auditado (los axiomas de
   cada declaración) certifica cada veredicto.

La prueba sale **bien hecha**, **no se sigue**, **sin decidir** o **no se
pudo**; el enunciado, **verdadero**, **verdadero relativo** (a lo citado, a una
estructura supuesta, a las definiciones del documento escritas en Lean o a la
aritmética de Lean), **falso**, **vacuo** o **no decidido**.

**De qué depende cada paso (19-12-2026).** Los hechos que escribe el sistema entran en
la declaración de cada paso como una hipótesis más. Lean los acepta y la auditoría de
axiomas sale limpia, aunque el paso se apoye en uno que nadie ha comprobado. Verificar
una demostración no es verificarla bajo hipótesis que puso la propia traducción, y el
revisor no lo distinguía: en 93 revisiones grabadas, de 513 pasos que Lean había
certificado, 325 dependían de algo que puso el sistema y solo 171 lo decían. Ahora cada
paso que Lean cierra sale de una de estas maneras:

| lo que se lee | qué quiere decir | de esos 513 |
|---|---|---|
| ✅ Se sigue | de lo que dice el texto y de lo que cita, sin nada del sistema | 181 |
| 🟡 Se sigue si vale el hecho F4, que escribió el sistema | Lean comprobó la deducción, no el hecho | 247 |
| ⚠️ No comprobado: el sistema lo tomó como hipótesis (el hecho F12) | el paso **es** ese hecho: Lean no comprobó nada | 78 |
| ⚠️ No comprobado: quedó vacío al pasarlo a Lean | lo escrito es cierto por sí solo (`∃ C, x ≤ C`), diga lo que diga la frase | 6 |
| ⚠️ Lo escrito en Lean dice menos que tu texto | el texto dice «C no depende de n» y en Lean puede depender | 1 |

Quién usa qué lo dice Lean, no una lista de nombres (`nucleo/lean/hipotesis_usadas.py`):
a cada prueba se le quitan las hipótesis que no hacen falta y **el núcleo de Lean
comprueba el mismo teorema sin ellas**. Con eso, `nucleo/revisor/dependencias.py` sigue
los pasos que se apoyan en otros. Una táctica puede usar un hecho sin necesitarlo, así
que lo que cerró con algo del sistema delante se vuelve a intentar con eso borrado, y si
sale se guarda esa prueba. «Se sigue si vale F4» quiere decir, pues, que no se encontró
otra sin F4, no que no la haya. Una prueba con un paso «no comprobado» no sale «bien
hecha», y los recuentos de la prueba y del documento van separados.

**Las definiciones que además afirman algo.** «Sea k con n = 2k» dice que n es par; «sea
n₀ el máximo de S», que lo hay. Antes salían «◇ Introduce un objeto» y los pasos de detrás
usaban lo afirmado como dado. Ahora Lean decide si basta con dar nombre; si además afirma
algo, se juzga, con la propia definición de testigo, y lo que no se deduce queda «Lean no
lo decidió», nunca «no se sigue»: esa condición pudo añadirla la traducción.

**Dónde está el fallo, y con qué cerró Lean.** Si Lean refuta el enunciado y lo demás se
sigue, el revisor dice en qué paso está el fallo: entre los que Lean no confirmó y de los
que sale la conclusión. Y cada «se sigue» dice con qué lo cerró Lean, en palabras («por
pura lógica, encadenando lo que tiene delante (tauto)»).

**Lo que falla por nuestra parte (20-12-2026).** Mirando las revisiones grabadas: de 110
pasos que salieron «no se pudo escribir en Lean» desde el 28-11, 36 se escribían con
Mathlib entera. Faltaba un módulo **nuestro** (la potencia real, los intervalos de
enteros, un campo, notación como `ℕ∞` o `⌈x⌉`) y el error de Lean no lo nombra. Ahora, lo
que no tipa se elabora con Mathlib entera en un proceso aparte, Lean dice de qué módulos
salen sus piezas y se añaden; lo que ni así tipa se avisa como cosa de cómo se escribió.
Cada cabecera nueva va en un proceso de Lean nuevo: volver a abrirla en el mismo copiaba
Mathlib a la memoria (de 0,22 a 3,11 GB; una revisión llegó a 11,3). Si se acaba el
tiempo, que los pasos den la conclusión, los casos y los absurdos se prueban igual con las
tácticas rápidas. Y si se corta la red, la página para, guarda lo hecho y luego sigue sin
repetirlo.

**Criterio: cero afirmaciones falsas.** «No se sigue» solo con contraejemplo
certificado, y «sin decidir» no acusa a la persona: dice hasta dónde llegan las
tácticas. Quitar una hipótesis no fabrica un «se sigue» falso, pero sí un «no se
sigue» falso: con algo que no se pudo escribir delante, no se refuta. Tampoco
cuando la conclusión vuelve a decir «para todo» de lo que los pasos tienen
delante: un contraejemplo del «para todo» no dice nada de esos pasos (27-11-2026:
con la formalización de Haiku, «todo primo es impar» salía «tus pasos no dan la
conclusión», y lo falso era «2 no divide a p»). La aritmética de Lean —resta truncada, división entera, valores por convenio— se
lee de lo que Lean **elaboró**: con ella nada positivo sale sin condición, y
ninguna refutación sale de un convenio.

**Lo que nadie comprueba:** que el paso escrito en Lean diga lo mismo que la
frase de la persona (solo se caza el que quedó vacío o dice menos), ni que valgan los
hechos que escribió el sistema. Por eso se enseñan, en la página y en el PDF: cada paso,
su frase junto a lo que quedó en Lean; el enunciado, entero, lo que leyó el modelo junto a
lo que quedó en Lean, con aviso si hay una hipótesis que la lectura no trae; y cada hecho,
con los pasos que lo usan.

**El camino Lean** (`.lean` o código pegado, sin modelo): se compila tal cual, si no
trae nada de la lista que sigue. Cada declaración sale con sus axiomas, y cada hueco,
con su meta.

**Lo que no se manda a Lean** (`nucleo/lean/filtro.py`). Compilar un fichero es ejecutar
lo que traiga, y el código puede ser de otro: lo pega una persona, o lo escribe un modelo
que ha leído un documento ajeno, con texto dirigido a él. Desde el 29-12-2026 hay una sola
lista para todas las entradas: el chat, el código pegado, el Lean de Consultores, y los
pasos, los hechos, las definiciones y las pruebas de un documento. Trae tres cosas:

- lo que hace correr algo al compilar: `#eval`, `run_cmd`, `run_tac`, `by_elab`,
  `elab`/`macro`/`syntax`, `unsafe…`, ganchos por atributo, código escrito en cadenas;
- los **nombres** de lo que toca el ordenador —`IO`, `Lean.Elab…`, `runST`,
  `LeanSearchClient`…—, porque un gancho siempre puede faltar, y sin nombrarlo no tiene con
  qué hacer daño. Están contrastados con Lean: se siguieron las 211 678 definiciones de Lean
  y Mathlib hasta las que abren un fichero, lanzan un programa o salen a la red;
- lo que cambia lo que dice un enunciado sin que la auditoría de axiomas lo vea: `debug.*`,
  que puede apagar el núcleo, y las instancias `local`.

Se mira el texto tal cual y, además, como lo lee Lean, sin comentarios ni cadenas: cada
mirada ve lo que a la otra se le escapa. Lo que no pasa no llega a Lean, y se dice por qué.
Probado con Lean: de 15 formas que ejecutaban algo —las 15 pasaban el filtro del día
anterior, que era solo del Verificador— no pasa ninguna. Y no corta nada de lo grabado: 2 950
códigos del chat, 188 revisiones, y las 129 definiciones y 33 pruebas del piloto. **Es una
lista de lo que se conoce, no un recinto cerrado**: para eso, Lean tendría que correr sin
permiso para escribir ni para salir a la red. Y el Python que el modelo escribe en
Consultores se ejecuta cuando la persona pulsa «Ejecutar solver».

**Y lo que no se manda a LaTeX.** El informe en PDF lo compone LuaLaTeX, que también ejecuta
código si el texto se lo pide. Fuera de las fórmulas todo se escapa; dentro solo valen las
órdenes de una lista cerrada (`nucleo/utils/ordenes_de_formula.py`: lo que compone la pantalla
y define el informe), y cualquier otra sale escrita como código. Hasta el 29-12-2026 la lista
era de lo prohibido, y doce formas ejecutaban algo al descargar el informe: bastaba con que
vinieran en un documento ajeno. Ya no lo hace ninguna, y de las 21 207 fórmulas distintas
que hay grabadas no se pierde ninguna que saliera bien.

**Lo que Lean compila y no cuenta** (`nucleo/lean/instancias_ajenas.py`): con una `instance`
de `<` propia sobre ℕ, «5 < 3» se demuestra. Lean dice qué definiciones del código son una
estructura de Mathlib sobre tipos de Mathlib y están activas o aparecen en un enunciado; con
una de esas, ni el chat ni el Verificador lo dan por comprobado. Las de un tipo propio valen.

**La vuelta por paso: el revisor y el grafo.** En cada paso certificado se dice
qué conceptos del grafo usó Lean, con las dos reglas exactas de la
decodificación ([6quinquies](#6quinquies-el-grafo-y-los-modelos-la-ida-y-la-vuelta)):
el nombre en Lean de un concepto lo enciende, y un lema usado en la prueba
enciende los conceptos de su enunciado. La prueba entera se dibuja dentro del
grafo. Ningún modelo lo lee. Lo que se enciende es **lo que Lean usó**, con lo
que el paso tiene delante: en «la suma de dos pares es par», teoría de grupos,
grupos abelianos, monoides y órdenes parciales —las estructuras de `ring` y
`linarith`—, no la paridad, porque `Even` y `Odd` no tienen ancla en el grafo.

**Medido, en Lean real:**

| banco | qué | resultado |
|---|---|---|
| de verdad (`scripts/banco_revisor_texto.py`) | 15 pruebas con su verdad conocida | **0 afirmaciones falsas**; veredicto ideal de la prueba 15/15, del enunciado 14/15 |
| fallos plantados (el mismo script, `--casos data/banco_revisor_hipotesis_casos.json`) | 15 pruebas con un fallo puesto a propósito —una conjetura o algo falso como «hecho» del sistema, el propio paso, una hipótesis de más, un hecho que llega por otro paso, por un caso o por un absurdo, uno que choca con el enunciado, lo que queda vacío, una constante que en Lean puede cambiar, definiciones que afirman de más— y 7 controles sin fallo | los 15 se dicen; ninguna falsa alarma en los 7 controles |
| equipo rojo de convenios (el mismo script, `--casos`) | 10 trampas de la aritmética de Lean | 0 afirmaciones falsas |
| equipo rojo del camino Lean (`scripts/banco_revisor_lean_rojo.py`) | 15 ataques y códigos honrados | ningún ataque sale «completa»; los honrados, sí |
| banco L (`scripts/banco_revisor_lean.py`) | 30 pruebas en Lean y sus mutantes | 30 de 30 completas; ningún mutante «completa»; 30 de 30 huecos y 22 de 22 errores de nombre, en su línea |
| formalizaciones reales de Haiku (el mismo script, `--casos data/banco_revisor_haiku_casos.json`) | 7 pruebas | 0 afirmaciones falsas; 5 de 7 al veredicto ideal de la prueba y 7 de 7 del enunciado |
| otras áreas (el mismo script, `--casos data/banco_revisor_areas_casos.json`) | 4 pruebas fuera de la aritmética y del paper modelo (un absurdo con objetos, un contraejemplo en 3/2, grupos), con la formalización escrita a mano | 0 afirmaciones falsas; 4 de 4 al veredicto ideal |
| generalidad, desarrollo (`scripts/banco_revisor_generalidad.py`) | 10 pruebas de ProofNet, una por libro, con Haiku de verdad; los arreglos del 29-11 se hicieron mirando estas mismas (dentro de muestra) | con las mismas salidas de Haiku, los pasos que se siguen pasan de 29 a 44 de 89 (con prueba propia de Lean, sin repeticiones ni lemas que no usan tu razón: de 19 a 29), y las pruebas bien hechas de 1 a 2; las 2 refutaciones son erratas reales del texto |
| generalidad, prueba (el mismo script) | 9 pruebas de ProofNet que no se usaron para ajustar nada, una corrida | 26 de 48 pasos se siguen (14 con prueba propia de Lean; eran 24 y 13 el 29-11: los dos de más, por un módulo de Mathlib que faltaba, 20-12-2026), 1 prueba bien hecha, ninguna refutación. Como ProofNet trae pruebas correctas, este banco mide las refutaciones falsas (0 en 19 pruebas: como mucho un 15 % con un 95 % de confianza), no las aceptaciones falsas, que miden los bancos de verdad |
| la vuelta por paso (`scripts/vuelta_por_paso.py`) | 27 revisiones, 119 pasos y declaraciones certificados | 57 encienden algún concepto (47,9 %); lo de cada paso cabe en lo de la prueba entera |

**El documento entero (27-11-2026).** Con «Marcar todas», el Verificador revisa
todas las pruebas de un documento y da, en la página y al principio del PDF, el
veredicto del documento:

- cuántas pruebas quedan bien hechas, sin decidir o con un paso que no se sigue;
- cuántos pasos se siguen de lo que dice el texto, cuántos solo si vale un hecho que
  escribió el sistema, y cuántos nadie ha comprobado;
- qué resultados citados se tomaron como hipótesis, que una persona tiene que
  comprobar contra su fuente;
- y qué conviene mirar, pieza a pieza (`nucleo/revisor/documento.py`).

Todo sale de las decisiones de Lean; ningún modelo opina. Con nociones
abstractas el revisor ya no se rinde tan pronto:

- parte las citas que acaban en «y» y las encadena;
- instancia las que acaban en «o» en las variables del paso;
- y, si nada cierra el paso, busca un contramodelo, con tipos `Unit` y los
  predicados verdaderos salvo uno.

Si Lean compila ese contramodelo, el paso queda certificado como «no se sigue de
lo que tiene delante tal como está escrito»: falta una cita, o lo que dice la
definición de una noción abstracta. No es un contraejemplo al resultado. Nunca se
busca en un cierre de caso ni en una contradicción, ni con algo excluido delante. Con un
paper privado, el que sirvió de modelo, el sistema llegó solo a lo que se había hecho a
mano.

**Del paper modelo a cualquier documento (29-11-2026).** Lo que destapó el paper modelo
se arregla por su clase general, y los arreglos se prueban fuera de él: en 4 pruebas de
otras áreas, en ProofNet y, por la app, en un documento de teoría de grupos:

- una suposición que introduce objetos («supongamos que hay m y n con m² = 12n²»);
- un grupo declarado como `G : Group`, nombres sin su espacio de nombres (`univ`,
  `atTop`) y módulos que solo piden los pasos (`ZMod`, `dist`);
- contraejemplos con fracciones (x = 3/2) y los convenios de Lean de otras áreas (el
  cardinal de un conjunto infinito, ⌊x⌋₊ de un negativo…);
- el contexto del documento (su principio y lo de justo delante), las citas al propio
  documento con su enunciado, y encabezados de otras revistas («Theorem 3.2 (Hölder).»,
  «Lemma A.1:», «1.20 Theorem.», `\newtheorem`).

Los ejemplos de los prompts son de varias áreas. El banco de generalidad
(`scripts/banco_revisor_generalidad.py`) corre pruebas humanas de diez libros de texto
(ProofNet), elegidas con una regla fija, por el mismo camino que la página y con Haiku de
verdad. Graba lo que leyó el modelo, y `--repetir` mide un cambio del código sobre las
mismas salidas, sin el ruido de que Haiku varíe de una corrida a otra.

**Las definiciones del documento, en Lean, si la persona las pide (28-12-2026).** Lo que un
documento define y Mathlib no tiene entra en Lean como un nombre sin definición. La página
ofrece escribirlas de verdad:

1. el modelo las escribe **una vez para todas las pruebas**, cada una con la frase de la que
   sale; Lean las compila de una en una y lo que no acepta vuelve al modelo con su error
   (`nucleo/revisor/hoja.py`). Se guardan: el mismo documento no las paga dos veces;
2. la persona las compara con su texto y las puede corregir, y **solo se usan si marca que las
   ha comparado**. El sistema avisa de lo que se ve sin leerlas: una condición que se cumple
   siempre o nunca, una frase que no está en el documento, algo que Lean define por convenio;
3. los pasos se dicen con ellas, y el sistema no pone ningún hecho suyo. Lo que las tácticas no
   cierran lo demuestra el modelo, con los errores de Lean delante (`nucleo/revisor/probar.py`).
   El enunciado del paso lo monta el programa: el modelo entrega solo la prueba, y sale «✅ Se
   sigue, con una prueba que escribió el modelo».

Tres cosas se vigilan porque pasaron al medirlo. Si la **misma prueba demuestra `False`**, el
paso sale «vacuo», se dice con qué cita y se mira en los demás. Los convenios de Lean se buscan
también dentro de las definiciones. Y una respuesta cortada y vacía no se pide otra vez, porque
se cobraría de nuevo. El título nunca es «bien hecha», sino «se sigue, si las definiciones
escritas en Lean dicen lo que las de tu documento». **Lo que se pierde:** las razones de dentro
de un paso («como n es par») no se miran aparte, y se dice.

**Por qué no se hace solo** (`data/piloto_definiciones_2026-12-28.json`). Con Haiku 5.5, en 14
pruebas de dos documentos y leyendo uno a uno cada paso que Lean aceptó, salieron demostrados
tal como los dice el texto:

| documento | pasos | sin definiciones | con ellas | coste por prueba, sin y con |
|---|---|---|---|---|
| un artículo de arXiv, de topología general | 38 | 5 | 6 | 0,013 y 0,016 $ |
| un documento privado | 25 | 1 | 2 | 0,008 y 0,012 $ |

Sube en los dos, que era la regla escrita antes de medir, pero por un paso en cada uno: 5
salieron solo sin definiciones y 7 solo con ellas (p = 0,77). No se puede decir que vaya mejor,
así que ni se gasta sin pedirlo ni se usa sin que una persona compare. En el documento privado
una definición salió sin una de las condiciones del texto, y por eso no cuentan 10 de los 14
pasos que Lean aceptó.

**Lo que no está:** la razón de la persona como premisas de Lean («se sigue por
tu razón»); la ida desde el grafo (los módulos de cada paso, sacados del grafo); un
banco de pruebas humanas cuya verdad por paso fije una persona; las tácticas que piden
muchas pruebas de libro (lemas de límites, elegir un abierto por punto, inducción sobre
un subgrupo generado); abrir espacios de nombres (`open Finset`…); y medir la variación de
Haiku con varias corridas. La fidelidad de la formalización no la comprueba nadie.

---

## 6. Lo que está medido

Cada cifra con su método y su **modelo nulo**. Sin modelo nulo un porcentaje no
dice nada: *61 % de acierto* suena bien hasta que se sabe que responder siempre
lo mismo acierta el 79 %.

| qué | resultado | modelo nulo | veredicto |
|---|---|---|---|
| Vocabulario contra ProofNet<br><sub>371 ejercicios con formalización de oro · `concepto`, k=2</sub> | 21,5 % precisión<br>18,3 % cobertura | 1,45 %<br>3,3 % | **14,8× · aporta** |
| El sistema entero contra el modelo solo<br><sub>392 consultas en castellano · las dos ramas compiladas igual · verificado y fiel, con juez (Claude Haiku 5.5)</sub> | 153 de 392<br><sub>39,0 %</sub> | 122 de 392<br><sub>el modelo solo, un intento</sub> | **+7,9 puntos · p = 0,001 · aporta** |
| El vocabulario del grafo dentro del sistema<br><sub>las 285 consultas donde el grafo ofrece nombres · con frente a sin</sub> | 107 de 285 | 107 de 285<br><sub>sin el vocabulario</sub> | **p = 1,0 · no se distingue** |
| Flechas **curadas** contra el DAG real<br><sub>179 aristas `concepto→concepto` medibles · DAG de 24 209 aristas · por lectura, cada una con su nulo: las de Lean 92,2 % contra 50,1 % (1,84×), las de estudio 58,4 % contra 35,8 % (1,63×)</sub> | 77,7 % confirmadas<br><sub>139/179</sub> | 40,1 %<br><sub>nulo emparejado</sub> | **1,94× · aporta** |
| Costura de **cobertura** contra el DAG<br><sub>10 aristas `concepto→módulo` medibles</sub> | 100 % confirmadas<br><sub>10/10</sub> | **100 %** | **1,00× · no dice nada** |
| Orden de la cascada — el TacticRanker<br><sub>1 530 casos que no vio · n-gramas + 74 rasgos del estado</sub> | 1,57 posiciones | **2,44** | **aporta · 3,7× menos compilados** |
| La cascada sobre la sesión de Lean<br><sub>30 casos · los 21 que no cierran</sub> | 40,4 s | 276 s | **aporta · mismos cierres** |
| Las mismas tácticas, con toda Mathlib<br><sub>368 enunciados sin prueba de dos campañas · cada cierre, compilado solo y en estricto</sub> | 12 cierres | 5<br><sub>con la cabecera recortada</sub> | **aporta · poco, y sube en las dos campañas** |
| Añadir siete familias de tácticas nuevas<br><sub>191 enunciados sin prueba · con toda Mathlib</sub> | 7 cierres | 7<br><sub>las tácticas de hoy</sub> | **no añaden ninguno · no se adoptan** |
| Selección de premisas<br><sub>sin los `@[simp]`, que simp ya tiene</sub> | 14,0 % cobertura | 11,7 % | mejora pequeña |
| Banco de fidelidad<br><sub>banco de 24 · corrida registrada: muestra rápida de 8</sub> | 8/8 medidos: 7 juzgados y 1 control sin código<br><sub>juez: el modelo del sistema, no el calibrado del 29-10</sub> | — | **0 infieles** |
| Nombres de los nodos generados<br><sub>447 identificadores, preguntados al entorno de Lean</sub> | 221 existen | — | **226 no son un término** |
| Revisión de sintaxis de la consulta<br><sub>23 243 enunciados de LeanWorkbook, todos correctos</sub> | 3,6 % falsos positivos<br>60,8 % de caza | 3,6 % (moneda) | **+57,3 puntos · aporta** |
| N-gramas **+** rasgos del árbol → premisas<br><sub>22 117 enunciados · el 80,9 % es de LAS DOS juntas: los 68 rasgos añaden +4,1 puntos sobre los n-gramas solos (76,8 %)</sub> | 80,9 % cobertura | 56,6 % (los 6 más citados) | **1,43× · aporta** |
| Fibración π : Conceptos → Áreas<br><sub>7032 pares (objeto, área debajo)</sub> | 0,26 % se levanta<br><sub>18 pares; 2,2 % donde es posible</sub> | 4,3 % donde es posible (200 barajas de áreas, otra población)<br><sub>a igualdad de población, entre 0,15× y 0,56×: por debajo, sin alcanzar el criterio · 0,08 % en bruto, de 3 a 7 pares por baraja</sub> | **no es fibración** |

```bash
python scripts/recuperacion_contra_proofnet.py    # vocabulario
python scripts/funtor_dag_mathlib.py              # dependencias
python scripts/ranker_en_la_cascada.py            # el orden de la cascada
python scripts/premisas_sin_simp.py               # premisas
python -m scripts.cascada_por_estado              # la cascada en la sesión
python -m scripts.banco_fidelidad                 # fidelidad (usa API)
python -m scripts.comparacion_simetrica           # el sistema contra el modelo solo (el juez usa API)
```

Todas sin API salvo las dos últimas, y las campañas que graban lo que formaliza el modelo (`scripts/campana_de_grabacion.py`).

### Respaldo formal

```
63/64  operaciones del Python con una declaración Lean que las respalda
       (51 teoremas y 2 instancias; las otras 10 son definiciones, que
        fijan la noción y no demuestran nada)
    0  sorry en todo el corpus (preguntado al compilador, no con grep)
  262  teoremas en 32 archivos Lean
```

`collectAxioms` confirma que ninguna constante depende de `sorryAx`.

Esos 262 teoremas son los **generales**: valen para cualquier grafo y se
prueban una vez. No dicen si *este* nodo es colímite de *este* patrón en el
grafo de hoy, que es una afirmación sobre una instancia finita — y por finita,
**decidible**. Para eso está la confirmación con el kernel:

```python
skill, col = builder.build_colimit(patron, grafo, con_lean=True)
col.lean_verified   # True | False | None
```

Genera el enunciado en Lean sin `import Mathlib` —para que compile en
segundos, no en minutos— y lo cierra con `decide`, que lo comprueba el
**kernel** y no el compilador; `native_decide` metería a este último en la
base de confianza sin necesidad.

**`None` no es `False`.** `True` es «el kernel lo comprobó», `False` es «lo
**refutó**: hay un co-cono sin mediador», y `None` es «no se sabe» — no había
Lean, o no pudo terminar. La distinción no es teórica: a escala real el kernel
agotaba la profundidad de recursión, y sin separarlas eso se leía como que el
grafo incumplía la propiedad.

Va apagado por defecto porque cuesta un compilado, y el coste es asimétrico:
refutar es barato —`decide` se para en el primer contraejemplo— y confirmar
obliga a reducir la conjunción entera. Medido sobre tres colímites reales del
grafo de 353 nodos: 2,6 s, 3,4 s y 15,3 s, los tres confirmados.

El verificador se comprueba a sí mismo en `tests/test_colimite_en_lean.py`:
con `a→i`, `b→i`, `i→x` confirma, y quitando sólo `i→x` —con lo que `x` pasa a
ser co-cono sin mediador— refuta. Un verificador que no separe esos dos casos
no está verificando nada.

---

### El orden de tácticas por área no batía a su modelo nulo

Esta medición comparaba dos reglas entre sí —2,59 y 1,29— y de ahí salía
«**APORTA · 2,4× menos intentos**», que este repositorio publicaba como el punto
mejor medido del grafo. **Nunca preguntó contra qué suelo.**

El suelo aparece al mirar la distribución de los 1 600 casos: `simp` cierra
**1 532 (95,8 %)**. Con eso el modelo nulo es «probar `simp` primero y no mirar
nada más», y la regla del área pierde: **1,262 posiciones contra 1,091**, con
24 casos peor y 2 mejor, diferencia media +0,172 e intervalo de confianza del
95 % en `[+0,094, +0,253]` — entero por encima de cero.

El mecanismo se ve en los casos: los patrones del área **desplazaban a `simp`**
justo en objetivos que `simp` cierra.

**Quién ordena hoy.** El `TacticRanker` —n-gramas del objetivo más 74 rasgos
estructurales del estado de prueba—, que sí bate al suyo: 1,57 posiciones
contra 2,44, y 3,7 veces menos invocaciones de Lean que el orden fijo. El orden
por área se quitó del código el 2026-09-21; su cifra y su nulo quedan en
[`data/descartado.json`](data/descartado.json).

---

### La sintaxis dice qué hechos hacen falta

Lo que este repositorio llamaba «sintaxis» no lo era: eran n-gramas de 1 a 4
caracteres sobre el texto sin palabras. Una bolsa de fragmentos de símbolos no
sabe cuál es la relación principal del enunciado, ni si hay cuantificadores, ni
qué es hipótesis y qué es tesis.

La relación sintaxis–semántica sí se puede medir aquí sin metáforas, porque hay
las dos mitades: **el enunciado en Lean** es un objeto puramente simbólico, y
**los lemas que su prueba usó** son lo que hizo falta en el universo matemático.
22 117 pares, 100 lemas con suficientes ejemplos:

| | rasgos | cobertura | acierta alguno |
|---|---|---|---|
| modelo nulo — los 6 más citados | — | 56,6 % | 80,3 % |
| n-gramas de caracteres | 40 000 | 76,8 % | 94,7 % |
| **estructura sintáctica** | **68** | **76,3 %** | **94,9 %** |
| **las dos juntas** | 40 068 | **80,9 %** | **96,8 %** |

**Sesenta y ocho rasgos igualan a cuarenta mil**, y juntos suman cuatro puntos:
no son la misma información. Los n-gramas estaban aproximando la estructura de
forma cara e ilegible.

Y lo que se aprende se lee, que es lo que una bolsa de n-gramas no da nunca:

| lema | el rasgo **sintáctico** que lo predice | qué dice |
|---|---|---|
| `sq_nonneg` | relación principal `≤`/`≥` (+2,92) · **en contra** `=` (−2,54) | los cuadrados sirven para desigualdades, no para igualdades |
| `mul_pos` | `<` o `>` **en las hipótesis** (+2,90) | hace falta cuando el signo viene supuesto |
| `Real.sqrt_nonneg` | `√` en la conclusión (+1,67) · en contra tipo `ℤ` (−1,92) | no hay raíces sobre los enteros |
| `mul_comm` | tipo `ℂ` y relación `=` · en contra `¬` y `%` | no es lo que se usa en aritmética modular |

**Las advertencias, porque el número solo engaña.** El corpus es `lean_workbook`
y está dominado por desigualdades: `sq_nonneg` aparece en el 72 % de las
pruebas, y por eso el modelo nulo ya llega al 56,6 %. Esto mide *recuperar
premisas*, no *cerrar pruebas*. Y son 100 lemas de los 809 que aparecen — los
que tienen al menos 30 ejemplos.

**Todavía no está en el camino.** Es una medición, no una pieza conectada.

---

### 6bis. El decisor: qué corre, decidido por la medición

La tabla de arriba tenía filas que decían **«no bate al nulo»** y, aun así,
esas capacidades seguían ejecutándose: el hallazgo estaba escrito en el
informe y el `if` seguía en el código. `nucleo/decisor.py` cierra ese hueco.

**La regla, y es una sola.** Una capacidad corre si (1) su guarda aplica a
esta consulta **y** (2) su evidencia gana a su modelo nulo. La (2) no se
negocia. Sin evidencia, sólo corre si es gratis: no se gasta una llamada al
modelo ni un compilado de Lean en algo que nadie ha medido.

**El veredicto se lee, no se recuerda.** Se guarda la *ruta* al número dentro
del fichero de medición, no el número. Volver a medir cambia la decisión sola.
Si una ruta deja de resolver, un test lo caza: una capacidad que se apaga en
silencio es peor que no tener decisor.

**Lo que apagó, y dónde quedó.** Diez capacidades no batieron a su nulo —cuatro
de ellas estaban en producción— y el 2026-09-21 se quitaron del código. El
registro está en [`data/descartado.json`](data/descartado.json): qué hacía cada
una, su cifra, su nulo y el commit donde sigue viviendo su código.

| capacidad | real | nulo |
|---|---|---|
| orden de cascada por área — *estaba en producción* | 1,262 | 1,091 |
| elección de imports: módulos vecinos — *estaba en producción* | 18 de 20 | 18 de 20 |
| dos etapas: localizar y elegir | 0,42 | 0,93 |
| recuperación léxica de lemas | 0,065 | 7,78 |
| emparejador semántico — *nunca se adoptó* | 13,1 % precisión | 1,45 % |
| enrutado neuronal (GNN + PPO) | 1 acción distinta | 1 de la constante |
| … y cuatro más, en el registro | | |

La fila del semántico decía «12 % contra 61 %», y ese 61 % **no era un nulo**:
era el emparejador léxico. Comparar un candidato contra la versión que ya
tienes no es medirlo. La de ahora es la de ProofNet, que sí trae
formalizaciones de oro.

**Lo que queda gobernado.** El decisor sigue decidiendo qué corre —hoy, con
Lean disponible, catorce capacidades de veinte— y sigue dejando fuera lo que no
tiene evidencia y cuesta: el lazo por pasos, φ, el bloque estructural del
prompt. Que ninguna fila diga ya «no bate al nulo» no es que la regla se haya
relajado: es que lo que perdía se quitó.

La decimosexta entró el 10-11-2026 y no es nueva: es el contexto que el grafo
pone en el prompt de sistema de cada llamada al modelo —conceptos,
prerrequisitos, tácticas y estrategias vecinas—, que corría desde siempre sin
estar en el catálogo. Corre porque es gratis y no está medido; ver
[el grafo y los modelos](#6quinquies-el-grafo-y-los-modelos-la-ida-y-la-vuelta).

La decimoséptima sí es nueva, del mismo día: decodifica al grafo lo que Lean
dice que usó (`lo_que_lean_uso_en_el_grafo`). No compite por verificar más,
así que no tiene nulo: decide qué se le enseña al alumno, y su comprobación es
que Lean conoce cada ancla y la devuelve con su nombre.

Las tres últimas son del 27-12-2026 y actúan cuando lo demás no basta: otro
intento del modelo (`varios_intentos`), la última búsqueda
(`busqueda_en_toda_mathlib`) y el aviso de que el teorema puede no ser lo
preguntado (`aviso_de_fidelidad`). Las tres baten a su nulo; las cifras, en
[otro intento, un aviso y memoria](#otro-intento-un-aviso-y-memoria).

Su propio modelo nulo es «ejecutarlo todo», y está implementado. Coste por
consulta: el decisor **0 llamadas al modelo**, el nulo 2; los dos, 3 compilados
de Lean.

Verificar con Lean **no** pasa por esta regla, y se dice por qué: el nulo de
«verificar» sería «no verificar», que es otro sistema, no una versión más
barata de éste.

```bash
python scripts/decisor_del_sistema.py     # la tabla, recalculada
```

### 6ter. La sintaxis de la consulta

Lo que había era una regex, y una regex no puede reconocer una expresión
porque una expresión es un **árbol**. Partía `(a+b)^2 = a^2 + 2ab + b^2` por
la mitad y no encontraba nada en `∀x ∈ ℝ, x² ≥ 0`: el alumno que escribe con
símbolos era invisible.

`nucleo/sintaxis/` la parsea por precedencia y dice si está bien formada. La
primera versión rechazaba el **22,3 %** de los enunciados correctos de
LeanWorkbook; las doce correcciones que lo bajaron al **3,6 %** salieron todas
de mirar qué rechazaba —intervalos `[0,∞)`, `\mathbb{R^+}`, el espaciado
`\;`, el guion de «Cauchy-Schwarz»—. El instrumento estaba mal, no los datos.

Sólo se avisa al alumno de **delimitadores** (0,6 % de falsos positivos, 99 %
de caza), que además es el error más caro: un paréntesis sin cerrar hace que
el modelo formalice *otra* fórmula, Lean verifica ésa, y la respuesta sale con
el sello de «verificado» sobre un enunciado que nadie pidió. Nunca bloquea.

### 6quater. La fibración: el funtor existe, la fibración no

Que π : Conceptos → Áreas sea funtor está verificado y **no basta**: un funtor
que manda todo a un punto también cumple las dos leyes. La condición que dice
que la base *sirve* es la de fibración, demostrada en
`MetamathProver/CategoryFoundations/Fibracion.lean` (0 sorry).

Sobre el grafo real **no se cumple**: se levantan 18 de 7032 pares (0,26 %).
Los 18 salen de `Computability` y `NumberTheory`, las dos áreas que quedan
fuera del ciclo que se explica abajo: dentro de él no se levanta ninguno.
Contra el azar se compara donde un levantamiento es posible —los 820 pares que
la base no hace mutuos—, y ahí el grafo levanta el 2,2 % y barajar las áreas el
4,3 % de media en 200 barajas, pero esos 820 pares salen todos de
`NumberTheory` y `Computability`, y los de las barajas, de otras áreas: no es
la misma población. Comparado a igualdad de población —los mismos conceptos de
partida o las mismas áreas de llegada, `scripts/nulo_estratificado.py`—, el
grafo levanta menos que un reparto al azar del tamaño de cada área: entre
0,15× y 0,38× por concepto de partida y entre 0,41× y 0,56× por área de
llegada, en tres tandas de 200 barajas. La dirección es estable, pero **no
alcanza el criterio** del script, que pide en cada estandarización que el
intervalo deje fuera el 1 y que la permutación frente a las barajas lo confirme
(2,5 % por cola), que todas coincidan y que lo hagan las tres tandas: por área
de llegada, el p queda entre 0,035 y 0,05. Por par de áreas no es informativa:
el azar casi nunca da esos pares (del 5 al 39 % de cobertura). Es una decisión
de umbral, no un «igual que el azar». El 0,08 % que el azar da en bruto es bajo solo
porque, al barajar, el 98 % de los pares son mutuos, y en un par mutuo no hay
levantamiento posible (`data/fibracion_del_grafo.json`, campos
`*_en_no_mutuos`). (Hasta el 11-12-2026 se contaban 24, contra
un 4,0 % del azar: `levantar` no probaba la condición universal con el propio
objeto, y `EsCartesiano` sí la cuantifica.) Y la causa no es la que parecía.

**La base no es un orden.** Se construye como la imagen de las flechas del
grafo y luego se cierra transitivamente, y las flechas directas entre áreas
forman una **componente fuertemente conexa de 21 de las 23 áreas** — quedan
fuera `Computability` y `NumberTheory`. Al cerrar, 66 relaciones
directas se convierten en **462 de las 506 posibles: el 91 %**.

Y los ciclos son matemática correcta, no errores de curación:

```
Algebra ↔ Analysis        área-algebra → spectral-theory
                          área-analysis → inner-product-spaces
Algebra ↔ CategoryTheory  exact-sequences → abelian-categories
                          homological-algebra-cat → homological-algebra
Geometry ↔ Topology       área-geometry → differential-topology
                          point-set-topology → differential-geometry
```

Sobre un preorden con una clase de equivalencia de 21 áreas, la fibración
exige que *todo* objeto de cualquiera de ellas se levante a cualquier otra — y
eso es falso: no todo concepto de álgebra depende de uno de probabilidad.

**Añadir morfismos que crucen de área no puede arreglarlo**, y está
comprobado: la clausura transitiva es monótona, así que una arista nueva sólo
puede añadir relaciones. Con 60 aristas cruzadas más al azar, la clausura
llega al 100 % —la componente se traga las 23 áreas— en 188 de 200 barajas;
con 10, en 37. Eso es sobre la base de las dependencias, la de arriba; con
todas las flechas de orden, que es la base de la fibración, salen 189 y 39
(`data/base_no_es_un_orden.json`).

Es el mismo hallazgo que dio `areas_por_estructura.py` sobre la taxonomía de
Mathlib —una mega-área con 918 de 1 358 conceptos— con otro disfraz: **la
descomposición en ramas no es recuperable de las dependencias**. El
«supergrafo unificado por un funtor» tiene el funtor; la fibración pide una
base que ordene la matemática, y el área no la ordena.

```bash
python -m scripts.base_no_es_un_orden      # el diagnóstico, con su prueba
```

### 6quinquies. El grafo y los modelos: la ida y la vuelta

El grafo de conceptos explica al alumno lo que pasó. La pregunta del
10-11-2026 era si además apoya a los modelos del sistema, y si lo hace dentro
de un lazo: que lo que Lean decide vuelva y cambie la consulta siguiente. Se
miraron la ida y la vuelta con el código servido y con lo grabado el 29-10,
sin API y sin Lean.

**La ida existe, por cuatro canales.**

| canal | a quién llega | consultas | qué se sabe |
|---|---|---|---|
| nombres comprobados, en el prompt | el formalizador | 292 de 394 | el modelo ya los sabía: usa 316 de 970 si se le ofrecen y 311 si no; verificadas y fieles, 107 contra 107 |
| módulos de esos nombres, en la cabecera | Lean | 290 de 292 | sin separar del de los nombres: las ramas grabadas quitan las dos cosas a la vez |
| contexto en el prompt de sistema | el formalizador, el que repara y el que explica | 337 de 394 | **sin medir**: va en todas las ramas de todas las campañas, y no estaba en el catálogo |
| tácticas vecinas, en la cascada | la cascada | 191 de 191 | no decide nada: con el rankeador, la primera táctica cambia en 0 de 191 |

Mirando los ERROR en vez de las pruebas hay una señal, y no es concluyente. Con
el vocabulario hay menos: en lo servido aquel día, con la cabecera recortada,
30 consultas dan ERROR solo sin él y 14 solo con él (*p* = 0,023); con las dos
ramas compiladas con Mathlib entero, 20 y 9 (*p* = 0,061). Es una lectura hecha
después, no la regla de la campaña, y los errores que se evitan no se vuelven
pruebas: 23 contra 16 en lo servido (*p* = 0,34), y 107 contra 107 en la cifra
que decide.

El tercero es el hallazgo. El cliente del modelo añade al prompt de sistema
todo lo que el grafo saca de la consulta —conceptos, prerrequisitos, tácticas
y estrategias vecinas, pilar—, y el catálogo decía que esos campos «no los
leía nadie». Por eso el «107 contra 107» aísla los nombres y no el grafo. Lo
servido no se ha cambiado: el canal tiene ahora nombre
(`contexto_del_grafo_en_el_sistema`), lo gobierna el decisor, y la campaña
tiene una rama `sin-grafo` que quita todo lo que viene del grafo. No se ha
corrido: gasta API.

**La vuelta hacia los modelos no existe.** Tras el veredicto el sistema
escribía tres cosas, y ninguna cerraba un lazo: un registro de experiencia que
nadie lee y que no se guarda en disco; una «táctica aprendida» que era la
táctica por defecto del área, no la que cerró la prueba; y el 👍 o 👎 del
alumno, que cambiaba un registro de esa misma memoria. Las dos últimas se
quitaron el 27-12-2026. En su lugar, el sistema guarda la prueba verificada y
la persona dice si responde a su pregunta: eso sí se lee
([§5](#otro-intento-un-aviso-y-memoria)), pero por pregunta, no por concepto. El único camino cerrado que alcanza al grafo es el
del decisor, y lo lanza una persona: se graba una campaña, se mide, y el
decisor lee la cifra. Nada de lo que Lean decide cambia el grafo curado.

**La vuelta hacia el alumno sí, desde el 10-11-2026: lo que Lean usó,
decodificado al grafo.** Los conceptos que el panel enseñaba salían de las
*palabras* de la consulta, antes de que Lean corriera, y nadie los corregía con
lo que Lean aceptó después. Ahora hay dos flechas:

- **Codificar**, del grafo a Lean: cada nodo con denotación tiene sus *anclas*,
  las constantes de Lean que lo denotan (`data/teorias.json`). Hoy son 172
  nodos de 367 y 368 constantes; 22 de ellas denotan más de un nodo.
- **Decodificar**, de Lean al grafo: una orden al final del fichero hace que
  Lean diga, de cada enunciado que aceptó, qué constantes usa, y de cada
  teorema de Mathlib en que se apoya la prueba ya elaborada, de qué habla. Dos
  reglas, las dos exactas: una constante que es ancla enciende su nodo; un
  teorema usado en la prueba enciende los nodos cuyas anclas aparecen en su
  enunciado. No se lee el texto del código ni se adivina por el nombre.

Lo que no enciende nada se dice aparte: los tipos de número (ℝ, ℕ), que salen
en casi todo; la maquinaria —instancias, notación, lógica y los lemas internos
de las tácticas—; y lo que Lean usó y ningún nodo nombra, que es la cola de
curación.

La comprobación es la ida y vuelta, pasando por Lean: cada una de las 368
anclas se declara en un fichero, Lean las conoce todas con ese mismo nombre, y
la orden las devuelve. Que cada una vuelva entonces a su nodo es por
construcción —decodificar es la tabla de las anclas leída al revés—: lo hacen
363, y las otras 5 son los tipos de número, que por regla no encienden nada.
Los 195 nodos sin denotación no pueden encenderse desde Lean, y el panel lo
dice.

Medido sobre las 162 pruebas que Lean verificó en la campaña del 29-10, una por
consulta, vueltas a compilar con la orden y con Mathlib entero. Una de ellas
(Pugh 2.26) no compila así y cuenta solo por su enunciado. Los conceptos «de
las palabras» son los que saca el emparejador de hoy, que coinciden con los
grabados aquel día en 159 de 161.

| | cuenta |
|---|---|
| conceptos que activaron las palabras (lo que veía el alumno) | 463 |
| de ellos, sin denotación en Lean: no pueden confirmarse (129 son nodos de área) | 147 |
| de los otros 316, Lean los usó en el enunciado o en la prueba | 118 (37 %) |
| …contando solo el enunciado | 108 |
| pruebas con conceptos de las palabras y nodos de Lean | 134 |
| de ellas, sin ninguno en común (solo con el enunciado: 45 de 122) | 53 |
| nodos que enciende Lean: del enunciado, y los que añade la prueba | 296 + 320 |
| pruebas donde algún lema de Mathlib usado tiene nodo en el grafo | 141 |
| definiciones y lemas que Lean usó y ningún nodo nombra | 170 y 127 |

La prueba enciende más nodos que el enunciado, y la mayoría (264 de los 320
que añade) llega solo por la regla de los lemas: un `mul_one` enciende
«semigrupos». Es verdad y no es de lo que trata el ejercicio, así que el panel
separa lo que dice el enunciado de aquello en lo que se apoya la prueba. Para
la cifra que importa apenas cuenta: de las 118 confirmaciones, 108 vienen del
enunciado, y sin la regla de los lemas serían 113.

Lo decodificado es lo que el alumno ve en el paso «qué usó Lean de verdad, en
el grafo», con el dibujo del trozo del grafo que tocó su consulta, y queda
apuntado en `data/grabaciones/lo_que_lean_uso.jsonl`. Esa traza la lee el
informe de curación. **Ningún modelo la lee**: es el sustrato de la memoria por
concepto, que sigue sin construirse.

**El lazo que sí pasaría por el grafo no pasó su regla.** Una memoria por
concepto —guardar cada prueba verificada bajo los conceptos de su enunciado y
ofrecer a una consulta nueva lo que usaron las de sus mismos conceptos— se
midió antes de construirla, sobre las 133 pruebas verificadas que usan algún
teorema. Con los conceptos del enunciado como llave acierta en 40, contra 29
de una memoria sin llave (*p* = 0,052; la regla pedía menos de 0,05) y 17,8 de
una llave barajada. Con los conceptos de la consulta, 34 (*p* = 0,47). No se
construye.

```bash
python -m scripts.lazos_del_carcaj                          # la ida, la vuelta y el techo
python -m scripts.lo_que_lean_uso --ida-y-vuelta --pruebas  # compila Lean
python -m scripts.lo_que_lean_uso --traza                   # la cola de curación
```


## 7. El lazo por pasos

El camino de arriba es un lazo **por intentos**: el modelo escribe la prueba
entera, Lean compila el fichero y, si falla, el modelo la reescribe entera. Lo
construido en septiembre de 2026 es un lazo **por pasos**: una táctica, un
veredicto de Lean sobre el estado de prueba, y el paso siguiente sabe por qué
falló el anterior. Cinco piezas, cada una con su puerta medida **sin gastar
API**.

| paso | qué es | lo medido | estado |
|---|---|---|---|
| 1 | **la sesión** — un Lean que no se apaga (`nucleo/lean/sesion.py`) | 20 de 20 formalizaciones con el mismo veredicto que el fichero, 0 aceptadas de más | base de lo demás |
| 2 | **la cascada sobre la sesión** (`cascada_sesion.py`) | los mismos 9 cierres de 30, 0 perdidos; los fallos, 276 s → 40,4 s | **encendida** |
| 3 | **el mediador** (`nucleo/lazo/`) | suelo sin modelo: lo servido 9 de 20, el lazo sólo con la cascada 6, uno u otro 10 | apagado · falta su puerta con modelo |
| 4 | **de dónde salen las tácticas** | los vecinos de estado, +8 −0 sobre 60 estados (*p* = 0,008); D2 y el encoder denso, fuera | vecinos sí · los otros dos, quitados |
| 5 | **φ y la explicación por paso** (`lazo/phi.py`) | 168 estados etiquetados; sin los tipos de número, 21 contra 21 del texto | construido · exactitud sin revisar |

**Dos reglas que no se negocian.** Sólo Lean crea flechas: una táctica existe
si y sólo si la sesión la aceptó en ese estado. Y el veredicto lo da el
**fichero** sobre la prueba ensamblada, no la sesión — el REPL tiene registrado
un caso en que aceptó pruebas incorrectas, así que la sesión busca y el fichero
decide.

De las cinco piezas **sólo la 2 llegó al camino servido**. El resto está
construido, medido y fuera hasta que la puerta del paso 3 —¿verifica más que lo
servido?— se corra con un modelo; esa es la única que gasta API.

```bash
python -m scripts.sesion_contra_fichero     # la puerta del paso 1
python -m scripts.cascada_por_estado        # la del paso 2
python -m scripts.fuentes_del_lazo --n 60   # de dónde salen las tácticas
python -m scripts.phi_de_estados            # φ
```

---

## 8. Tests y guardianes

**3035 tests en 123 suites.** Los que más valen no comprueban que el código
funcione, sino que **no vuelva a mentir**:

| guardián | qué impide |
|---|---|
| `test_cobertura_consultas` | que el grafo deje de engancharse con las consultas reales sin avisar |
| `test_interpretacion` | que un nodo generado se cuele como si estuviera interpretado |
| `test_domain_tactic_pipeline` | que el prior del área vuelva a adelantar al objetivo |
| rutas absolutas | que un `except` mudo degrade el sistema en silencio |
| cifras declaradas | que la documentación anuncie números que ya no son ciertos |
| `test_alineacion` | que las piezas dejen de decir lo mismo entre sí |
| `test_anclas` | que el prompt ofrezca como verificado un nombre que esta Mathlib no tiene, que entre una flecha al revés sin revisar, o que un concepto pierda su categoría al cambiar Mathlib |
| `test_generador_mathlib` | que regenerar la capa de Mathlib la vacíe o la cambie en silencio |

```bash
python -m pytest tests/ -o "addopts="
```

### El auditor de alineación

Los tests comprueban que **cada pieza cumple su contrato**. Eso no basta:
`FUSIONES` llegó a declarar ocho fusiones con **cero aplicadas** —las ocho
seguían siendo nodo vivo— y ningún test falló, porque la tabla declaraba bien
y el grafo cargaba bien. Nadie preguntaba si una cosa correspondía con la otra.

```bash
python -m scripts.alineacion
```

Siete comprobaciones, y dos distinciones que las hacen usables:

- **historia vs referencia viva.** Un id retirado en prosa es trazabilidad y se
  queda; en un `dict` que alguien consulta, está roto. Lo separa parseando con
  `ast`, no con `grep`.
- **fallo vs aviso.** `homology` también es una palabra del emparejador, no
  sólo una etiqueta retirada. Un auditor que se dispara con código correcto
  entrena a ignorarlo.

La séptima es la que más dura: **cada medición escribe la huella del grafo que
midió**. `banco_herald.json` decía «10,3 % de precisión» y la documentación lo
citaba como la cifra de hoy; se había medido sobre un grafo de 352 nodos que
todavía tenía tres que ya no existen. Ni el fichero ni la documentación mentían
por separado — faltaba la pregunta *¿y esto sobre qué grafo?*, que nadie podía
hacerse porque el dato no estaba escrito. Es la disciplina del modelo nulo una
vuelta más arriba: **cada cifra con su grafo**.

---

## 9. Lo que se midió y se quitó

Estos resultados costaron tanto trabajo como los positivos. Están aquí para que
nadie los repita — y desde el 2026-09-21, lo que además tenía código, ya no lo
tiene: se quitó y quedó su registro en
[`data/descartado.json`](data/descartado.json), con la cifra, el nulo y el
commit donde se puede leer entero.

**La elección de imports no aporta, y no queda margen.** Dar el módulo de cada
nombre ofrecido es imprescindible; proponer *además* módulos vecinos del grafo
empata: 18 de 20 enunciados elaboran, los mismos 18 que con un conjunto fijo de
tres módulos, y cuesta un 11 % más de tiempo. De 40 casos fallan 3: uno
necesita `open Real`, otro usa sintaxis vieja, y sólo uno es de imports.
**Margen real: 2,5 puntos.** *(quitado)*

**Las premisas no cierran pruebas.** Añadir tácticas con premisas costó 231
invocaciones extra de Lean y cerró **cero**. La razón es aritmética: la
cobertura es del 14 %, o sea una de cada siete, y una prueba las necesita
*todas*. Una métrica de recuperación **no se traduce en cierres**.

**Tres emparejadores fallaron, y la causa no era el emparejador.** Búsqueda
plana 43,9 %, descenso anclado en pilares 11,8 %, embeddings 11,9 % — los tres
por debajo del 79,4 % de decir siempre «álgebra». Para `(a+b)² = a²+2ab+b²`
**no existía el nodo**: los 35 conceptos de álgebra eran todos de álgebra abstracta.

**Podar por área tampoco sirve, ni acertando el área.** Con localización
*perfecta* la cobertura sube de 6,0 % a 6,8 %; el modelo nulo da 9,8 %. Afinar
a sub-área empeora: el espacio se divide por cuarenta, el techo sube 0,3 puntos
y acertar es la mitad de fácil. Y una sospecha mía era falsa — el **77,1 %** de
las premisas está en la misma área que el teorema, así que la poda no tira lo
que hace falta: simplemente no ayuda.

**226 de los 447 nombres generados no son un término de Mathlib**: 206 no
existen y 20 son sólo un namespace. Estaban *deducidos* de la ruta del
módulo; el filtro dejaba pasar `Basic` —un nombre de fichero— igual que
`Polynomial` —un tipo—, y lo que se leía de una declaración perdía su
namespace: `IsGaussian` es `ProbabilityTheory.IsGaussian`. Sólo Lean
distingue. 28 nodos se quedan sin ningún nombre válido. Durante un mes esto
dijo «95»: el verificador contaba los errores de `#check` y Lean se para a
los 100 (`maxErrors`), así que lo de detrás contaba como válido. Desde el
28-09 el generador los lee de la declaración (`data/sustantivos_mathlib.jsonl`)
y existen 560 de 562.

**La recuperación de lemas por contenido pierde contra la moda.** Sobre 23 243
pruebas reales: contenido 0,6 % de cobertura, ofrecer siempre los 20 lemas más
citados, 77 %. `sq_nonneg` no aparece en el enunciado ni tiene por qué — es una
*herramienta*, no un concepto del que el problema hable. *(quitado)*

**El llenado de huecos gastaba para nada que durase.** Cada cinco consultas, y antes de
enseñar la respuesta, el sistema le pedía al modelo un concepto nuevo para el grafo. Lo que
añadía se perdía al reiniciar, y el grafo solo crece por curación. *(quitado el 27-12-2026,
con los botones 👍/👎, que cambiaban un número que nadie leía)*

**La red neuronal aprendió una constante.** El GNN + PPO se entrenó hasta el
«100 % de precisión» sobre el objetivo «todo problema matemático → ASSIST», que
**se satisface con una constante**, y eso fue lo que aprendió: la misma acción
para un teorema, un saludo, una pregunta de geografía y un fragmento de Lean.
El 100 % del informe de entrenamiento no era un logro, era un modelo nulo con
otro nombre. El runtime ya la ignoraba con una sonda; ahora el código tampoco
está. *(quitado)*

**Un encoder de premisas entrenado para Lean tampoco entró.** Dentro del lazo,
con Lean de juez sobre 60 estados: 39 verificados contra 40 sin él, y 46 contra
48 junto a los vecinos de estado. Ninguna prueba cerrada usó una táctica suya.
Lo que sí hizo fue gastarse el presupuesto de Lean en plantillas que no cierran.
*(quitado)*

---

### El bucle que no cuesta dinero

Casi todos estos negativos se midieron sin gastar una llamada al modelo: se
graba la formalización una vez y se reejecuta el resto con Lean de juez. Cómo,
en el [flujo de trabajo](#10-el-flujo-de-trabajo).

---

## 10. El flujo de trabajo

Cómo entra —y cómo sale— una pieza de este sistema. No es una aspiración: es
lo que hacen los guardianes de la [sección 8](#8-tests-y-guardianes).

### El ciclo de una capacidad

```
     escribir la puerta          ¿qué mediría que esto sirve, y contra qué suelo?
            ↓                    se escribe ANTES de medir, en el docstring del banco
        construirla
            ↓
       medir sin API             Lean de juez · el nulo al lado · la huella del grafo
            ↓
     ┌──── ¿bate a su nulo? ────┐
     │ sí                       │ no
     ↓                          ↓
  cablearla y                quitarla, y dejar
  declararla en              su cifra en
  nucleo/decisor.py          data/descartado.json
```

**La puerta se escribe antes.** Los bancos de `scripts/` llevan en su
docstring qué miden, contra qué nulo y —los del lazo por pasos, donde la
disciplina está más apretada— qué resultado haría entrar la pieza. Escribirla después
es elegir la regla que te da la razón — y este repositorio ya se lo hizo a sí
mismo: la medición del orden de tácticas comparaba dos reglas entre sí, sin
suelo, y publicó «2,4× mejor» durante meses.

**El veredicto se lee, no se recuerda.** El decisor guarda la *ruta* al número
dentro del fichero de medición, no el número. Volver a medir cambia la conducta
sin tocar código, y `test_ninguna_ruta_de_evidencia_esta_rota` falla si una ruta
deja de resolver: una capacidad que se apaga en silencio sería peor que no
tener decisor.

**Y si pierde, se va.** Hasta el 21 de septiembre de 2026 lo que perdía se
quedaba apagado «por si acaso»; hoy se borra y queda el registro —qué hacía, su
cifra, su nulo y el commit donde vive su código—. Diez capacidades salieron así
(§9). Descartar no es borrar: sin el registro, dentro de seis meses alguien
vuelve a construir lo mismo.

### Medir sin gastar

Casi todo se mide con Lean de juez y **cero llamadas al modelo**. El truco es
grabar la formalización una vez y reejecutar el resto cuantas veces haga falta:

```bash
METAMAT_GRABAR=1 python -m nucleo chat     # graba mientras trabajas
python scripts/replay.py                   # reproduce el camino servido, sin API
```

La frontera está donde tiene que estar: se graba el código del modelo *antes*
de que Lean lo vea. Si el gancho se moviera detrás, el replay mediría el
sistema contra su propia salida — hay un test que lo impide.

El revisor de pruebas (§5bis) se mide igual. Sus bancos traen la lectura y la
formalización escritas a mano —o grabadas de una revisión con el modelo— y todo
lo de Lean se repite gratis: los casos y su resultado quedan en `data/`
(`banco_revisor_texto_casos.json`, `banco_revisor_rojo_convenios_casos.json`,
`banco_revisor_lean_rojo_casos.json` y sus `_2026-11-21.json`). Un banco de
verdad **no pasa con una sola afirmación falsa**; el veredicto ideal de cada
caso es lo más fuerte que el método puede decir sin mentir, y si queda por
debajo de la verdad, el caso dice por qué.

Lo único que sí gasta: el banco de fidelidad, la puerta con modelo del lazo
por pasos (§7) y leer y formalizar una prueba nueva en el revisor.

### Antes de cada commit

```bash
python -m pytest tests/ -o "addopts="      # la suite entera; el recuento, en la insignia
python -m scripts.alineacion               # ¿las piezas dicen lo mismo entre sí?
python -m scripts.auditar_artefacto        # ¿cada cifra publicada sigue siendo la suya?
python -m scripts.anclas --reusar          # si cambiaron flechas (--sondear: nombres o Mathlib)
python -m scripts.cifras_de_tests          # reescribe los recuentos en los 7 sitios
python -m scripts.frase_del_catalogo       # reescribe la frase del decisor
```

Los dos primeros son de naturaleza distinta y hacen falta los dos: los tests
comprueban que **cada pieza cumple su contrato**, y el auditor que **las piezas
se corresponden entre sí**. `FUSIONES` llegó a declarar ocho fusiones con cero
aplicadas sin que fallara un solo test, porque la tabla declaraba bien y el
grafo cargaba bien; nadie preguntaba si una cosa correspondía con la otra.

Los tres últimos **reescriben** documentación desde el código: los recuentos de
tests y la frase del catálogo del decisor no se escriben a mano, porque una
cifra escrita a mano envejece en silencio.

### Dónde queda cada cosa

| qué | dónde |
|---|---|
| cada medición, con su método en el docstring | `scripts/*.py` |
| su resultado, con la **huella del grafo** que midió | `data/*.json` |
| lo que se quitó, con su cifra y su commit | `data/descartado.json` |
| qué corre y por qué, por consulta | `nucleo/decisor.py` |
| el documento largo, y su fuente | [artefacto](https://claude.ai/artifact/HvRhJLUKDkxrQW7GjLhZrg) · `docs/arquitectura_nle.html` |
| el entorno de un teorema, como lo ve el alumno: dónde vive, qué se ofreció al modelo, dónde se demostró | `scripts/entorno_del_alumno.py` → `data/entorno_del_alumno.json` · `docs/entorno_del_alumno.html` |

La huella no es un adorno. `banco_herald.json` decía «10,3 % de precisión» y la
documentación lo citaba como la cifra de hoy; se había medido sobre un grafo de
352 nodos con tres que ya no existen. Ni el fichero ni el documento mentían por
separado — faltaba la pregunta *¿y esto sobre qué grafo?*.

### El día a día en esta máquina

El sistema arranca solo al iniciar sesión (Programador de tareas → el lanzador
`Metamatematico.vbs`, que llama a `Metamatematico.ps1`) y queda en
`http://localhost:8501`. El acceso directo del escritorio abre eso mismo.

```powershell
# reiniciarlo tras tocar el código (mata lo que escuche en 8501 y relanza)
wscript.exe E:\Metamatematico\Metamatematico.vbs
# los registros
Get-Content E:\Metamatematico\logs\streamlit_error.log -Tail 20
```

---

## 11. Instalación y uso

```bash
git clone https://github.com/metamatematico/Metamatematico---Razonamiento-Formal-con-Lean.git
cd Metamatematico---Razonamiento-Formal-con-Lean
pip install -r requirements.txt

# Lean 4 + Mathlib, en la versión que fija lakefile.toml (no hay que actualizarla)
lake exe cache get && lake build   # 20-30 min la primera vez

# la clave de API, en .env (gitignored)
echo "ANTHROPIC_API_KEY=sk-..." > .env

streamlit run app.py               # interfaz
python -m nucleo chat              # REPL
```

Los índices derivados de Mathlib se reconstruyen con:

```bash
python -m scripts.mapa_modulos_mathlib
python scripts/construir_lista_lemas.py --escribir
python scripts/construir_indice_premisas.py
lake exe graph --to Mathlib data/mathlib_imports.dot
```

---

## 12. Estructura del repositorio

```
nucleo/
  core.py                 el orquestador: Nucleo.process()
  peticion.py             qué se pide: demostrar, una pista, una duda, algo del archivo
  conversacion.py         lo que se contesta sin Lean, y lo que se toma del archivo
  leer_pdf.py             el texto de un PDF, en el orden de la página
  decisor.py              qué capacidad corre, leyendo su medición
  rutas.py                dónde está cada cosa, sin rutas absolutas
  graph/                  la categoría de conceptos
    interpretacion.py     el veredicto: qué es cada nodo, y su `teoria`
    complexity.py         colímites y orden de complejidad
    estados.py            la categoría de estados de prueba
  lean/
    client.py             habla con Lean — el fichero, que es quien decide
    filtro.py             lo que no se manda a Lean, venga de donde venga
    instancias_ajenas.py  lo que Lean compila y no cuenta: otro `<` con el mismo nombre
    sesion.py             el REPL que no se apaga — la sesión, que busca
    cascada_sesion.py     las 12 tácticas sobre la sesión
    solver_cascade.py     la cascada y el TacticRanker que la ordena
    busqueda_amplia.py    la última búsqueda: las mismas tácticas, en toda Mathlib
    premisas.py           qué lemas citar cuando la táctica desnuda no basta
  lazo/                   el lazo por pasos: mediador, proponentes, φ
  sintaxis/               el árbol de la consulta, antes de gastar nada
  revisor/                el revisor de pruebas: la de la persona, paso a paso
    pruebas_del_documento.py
                          cada enunciado del documento con su prueba, sin modelo
    lectura.py            la prueba en pasos (una llamada al modelo; como mucho, dos)
    formal.py             cada paso en Lean, con lo que tiene delante
    decidir.py            Lean decide cada paso; la composición
    hoja.py               las definiciones del documento, en Lean, si se piden
    probar.py             con ellas, la prueba de un paso, escrita por el modelo
    texto.py              el camino de texto entero, y la vuelta por paso
    lean_ajeno.py         el camino Lean: el código de la persona, tal cual
    informe.py            el PDF de la revisión
  pillars/
    math_domains.py       los 211 nodos curados de dominio
    mathlib_taxonomy.py   los 124 generados (GENERADO — no editar a mano)
    grafo_curado.py       el grafo curado a solas, que miden los tests

scripts/                  cada medición, con su método en el docstring
MetamathProver/           262 teoremas Lean · 32 archivos
tests/                    3035 tests en 123 suites
data/                     índices derivados (los grandes van en .gitignore)
  descartado.json         lo que se midió, no batió a su nulo y se quitó
```

---

## 13. Lo que no está

**Sin respuesta todavía.**

- Qué aporta el contexto que el grafo pone en el prompt de sistema: va en todas las
  campañas y nunca se ha quitado para comparar ([§6](#6quinquies-el-grafo-y-los-modelos-la-ida-y-la-vuelta)).
  Del vocabulario del paso 1 sí se sabe: 107 contra 107 en 285 consultas, no sube la tasa.
- Si el modelo acierta más pensando más: siempre trabaja con esfuerzo bajo.
- Cuánto suben de verdad los intentos de más y el aviso: la cifra sale de campañas ya
  grabadas, no de correr el sistema con ellos.
- Si las definiciones del documento en Lean ayudan: 8 pasos de 63 contra 6 no lo dice, ni qué
  parte sería de ellas y qué parte de que el modelo escriba las pruebas
  ([§5bis](#5bis-el-revisor-de-pruebas-la-prueba-de-la-persona-paso-a-paso)).

**Identificado y sin arreglar.**

- **El emparejamiento consulta→concepto deja sin concepto el 37 %** de 3 000
  consultas etiquetadas, con 2,22 conceptos por consulta de media, desde que el
  28-10-2026 dejó de elegir módulos; antes, el 7,7 % y 6,95. Y no hay
  lematización, así que `primos` sigue sin casar con `primo`.
- **Los pasos 1 y 3 no son independientes.** El 3 reusa el `context` del 1
  (`core.py:2513`), así que si el emparejamiento falla, el 3 hereda el fallo. Se
  venían describiendo como tres actuaciones separadas y son dos más una.
- Las tácticas como nodos: 597 aristas entrando en 9 sumideros. La categoría
  donde son flechas ya existe —la de estados de prueba— y el lazo por pasos la
  construye en vivo; el defecto es de este grafo, no del sistema.
- Los nombres de los nodos generados estaban *deducidos* de la ruta del
  módulo, y 226 de 447 no eran un término. Desde el 28-09 se leen de la
  declaración y existen 560 de 562. No se inyectan: con los nombres viejos la
  precisión caía por debajo del azar, y con los nuevos no se ha vuelto a medir.
- De las seis dependencias bajo sospecha de ir al revés, dos lo estaban y se
  corrigieron el 28-09; las dos que la sonda aún marca son inclusiones,
  correctas, con su motivo en `tests/test_anclas.py`.

**Lo que el sistema no hace.**

- No demuestra teoremas por sí solo: formaliza y verifica.
- El grafo no decide qué es cierto en ningún punto. Eso es Lean, siempre.
- El revisor no comprueba que cada paso escrito en Lean diga lo mismo que la
  frase de la persona, ni los hechos que el sistema escribe al pasarla a Lean: los
  enseña juntos y dice qué pasos dependen de ellos.
- Sin API no hay formalización, ni chat, ni banco de fidelidad, ni revisión de
  una prueba escrita en texto. Lo que sigue vivo sin ella es validar y mejorar
  el núcleo, y revisar una prueba escrita en Lean.

---

**Licencia MIT** · Leonardo Jiménez Martínez, BIOMAT — Centro de Biomatemáticas
