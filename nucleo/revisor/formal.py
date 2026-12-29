# -*- coding: utf-8 -*-
"""Formalizar los pasos de una prueba y MONTAR sus declaraciones de Lean (20-11-2026).

EL MODELO DA PROPOSICIONES; LAS DECLARACIONES LAS MONTA PYTHON
-------------------------------------------------------------
Si el modelo escribiera cada `theorem paso_k (…) : P` entero, podría soltar una
hipótesis en un paso, cambiar ℝ por ℕ o dejar una variable sin declarar. La
sonda 2 del 20-11 (tmp/revisor_sonda_2.lean) lo vio: con `autoImplicit`
encendido, un `k` sin declarar se vuelve `{k : ℤ}` cualquiera, el paso correcto
pasa a ser falso y SU «REFUTACIÓN» COMPILA. Por eso el modelo devuelve JSON
—las variables una vez, y por paso solo su proposición— y aquí se montan las
declaraciones: mismos binders por construcción, cada objeto introducido con su
propiedad, y `set_option autoImplicit false` (una variable suelta es un error
de tipado: «no se pudo escribir en Lean», nunca «no se sigue»).

LOS DOS CONTEXTOS DE UN PASO
----------------------------
    citado   las variables y las hipótesis del enunciado, los objetos a su
             alcance con su propiedad, los supuestos que lo encierran, los
             pasos que la persona dice usar y los hechos de su «porque»
    máximo   lo mismo, con TODOS los pasos anteriores a su alcance

«✅ Se sigue» se busca en el citado; «🔍 No se sigue» exige un contraejemplo que
cumpla el MÁXIMO (si solo cumple el citado, es «no se sigue de lo que citas»:
un hueco de cita, no un error).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Optional

from nucleo.lean.filtro import se_ejecuta
from nucleo.revisor.lectura import Lectura, _objeto, _plano, en_su_ambito

SISTEMA_FORMALIZAR = ("Escribes proposiciones de Lean 4 con Mathlib. Respondes solo con "
                      "JSON válido, sin texto alrededor.")

PROMPT_FORMALIZAR = """Escribe en Lean 4 (con Mathlib) las proposiciones de esta demostración, SIN ARREGLARLA.

Devuelve SOLO un objeto JSON con esta forma:
{{
  "variables": [{{"nombre": "n", "tipo": "ℤ"}}],
  "hipotesis": [{{"id": "h1", "prop": "Even n"}}],
  "conclusion": "Even (n ^ 2)",
  "pasos": [{{"id": "p1", "prop": "∃ k, n = 2 * k", "nuevas": []}}],
  "abstractos": [],
  "citados": [],
  "modulos": []
}}

Reglas, todas obligatorias:
1. Solo proposiciones de Lean 4: nada de `theorem`, de pruebas ni de `sorry`.
2. Las variables del enunciado van UNA vez en "variables", con su tipo. Las
   proposiciones usan exactamente esos nombres; no uses una variable que no
   esté declarada. Una hipótesis, también un supuesto general del documento («en
   todo el texto los grupos son finitos»), habla de LOS OBJETOS DEL ENUNCIADO
   (`Finite G`), nunca de todos los tipos (`∀ H : Type, …`, que es falso en Lean).
3. Un paso «sea», «obtiene» o «define» declara sus objetos en "nuevas" (nombre y
   tipo) y en "prop" la propiedad que los define (en «define», una igualdad:
   `δ = ε / 2`). Un paso «supone»: en "prop", lo que se supone; si la suposición
   introduce objetos («supongamos que hay enteros m y n con m² = 2n²»), decláralos
   también en "nuevas". Un paso «casos»: en "prop", la disyunción de los casos, en
   el orden del texto.
4. Cada hecho del «porque» de un paso va como un paso más, con id "<id>.r1",
   "<id>.r2"…, y en "prop" el hecho.
5. Escribe lo que el texto dice, AUNQUE SEA FALSO. No añadas hipótesis ni
   condiciones que el texto no pone.
6. "modulos": módulos de Mathlib que hagan falta además de los básicos (aritmética,
   orden, ℝ, paridad, primos): los de las nociones que uses (grupos, anillos,
   conjuntos, Finset, topología, espacios métricos, álgebra lineal, medida…), o [].
   Un módulo que no existe se ignora, y el de cada nombre de Mathlib que uses se
   añade solo.
7. LO QUE MATHLIB NO TIENE NO SE DEFINE: SE ABSTRAE. Lo que Mathlib tiene, con
   Mathlib (grupos y subgrupos, anillos e ideales, espacios topológicos y métricos,
   continuidad, límites, derivadas, medidas, grafos simples, matrices…). Si la
   prueba usa nociones que Mathlib no tiene (una superficie mínima, una solución
   débil de una EDP, una variedad de Fano, la propiedad de Radon–Nikodym de un
   espacio de Banach, una noción que define el propio documento…), NO las
   definas: decláralas en "abstractos" como tipos o predicados sin definición, con
   su tipo de Lean: [{{"nombre": "Superficie", "tipo": "Type"}},
   {{"nombre": "Minima", "tipo": "Superficie → Prop"}},
   {{"nombre": "Genero", "tipo": "Superficie → ℕ"}}]. Y los resultados que la prueba
   CITA (lemas, proposiciones, teoremas de otros), en "citados", enunciados con
   esos nombres: [{{"id": "teorema_3_1", "fuente": "Teorema 3.1",
   "prop": "∀ S : Superficie, Minima S → Embebida S → Genero S = 0"}}]. Así Lean
   comprueba la LÓGICA de la prueba relativa a lo que cita, sin demostrar lo citado.
   CADA RESULTADO CITADO, CON SUS HIPÓTESIS: una implicación universal sobre
   variables PROPIAS (∀ S, hipótesis → conclusión), nunca su conclusión aplicada a
   los objetos de esta prueba («Genero S0 = 0» no es el Teorema 3.1): una cita sin
   hipótesis ya dice lo que el paso tiene que deducir, y Lean no comprobaría nada.
   Si un tipo o una función ya existe en Mathlib (ℝ, ℂ, Set, Finset, Subgroup,
   ENNReal…), úsalo y pon su módulo en "modulos".
7b. LO QUE LA PRUEBA JUSTIFICA CON SU PROPIO ARGUMENTO, TAMBIÉN EN "citados". Si un
   paso sobre nociones abstractas se apoya en un cálculo o un argumento del texto
   que no se puede escribir con Mathlib (una estimación, un recuento, una ley de
   transformación, «es estándar que…»), pon ese hecho en "citados" igual que un
   resultado citado: implicación universal sobre variables propias, con sus
   hipótesis, y "fuente" «hecho del texto: …» (o «hecho estándar: …» si el texto lo
   da por sabido): [{{"id": "energia_decrece", "fuente": "hecho del texto: la
   energía de una solución débil no crece con el tiempo", "prop": "∀ (v : Solucion)
   (s t : ℝ), Debil v → s ≤ t → Energia v t ≤ Energia v s"}}].
   Cada nombre que uses ahí (una norma, un grado, una curvatura…) va en
   "abstractos" con su tipo, como cualquier noción: uno sin declarar no se puede
   escribir en Lean y ese hecho se queda fuera de la revisión.
   Así Lean comprueba cómo se encadenan los pasos, y el informe los lista para que
   una persona los compruebe.
7c. CADA NOCIÓN CON UN SOLO NOMBRE, Y UNIDA A LO ANTERIOR. No inventes un predicado
   nuevo para lo que afirma cada paso: escribe cada paso con las nociones que ya
   salen (en el enunciado, en lo citado, en los pasos anteriores), con el MISMO
   nombre y la misma forma cada vez que hablen de lo mismo. Una noción nueva solo
   entra con un paso «define», o con el hecho que la une con lo anterior (en
   "citados", o como hecho del paso). Si «S es una esfera» sale de que «S es mínima,
   compacta y de género 0», el paso es `Esfera S`, la cita `∀ T, Minima T →
   CompactaS T → Genero T = 0 → Esfera T`, y lo que da `Minima S`, `CompactaS S` y
   `Genero S = 0` tiene que estar delante: un paso cuya noción no sale en nada de lo
   anterior no se puede seguir de ello.
8. Sé compacto: nada de comentarios ni explicaciones dentro del JSON.

La lectura de la demostración (enunciado y pasos con su id y su clase):
{lectura}"""


@dataclass
class Variable:
    nombre: str
    tipo: str


@dataclass
class PasoFormal:
    id: str
    prop: str
    nuevas: list = field(default_factory=list)


@dataclass
class Formal:
    variables: list = field(default_factory=list)
    hipotesis: list = field(default_factory=list)      # [(id, prop)]
    conclusion: str = ""
    pasos: dict = field(default_factory=dict)          # id → PasoFormal
    modulos: list = field(default_factory=list)
    gasto: Optional[dict] = None
    error: str = ""
    #: nociones que Mathlib no tiene, sin definición: [Variable(nombre, tipo)]
    abstractos: list = field(default_factory=list)
    #: resultados que la prueba cita, como hipótesis: [(id, prop, fuente)]
    citados: list = field(default_factory=list)
    crudo: str = ""
    #: lo que no cuadra en la formalización y se enseña (citas sin hipótesis…)
    avisos: list = field(default_factory=list)
    #: pasos (y hechos) cuya proposición NO TIPA en Lean: se dejan fuera de lo que
    #: tienen delante los demás (20-11-2026: p8 del Teorema A con Haiku no tipaba y,
    #: como era hipótesis de todos los de detrás, los 17 siguientes caían con él).
    #: Sus objetos siguen, salvo que tampoco tipen (`objetos_fuera`).
    no_tipan: list = field(default_factory=list)
    objetos_fuera: list = field(default_factory=list)
    #: hipótesis del enunciado que la formalización no trae: sin ellas no se
    #: certifica ninguna refutación (`excluidos_delante`, el enunciado)
    hipotesis_fuera: list = field(default_factory=list)
    #: las instancias supuestas, detrás de las de la persona (`en_orden`): se
    #: prueba si la base no tipa con ellas delante (`Module R M` antes que
    #: `AddCommGroup M`, la revisión adversarial del 21-11-2026)
    instancias_tarde: bool = False
    #: PASOS QUE EL MODELO NO ESCRIBIÓ (28-11-2026): con Haiku, en la Proposición 4.1
    #: del paper modelo faltaban tres hechos de 40 y la revisión
    #: entera acababa en «no se pudo revisar». Ahora quedan como «no se pudo
    #: escribir en Lean» y, sin ellos delante, no se certifica ninguna refutación
    sin_escribir: list = field(default_factory=list)
    #: PIEZAS DE LA BASE QUE NO TIPAN (28-11-2026): [rol, nombre, tipo, error]. Con
    #: Haiku, la Proposición 4.1 del paper modelo citó una ley con una
    #: `B` que no declaró, y como la base va en todas las declaraciones, la revisión
    #: entera acababa en «no se pudo revisar». Ahora esa pieza se deja fuera
    #: (`decidir.reparar_cabecera`) y, sin ella delante, no se certifica ninguna
    #: refutación (`excluidos_delante`) ni se buscan contraejemplos del enunciado
    fuera_de_la_base: list = field(default_factory=list)
    #: LOS HECHOS DE ENLACE (28-11-2026, `revisor/enlace.py`): los que el sistema escribió
    #: desde el texto para unir un paso con lo anterior, ya en `citados` con el prefijo
    #: `enl_`: [{paso, id, prop, fuente, cita, en_el_texto}]; y los que no entraron, con
    #: su motivo: [[paso, motivo]]
    enlaces: list = field(default_factory=list)
    enlaces_rechazados: list = field(default_factory=list)

    def a_dict(self) -> dict:
        d = asdict(self)
        d["hipotesis"] = [list(h) for h in self.hipotesis]
        d["citados"] = [list(c) for c in self.citados]
        return d

    @classmethod
    def de_dict(cls, d: dict) -> "Formal":
        d = dict(d or {})
        d["variables"] = [Variable(**v) for v in d.get("variables") or []]
        d["hipotesis"] = [tuple(h) for h in d.get("hipotesis") or []]
        d["abstractos"] = [Variable(**v) for v in d.get("abstractos") or []]
        d["citados"] = [tuple(c) for c in d.get("citados") or []]
        d["pasos"] = {k: PasoFormal(id=v["id"], prop=v["prop"],
                                    nuevas=[Variable(**x) for x in v.get("nuevas") or []])
                      for k, v in (d.get("pasos") or {}).items()}
        return cls(**d)


def lectura_para_el_prompt(lect: Lectura) -> str:
    d = {"enunciado": {"hipotesis": [{"id": h.id, "dice": h.dice} for h in lect.hipotesis],
                       "conclusion": lect.conclusion},
         "pasos": [{"id": p.id, "clase": p.clase, "subclase": p.subclase,
                    "dentro_de": p.dentro_de, "afirma": p.afirma, "porque": p.porque,
                    "hechos": [{"id": "%s.r%d" % (p.id, i), "dice": h}
                               for i, h in enumerate(p.hechos, 1)],
                    "usa": p.usa} for p in lect.pasos]}
    return json.dumps(d, ensure_ascii=False, indent=1)


def _variables(v) -> list:
    out = []
    for x in v or []:
        if isinstance(x, dict) and _plano(x.get("nombre")) and _plano(x.get("tipo")):
            out.append(Variable(nombre=_plano(x["nombre"]), tipo=_plano(x["tipo"])))
    return out


#: LETRAS QUE SE PARECEN (28-11-2026). Del PDF salen símbolos que se ven como letras
#: y no lo son, y el modelo los copia: `∆` (incremento, U+2206) por `Δ`, `µ` (micro)
#: por `μ`, `−` (el signo menos de la tipografía) por `-`. Lean no los acepta como
#: nombres ni como operadores: en el Teorema A del paper modelo, con
#: Haiku, la base caía con «expected token» por un `∆`. Los que tienen equivalente
#: CANÓNICO (el ohmio Ω es Ω, el kelvin K es K, el ángstrom Å es Å)
#: los arregla la forma NFC, que no toca nada más; la NFKC no sirve: haría de ℝ una R
#: y de x₁ un x1.
_PARECIDAS = {"∆": "Δ", "µ": "μ", "−": "-", "∕": "/",
              "∗": "*", "′": "'"}


def normalizar_letras(texto: str) -> tuple:
    """(texto con cada símbolo parecido cambiado por su letra, los cambiados)."""
    import unicodedata
    texto = texto or ""
    cambios = sorted({c for c in texto
                      if c in _PARECIDAS or unicodedata.normalize("NFC", c) != c})
    if not cambios:
        return texto, []
    return unicodedata.normalize("NFC", texto).translate(str.maketrans(_PARECIDAS)), cambios


#: `∀ (H : Type) [Group H], …`, `∀ X : Type*, …`, `∀ {α : Sort u}, …`: una proposición que
#: cuantifica sobre TODOS los tipos
_SOBRE_TODOS_LOS_TIPOS = re.compile(r"^\s*∀\s*[({⦃]?\s*[^,:()]*:\s*(?:Type|Sort)\b")


def _lo_que_va_a_lean(f: Formal) -> list:
    """Los trozos de una formalización que acaban en un fichero de Lean (la fuente de una cita,
    no: es prosa y no llega)."""
    vs = f.variables + f.abstractos + [v for p in f.pasos.values() for v in p.nuevas]
    return ([x for v in vs for x in (v.nombre, v.tipo)] + [x for h in f.hipotesis for x in h]
            + [x for c in f.citados for x in c[:2]] + [p.prop for p in f.pasos.values()]
            + list(f.modulos) + [f.conclusion])


def leer_respuesta(respuesta: str, lect: Lectura) -> Formal:
    respuesta, parecidas = normalizar_letras(respuesta)
    d = _objeto(respuesta)
    if d is None:
        return Formal(error="El modelo no devolvió una formalización que se pueda leer (JSON).")
    f = Formal(variables=_variables(d.get("variables")),
               conclusion=_plano(d.get("conclusion")),
               modulos=[_plano(m) for m in d.get("modulos") or [] if _plano(m)])
    for k, h in enumerate(d.get("hipotesis") or [], 1):
        if isinstance(h, dict) and _plano(h.get("prop")):
            f.hipotesis.append((_plano(h.get("id")) or "h%d" % k, _plano(h["prop"])))
    f.abstractos = _variables(d.get("abstractos"))
    for k, c in enumerate(d.get("citados") or [], 1):
        if isinstance(c, dict) and _plano(c.get("prop")):
            ident = re.sub(r"\W", "_", _plano(c.get("id")) or "citado_%d" % k)
            f.citados.append((ident, _plano(c["prop"]), _plano(c.get("fuente"))))
    for p in d.get("pasos") or []:
        if isinstance(p, dict) and _plano(p.get("id")):
            f.pasos[_plano(p["id"])] = PasoFormal(id=_plano(p["id"]), prop=_plano(p.get("prop")),
                                                  nuevas=_variables(p.get("nuevas")))
    malo = se_ejecuta(_lo_que_va_a_lean(f))
    if malo:
        f = Formal(error="Lo que el modelo escribió en Lean trae %s: es código que se ejecuta en tu "
                         "ordenador, no parte de un enunciado, y no se compila. Mira si tu documento "
                         "trae texto dirigido a un modelo." % " y ".join(malo))
        f.no_insistir = True
        return f
    # UN OBJETO ESCRITO DENTRO DE UN ∃ (20-11-2026): en el Teorema A, Haiku escribió
    # «sea Δ0 libre de torsión…» como `∃ Δ0 : Set G, …` sin declarar Δ0 en
    # "nuevas", y los pasos siguientes, que hablan de Δ0, no tipaban. Si un paso que
    # introduce objetos no los declara y su proposición empieza por ∃, el objeto es
    # lo ligado y su propiedad, el cuerpo.
    normalizar_objetos(f, lect)
    if parecidas:
        import unicodedata
        f.avisos.append("La formalización traía símbolos que se parecen a letras y Lean no "
                        "acepta (%s): se escribieron como %s." % (
                            ", ".join(parecidas),
                            ", ".join(_PARECIDAS.get(c) or unicodedata.normalize("NFC", c)
                                      for c in parecidas)))
    f.avisos += avisos_de_citas(f)
    ids = ids_que_se_formalizan(lect)
    faltan = [i for i in ids if i not in f.pasos]
    if faltan and len(faltan) == len(ids):
        f.error = "La formalización no trae %s." % ", ".join(faltan)
    elif faltan:
        # no tumba la revisión: esos pasos salen «no se pudo escribir en Lean» y,
        # como pueden ser lo que descarta un contraejemplo, no se refuta nada
        f.sin_escribir = faltan
        f.avisos.append("El modelo no escribió en Lean %s: %s «no se pudo escribir en Lean» "
                        "y, sin %s delante, ningún paso se da por refutado."
                        % (", ".join(faltan), "queda como" if len(faltan) == 1 else
                           "quedan como", "él" if len(faltan) == 1 else "ellos"))
    if not f.conclusion:
        f.error = (f.error + " " if f.error else "") + "La formalización no trae la conclusión."
    # LAS HIPÓTESIS, TODAS (21-11-2026, la revisión adversarial): una que la
    # formalización traía vacía o se saltaba desaparecía sin aviso, y sin ella un
    # contraejemplo del enunciado salía «falso» certificado. Con alguna de menos
    # (y no solo renombrada) se sigue, pero sin certificar ninguna refutación.
    # (se comparaba CUÁNTAS había: con una de menos y otra inventada, la cuenta cuadraba y
    # no se decía nada; 19-12-2026, la revisión adversarial)
    from nucleo.revisor.dependencias import hipotesis_que_faltan
    perdidas = hipotesis_que_faltan(lect, f)
    if perdidas:
        f.hipotesis_fuera = perdidas
        f.avisos.append("La formalización no trae la hipótesis %s del enunciado: sin ella "
                        "no se puede decir que un paso no se siga, ni que el enunciado sea "
                        "falso, así que ninguna refutación cuenta." % ", ".join(perdidas))
    # UNA HIPÓTESIS SOBRE TODOS LOS TIPOS (29-11-2026, la app con un documento de grupos:
    # «en todo el texto los grupos son finitos» salió `∀ (H : Type) [Group H], Finite H`).
    # Así escrita es una ley sobre TODOS los tipos, falsa en Lean (ℤ es un grupo infinito),
    # y con ella delante se podría deducir cualquier cosa. Se deja fuera con su aviso: los
    # pasos se juzgan sin ella y ninguna refutación cuenta
    for h_id, prop in list(f.hipotesis):
        if _SOBRE_TODOS_LOS_TIPOS.match(prop or ""):
            f.hipotesis = [(i, p) for i, p in f.hipotesis if i != h_id]
            if h_id not in f.hipotesis_fuera:
                f.hipotesis_fuera.append(h_id)
            f.avisos.append("La hipótesis %s («%s») está escrita sobre TODOS los tipos: así es "
                            "una ley que suele ser falsa en Lean, y con ella delante se podría "
                            "deducir cualquier cosa. Se deja fuera: los pasos se juzgan sin "
                            "ella y ninguna refutación cuenta. Lo que el texto supone es de los "
                            "objetos del enunciado." % (h_id, " ".join(prop.split())[:120]))
    return f


_LIGADOR = re.compile(r"^\s*(?:\(\s*([^():]+?)\s*:\s*([^()]+?)\s*\)|([^\s(),:]+(?:\s+[^\s(),:]+)*)\s*:\s*([^,]+?))\s*(?=[,(])")


def objetos_del_existencial(prop: str) -> tuple:
    """`∃ (a : T) (b : U), P` o `∃ a b : T, P` → ([Variable], «P»); ([], prop) si
    la proposición no empieza por un ∃ con tipos explícitos."""
    s = (prop or "").strip()
    if not s.startswith("∃"):
        return [], prop
    resto, nuevas = s[1:].strip(), []
    while True:
        m = _LIGADOR.match(resto)
        if not m:
            break
        nombres = (m.group(1) or m.group(3) or "").split()
        tipo = (m.group(2) or m.group(4) or "").strip()
        if not nombres or not tipo:
            break
        nuevas += [Variable(nombre=n, tipo=tipo) for n in nombres]
        resto = resto[m.end():].lstrip()
        if resto.startswith(","):
            cuerpo = resto[1:].strip()
            return (nuevas, cuerpo) if cuerpo else ([], prop)
    return [], prop


_SIN_TIPOS = re.compile(r"^\s*∃\s*((?:[^\W\d][\w'₀-₉]*\s*)+),\s*(.+)$", re.S)


def _existencial_sin_tipos(prop: str) -> tuple:
    """`∃ k m, P` o `∃ k, ∃ m, P` (sin tipos) → (["k", "m"], «P»); ([], prop) si no
    empieza así."""
    nombres, cuerpo = [], prop or ""
    while True:
        m = _SIN_TIPOS.match(cuerpo)
        if not m:
            break
        nombres += m.group(1).split()
        cuerpo = m.group(2).strip()
    return (nombres, cuerpo) if nombres else ([], prop)


def objeto_religado(pf) -> list:
    """Los objetos de un paso que su propia proposición vuelve a ligar con un ∃ (`k` en
    "nuevas" y `∃ k, …`): con ellos delante, el objeto declarado está LIBRE y un
    «contraejemplo» que le dé cualquier valor no dice nada de la prueba."""
    if not pf or not pf.nuevas:
        return []
    ligados = set(_existencial_sin_tipos(pf.prop)[0])
    ligados |= {v.nombre for v in objetos_del_existencial(pf.prop)[0]}
    return [v.nombre for v in pf.nuevas if v.nombre in ligados]


def citas_que_no_valen(f: "Formal") -> list:
    """[(id, fuente, motivo)] de los resultados citados que no sirven como cita.

    UNA CITA ESPECIALIZADA NO COMPRUEBA NADA (20-11-2026). En el Teorema A, Haiku
    escribió la Proposición 3.2 como «Completo Ω ∧ …» y el Lema 4.3 como
    «OK = Ω»: no el resultado, sino su conclusión aplicada a los objetos de esta
    prueba. Escrita así, la cita ES el paso, y el paso se cierra copiándola. El
    criterio: habla de los objetos de la prueba (sus variables, sus hipótesis)
    y no está cuantificada. Un hecho cuantificado sin hipótesis («∀ x, x² ≥ 0»)
    o una constante («Firme») sí valen."""
    propios = {v.nombre for v in f.variables} | {h for h, _ in f.hipotesis}
    out = []
    for c_id, prop, fuente in f.citados:
        if str(c_id).startswith("enl_"):
            # LOS HECHOS DE ENLACE hablan de los objetos de la prueba a propósito: dicen lo
            # que el texto afirma de ELLOS (`revisor/enlace.py`); generalizarlos fabricaba
            # leyes falsas (28-11-2026). Lo de aquí es para los resultados que se citan
            continue
        # PIEZA A PIEZA (21-11-2026, la revisión adversarial): con «un ∀ en algún
        # sitio basta», `Completo Ω ∧ ∀ g ∈ Γ, …` no se marcaba, y su
        # primera pieza ya era el paso
        comunes = set()
        for parte in _piezas(prop or ""):
            if not _BINDER.match(parte):
                comunes |= set(re.findall(r"[^\W\d][\w'₀-₉]*", parte)) & propios
        if comunes:
            out.append((c_id, fuente or "citado",
                        "está escrito para los objetos de esta prueba (%s), no en general"
                        % ", ".join(sorted(comunes))))
    return out


_BINDER = re.compile(r"^\s*(?:∀|∃|Π|λ|fun\b)")


def _sin_parentesis(s: str) -> str:
    """`((P))` → `P`, solo si los paréntesis de fuera se cierran al final."""
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        prof = 0
        for k, ch in enumerate(s):
            prof += {"(": 1, ")": -1}.get(ch, 0)
            if prof == 0 and k < len(s) - 1:
                return s                    # «(a) ∧ (b)»: los de fuera no son un par
        s = s[1:-1].strip()
    return s


def _piezas(prop: str) -> list:
    """Las piezas de una conjunción de primer nivel. Lo que va detrás de un
    cuantificador es de su alcance: `A ∧ ∀ x, B ∧ C` da «A» y «∀ x, B ∧ C». Entre paréntesis
    acaba ahí: `(∀ x, A) ∧ B` son dos, y salía una (19-12-2026)."""
    s = _sin_parentesis(prop)
    if _BINDER.match(s):
        return [s]
    piezas, prof, actual = [], 0, ""
    for ch in s:
        prof += {"(": 1, "[": 1, "{": 1, "⟨": 1, ")": -1, "]": -1, "}": -1, "⟩": -1}.get(ch, 0)
        if ch == "∧" and prof == 0:
            piezas.append(actual)
            actual = ""
            continue
        actual += ch
    piezas.append(actual)
    out = []
    for k, p in enumerate(piezas):
        if _BINDER.match(p):
            out.append(" ∧ ".join(q.strip() for q in piezas[k:]))
            break
        p = _sin_parentesis(p)
        if p:
            out.append(p)
    return out


def _a_nivel_cero(s: str, sep: str) -> list:
    """`s` partida por `sep` fuera de todo paréntesis."""
    out, prof, ini = [], 0, 0
    for i, ch in enumerate(s):
        prof += {"(": 1, "[": 1, "{": 1, "⟨": 1, ")": -1, "]": -1, "}": -1, "⟩": -1}.get(ch, 0)
        if ch == sep and prof == 0:
            out.append(s[ini:i])
            ini = i + 1
    return out + [s[ini:]]


def lo_que_afirma(prop: str) -> str:
    """Lo que queda al quitar de delante los «para todo» y las hipótesis:
    `∀ t, 0 < t → ∃ d, d ≤ c` afirma `∃ d, d ≤ c`."""
    s = _sin_parentesis(" ".join((prop or "").split()))
    while True:
        sep = "," if s.startswith("∀") else "→"
        delante, *detras = _a_nivel_cero(s, sep)
        # «¬ ∃ x, P → Q»: ese «→» es del ligador, no de lo que el paso supone
        if not detras or (sep == "→" and any(
                _a_nivel_cero(delante, b)[1:] for b in ("∀", "∃", "λ"))):
            return s
        s = _sin_parentesis(sep.join(detras))


def forma_vacia(prop: str) -> bool:
    """¿Tiene `prop` la forma de lo que es cierto sin decir nada? Quitado lo de delante,
    `True`, `A = A` o un «existe». LA FORMA SOLA NO BASTA —`∃ k, n = 2 * k` dice mucho—: que
    Lean lo cierre sin usar nada y por pura lógica lo mira quien pregunta
    (`dependencias.anotar`). 19-12-2026: «a_n está acotada por una constante», escrito
    `∃ C : ℝ, |a n| ≤ C`, vale para cualquier número, y salía «✅ Se sigue»."""
    s = lo_que_afirma(prop)
    if s == "True" or s.startswith("∃"):
        return True
    piezas = _a_nivel_cero(s, "∧")
    if len(piezas) > 1:
        return all(forma_vacia(p) for p in piezas)
    lados = re.split(r"\s=\s", s)
    return len(lados) == 2 and lados[0].split() == lados[1].split()


def partes_vacias(prop: str) -> list:
    """Las partes de lo que afirma `prop` (unidas por ∧) que son ciertas sin decir nada:
    `A = A` o `True`. El «existe», no: una parte `∃ k, n = 2 * k` dice mucho. Solo con dos
    partes o más: un paso entero vacío lo mira `forma_vacia`, con lo que Lean usó.
    20-12-2026: un paso de una revisión quedó en Lean como `… ∧ φ = φ`; lo que el texto
    decía en esa parte se perdió al pasarlo, y la tabla no lo decía."""
    piezas = _a_nivel_cero(lo_que_afirma(prop), "∧")
    if len(piezas) < 2:
        return []
    out = []
    for p in piezas:
        s = _sin_parentesis(" ".join(p.split()))
        lados = re.split(r"\s=\s", s)
        if s == "True" or (len(lados) == 2 and lados[0].split() == lados[1].split()):
            out.append(s)
    return out


def ligadas(cabeza: str) -> list:
    """Lo que ligan `∀ (j : ℕ) (z : Celda)`, `∃ δ > 0` o `∀ n ∈ S`: [(nombre, tipo o "")]."""
    s = cabeza.strip().lstrip("∀∃").strip()
    grupos, prof, ini = ([] if s.startswith("(") else [s]), 0, 0
    for i, ch in enumerate(s if not grupos else ""):
        if ch == "(":
            ini = i + 1 if prof == 0 else ini
            prof += 1
        elif ch == ")":
            prof -= 1
            if prof == 0:
                grupos.append(s[ini:i])
    out = []
    for g in grupos:
        m = re.match(r"([^:<>≤≥∈⊆≠]+)(?::(.*))?$", g, re.S) \
            or re.match(r"([^:<>≤≥∈⊆≠]+)()", g)
        if m:
            out += [(n, " ".join((m.group(2) or "").split())) for n in m.group(1).split()]
    return out


_CON_LIGADOR = re.compile(r"[∀∃λ]|\bfun\b")


def _ecuaciones(prop: str, todas=()) -> Optional[list]:
    """[(un lado, el otro, lo ligado delante)] si `prop` es una o varias ecuaciones (o «si y
    solo si»), o None. Por la estructura, no por el texto: en Lean `↔` liga menos que `→`, este
    menos que `∧`, y este menos que `=`; `{n | f n = 0}` no parte la suya."""
    s, todas = _sin_parentesis(" ".join((prop or "").split())), set(todas)
    while s.startswith("∀"):
        cabeza, *detras = _a_nivel_cero(s, ",")
        todas |= {n for n, _t in ligadas(cabeza)}
        s = _sin_parentesis(",".join(detras))
    for signo in "↔→":
        a, *b = _a_nivel_cero(s, signo)
        if b and not _CON_LIGADOR.search(a):
            b = signo.join(b)
            return [(a, b, todas)] if signo == "↔" else _ecuaciones(b, todas)
    piezas = _piezas(s)
    if len(piezas) > 1:
        out = [_ecuaciones(p, todas) for p in piezas]
        return None if None in out else [x for xs in out for x in xs]
    a, *b = _a_nivel_cero(re.sub(r"(?<=\s)=(?=\s)", "\ue000", s), "\ue000")
    return [(a, " = ".join(b), todas)] if b and not _CON_LIGADOR.search(a) else None


def da_nombre(prop: str) -> bool:
    """¿`∃ L, L = n!`, `∃ g, ∀ x, g x = …` o `∃ S, ∀ x, x ∈ S ↔ …`? Solo dan nombre a algo: no
    afirman nada que haya que comprobar. `∃ C, |x| ≤ C` no: dice algo de C. Ni `∃ c, c = 2 ∧ c =
    3`: cada objeto, definido una vez y con lo ya definido (19-12-2026).

    Es lo que se ve en el texto. En una revisión lo decide Lean (`decidir.dar_nombre`): para él
    `∃ k : ℕ, x = k`, con x real, no es dar nombre."""
    s, faltan = lo_que_afirma(prop), set()
    while s.startswith("∃") and not s.startswith("∃!"):
        cabeza, *detras = _a_nivel_cero(s, ",")
        faltan |= {n for n, _t in ligadas(cabeza)}
        s = _sin_parentesis(",".join(detras))
    ecuaciones = _ecuaciones(s) if faltan else None
    if not ecuaciones:
        return False

    def define(a, b, todas) -> str:
        """El objeto que define `a = b`: `f x y = …`, con x e y cualesquiera."""
        quien, *args = (_sin_parentesis(re.sub(r"^(\S+) ∈ (\S+)$", r"\2 \1", a.strip()))
                        .split() or [""])
        return quien if (quien in faltan and len(set(args)) == len(args) and set(args) <= todas
                         and not any(menciona(b, n) for n in faltan)) else ""
    while ecuaciones:
        for e in ecuaciones:
            quien = define(*e) or define(e[1], e[0], e[2])
            if quien:
                break
        else:
            return False
        faltan.discard(quien)
        ecuaciones.remove(e)
    return not faltan


def cuantos_existen(prop: str) -> int:
    """Cuántos objetos pide `∃ (g : ℝ → ℝ) (c : ℝ), …` si además da la ecuación de alguno (lo
    que aprovecha `decidir.con_su_definicion`); 0 si no pide ninguno o no da ninguna."""
    s, n = _sin_parentesis(" ".join((prop or "").split())), 0
    while s.startswith("∃") and not s.startswith("∃!"):
        cabeza, *detras = _a_nivel_cero(s, ",")
        n += len(ligadas(cabeza))
        s = _sin_parentesis(",".join(detras))
    return n if re.search(r"\s[=↔]\s", s) else 0


def existe(pf: "PasoFormal") -> str:
    """Lo que dice un paso que introduce objetos: `∃ (k : ℤ), n = 2 * k`."""
    ligado = " ".join("(%s : %s)" % (v.nombre, v.tipo) for v in pf.nuevas)
    return "∃ %s, %s" % (ligado, pf.prop) if ligado else (pf.prop or "")


def toma_por_dado(lect: Lectura, f: "Formal", id_: str) -> bool:
    """¿El paso `id_` es una definición que dice algo más que dar nombre? «Sea r con m = 2r» dice
    que m es par. Las que traen objetos las juzga Lean (`decidir._decidir_define`); esto es para
    las que hablan de lo ya declarado (`∀ P, Espectral P → Extensible P`), que Lean toma como
    dadas, y para las revisiones de antes del 19-12-2026."""
    p, pf = _por_id(lect).get(id_), f.pasos.get(id_)
    prop = " ".join((pf.prop or "").split()) if pf else ""
    if p is None or p.clase != "define" or prop in ("", "True"):
        return False
    if pf.nuevas:
        return not da_nombre(existe(pf))
    # `M = max a b` con M entre las variables y sin que nada de antes la nombre: da nombre
    antes = [h for _i, h in f.hipotesis] + [f.conclusion or ""]
    for k, otro in f.pasos.items():
        if k == id_:
            break
        antes.append(otro.prop or "")
    return not any(da_nombre("∃ %s, %s" % (v.nombre, prop))
                   for v in list(f.variables) + list(f.abstractos)
                   if menciona(prop, v.nombre) and not any(menciona(x, v.nombre) for x in antes))


def es_estructura(nombre) -> bool:
    """¿Es una estructura que supuso el sistema (`decidir._suponer_instancia`), y no una noción
    que Mathlib no tiene? Las dos van en `Formal.abstractos`."""
    return str(nombre or "").startswith("inst_nle_")


def avisos_de_citas(f: "Formal") -> list:
    return ["El resultado citado «%s» (%s) %s: así la cita ya dice lo que el paso tiene "
            "que deducir y Lean no comprueba nada al usarla. La prueba no puede salir "
            "«bien hecha» con esta formalización." % c for c in citas_que_no_valen(f)]


#: lo que INTRODUCE una letra en el texto de la persona: «para algún entero k»,
#: «existe un k», «sea k», «for some k»… (hasta cuatro palabras entre medias)
_INTRODUCE = (r"(?:para\s+alg[uú]n[ao]?s?|para\s+(?:un\s+|una\s+)?ciert[oa]s?|existen?|"
              r"hay\s+(?:un|una|unos|unas)|sean?|tom(?:emos|amos)|elij(?:amos|o)|"
              r"escoj(?:amos|o)|for\s+some|there\s+(?:is|are|exists?)|let|pick|choose|take)"
              r"(?:\s+\S+){0,4}?\s+\$?%s(?![\w'₀-₉])")


#: …y la letra seguida de su tipo: «con k entero», «k ∈ ℤ», «donde k es un entero»,
#: «k is an integer». Sin esto, «b = 2k + 1 con k entero» contaba una sola vez la k
#: y la regla del mismo objeto refutaba un paso que la persona introdujo bien
_INTRODUCE_DETRAS = (r"(?<![^\W\d_])\$?%s\$?\s*(?:∈\s*[ℤℕℝℚℂ]|(?:\s+(?:es|is))?\s+"
                     r"(?:un[ao]?\s+|an?\s+)?(?:enter|natural|real|racional|complej|"
                     r"integer|rational|complex)\w*)")


def _veces_que_se_introduce(texto: str, nombre: str) -> int:
    """Cuántas veces el texto INTRODUCE la letra (posiciones distintas de la letra:
    «para algún entero k ∈ ℤ» cuenta una vez). Contar de más solo hace que la regla
    del mismo objeto actúe menos: el error seguro es no actuar."""
    n, texto = re.escape(nombre), texto or ""
    pos = {m.end() - len(nombre) for m in re.finditer(_INTRODUCE % n, texto, re.IGNORECASE)}
    for m in re.finditer(_INTRODUCE_DETRAS % n, texto, re.IGNORECASE):
        pos.add(m.start() + m.group(0).find(nombre))
    return len(pos)


def _nombra_en_texto(texto: str, nombre: str) -> bool:
    """¿El texto (de matemáticas) nombra la letra? «2k» sí la nombra (coeficiente
    delante); «ok», «k₁» o «k2» no."""
    return bool(re.search(r"(?<![^\W\d_])%s(?![\w'₀-₉])" % re.escape(nombre), texto or ""))


def _mismos_objetos(f: "Formal", lect: Lectura, texto: str) -> None:
    """LO QUE YA EXISTÍA NO SE INTRODUCE OTRA VEZ (21-11-2026, Haiku de punta a
    punta). En «como a es impar, a = 2k + 1 para algún entero k. Como b es impar,
    b = 2k + 1», Haiku puso `k` en "nuevas" de los dos pasos: un `k` nuevo tapaba al
    primero, el segundo salía «trivial» y el error clásico —el mismo k para los dos—
    se perdía en la formalización. Un «obtiene» cuyas letras ya existían habla de
    ESOS objetos, si (1) el paso nombra la letra y (2) la persona introduce esa letra
    a lo sumo una vez en su texto: si escribió dos veces «para algún k», son dos k
    (descuidado, pero no es un error), y no se toca."""
    base_ = {v.nombre for v in list(f.variables) + list(f.abstractos)}
    for p in lect.pasos:
        pf = f.pasos.get(p.id)
        if p.clase != "obtiene" or not pf or not pf.nuevas:
            continue
        ya = set(base_)
        for q in en_su_ambito(lect.pasos, p.id):
            qf = f.pasos.get(q.id)
            if q.clase in ("obtiene", "sea", "define") and qf:
                ya |= {v.nombre for v in qf.nuevas}
        dicho = " ".join((p.afirma or "", p.cita or ""))
        mismos = [v.nombre for v in pf.nuevas if v.nombre in ya
                  and _nombra_en_texto(dicho, v.nombre)
                  and _veces_que_se_introduce(texto, v.nombre) <= 1]
        if not mismos:
            continue
        pf.nuevas = [v for v in pf.nuevas if v.nombre not in mismos]
        aviso = ("El paso %s vuelve a introducir %s, que ya existía%s: se lee como %s "
                 "(si era otro, hacía falta otra letra o decir «para algún»)."
                 % (p.id, ", ".join("«%s»" % n for n in mismos),
                    "n" if len(mismos) > 1 else "",
                    "los mismos" if len(mismos) > 1 else "el mismo"))
        if aviso not in f.avisos:
            f.avisos.append(aviso)


def normalizar_objetos(f: "Formal", lect: Lectura, texto: str = "") -> "Formal":
    """Los pasos que introducen objetos sin declararlos en "nuevas" y con la
    proposición en forma `∃ x : T, P`: el objeto es x y su propiedad P. Se
    llama al leer la respuesta y al repetir una revisión grabada. Con el TEXTO de
    la persona, además, lo que vuelve a introducir una letra que ya existía
    (`_mismos_objetos`)."""
    # UN «AFIRMA» QUE INTRODUCE OBJETOS ES UN «OBTIENE» (28-11-2026, la Proposición 3.2
    # desde la app): la lectura dejó «para un punto base x0, H0 = sup h(x0) < ∞» como
    # «afirma», la formalización declaró H0 en "nuevas", y como solo los «sea», «obtiene» y
    # «define» introducen objetos, H0 no existía para nadie: siete pasos y la conclusión
    # se quedaron sin escribir en Lean. Se lee como lo que es: existe H0 con esa propiedad
    for p in lect.pasos:
        pf = f.pasos.get(p.id)
        if p.clase == "afirma" and pf and pf.nuevas and (pf.prop or "").strip():
            p.clase = "obtiene"
            aviso = aviso_de_introduce(p.id, [v.nombre for v in pf.nuevas])
            if aviso not in f.avisos:
                f.avisos.append(aviso)
    clases = {p.id: p.clase for p in lect.pasos}
    for pid, pf in f.pasos.items():
        if clases.get(pid) not in ("obtiene", "sea", "define"):
            continue
        nuevas, cuerpo = objetos_del_existencial(pf.prop)
        if not nuevas:
            # Y SIN TIPO (28-11-2026, la app con Haiku, «n impar ⇒ n² impar»): «k» en
            # "nuevas" y `∃ k, n = 2 * k + 1`. El ∃ ligaba OTRA k, la declarada quedaba
            # libre, y n = 1, k = −2 salía como contraejemplo CERTIFICADO de un paso que
            # sí se sigue. Si el ∃ sin tipos liga justo los objetos declarados, se quita
            ligados, cuerpo = _existencial_sin_tipos(pf.prop)
            if ligados and pf.nuevas and ligados == [v.nombre for v in pf.nuevas]:
                pf.prop = cuerpo
            continue
        if not pf.nuevas:
            pf.nuevas, pf.prop = nuevas, cuerpo
        elif [(v.nombre, " ".join(v.tipo.split())) for v in nuevas] == \
                [(v.nombre, " ".join((v.tipo or "").split())) for v in pf.nuevas]:
            # LOS DOS A LA VEZ (21-11-2026, Haiku de punta a punta): «k» en "nuevas" Y
            # `∃ k : ℤ, n = 2 * k` en la proposición. Sin quitar el ∃, `k` se declaraba
            # dos veces y lo de detrás tenía delante `∃ k, …`, nunca `n = 2 * k`
            pf.prop = cuerpo
    if texto:
        _mismos_objetos(f, lect, texto)
    return f


def _patron_de(nombre: str):
    """El nombre suelto: no dentro de otro (`PGL`, `GL₂`, `GL'`, `Matrix.GL`)."""
    return re.compile(r"(?<![\w'!?.«])%s(?![\w'!?»])" % re.escape(nombre))


def menciona(texto: str, nombre: str) -> bool:
    return bool(nombre) and bool(_patron_de(nombre).search(texto or ""))


#: un tipo con forma de clase sobre nombres (`AddCommGroup M`, `CommRing R`)
_FORMA_DE_CLASE = re.compile(r"^[A-Z][\w.]*(?:\s+(?:«[^»]+»|[^\s()«»→]+))+$")


def en_orden(pares: list, instancias_tarde: bool = False) -> list:
    """[(Variable, rol)] con cada una DETRÁS de las que nombra su tipo; si nada lo
    impide, en el orden del modelo (y un ciclo, tal cual).

    POR QUÉ (20-11-2026): en el Teorema A, Haiku declaró los tipos `G` y `PV` como
    variables y los predicados sobre ellos (`Set PV → Prop`) como nociones
    abstractas, que la base ponía delante: con `autoImplicit false`, el primer
    predicado ya no tipaba («Unknown identifier `PV`»)."""
    restantes, hechos, out = list(pares), set(), []
    nombres = {v.nombre for v, _ in pares}
    while restantes:
        listos = [k for k, (v, _r) in enumerate(restantes)
                  if {n for n in nombres if n != v.nombre and menciona(v.tipo, n)} <= hechos]
        if not listos:                      # un ciclo: lo que queda, tal cual
            out += restantes
            break
        # una instancia supuesta (`inst_nle_…`, decidir.reparar_cabecera) va en
        # cuanto se puede: lo que use su tipo no la NOMBRA, pero la necesita delante.
        # Con `instancias_tarde`, las de la persona con forma de clase van antes
        # (`AddCommGroup M` antes que la supuesta `Module R M`, que la necesita)
        supuestas = [k for k in listos if restantes[k][0].nombre.startswith("inst_nle_")]
        if instancias_tarde:
            suyas = [k for k in listos if k not in supuestas
                     and _FORMA_DE_CLASE.match(restantes[k][0].tipo or "")]
            k = (suyas or supuestas or listos)[0]
        else:
            k = (supuestas or listos)[0]
        out.append(restantes.pop(k))
        hechos.add(out[-1][0].nombre)
    return out


def escapar_nombre(f: "Formal", nombre: str) -> int:
    """`renombrar(f, nombre, «nombre»)`, para un nombre que es palabra reservada.

    POR QUÉ (20-11-2026): en el Teorema A, Haiku llamó `GL` a un tipo de la prueba
    (el codominio de la representación adjunta), y en Mathlib `GL` es notación del
    grupo lineal general: la base común no tipaba («unexpected token 'GL'; expected
    '_' or identifier») y los 16 pasos salieron sin mirar. En Lean 4, `«…»` es
    siempre un nombre. Dentro de otro nombre (`PGL`, `GL₂`, `GL'`, `Matrix.GL`) no se
    toca."""
    return renombrar(f, nombre, "«%s»" % nombre)


def renombrar(f: "Formal", nombre: str, nuevo: str) -> int:
    """Cambia el nombre SUELTO `nombre` por `nuevo` en toda la formalización
    (variables, nociones abstractas, hipótesis, conclusión, pasos con sus objetos
    y citas); dice cuántas veces. Dentro de otro nombre no se toca, ni detrás de
    un punto: `MeasureTheory.IsProbabilityMeasure` no se vuelve a cualificar."""
    patron = _patron_de(nombre)
    cuenta = [0]

    def sub(s):
        if not s:
            return s
        t, n = patron.subn(lambda _m: nuevo, s)         # literal: sin \1 ni \g<…>
        cuenta[0] += n
        return t

    for v in list(f.variables) + list(f.abstractos):
        v.nombre, v.tipo = sub(v.nombre), sub(v.tipo)
    f.hipotesis = [(i, sub(p)) for i, p in f.hipotesis]
    f.conclusion = sub(f.conclusion)
    for p in f.pasos.values():
        p.prop = sub(p.prop)
        for v in p.nuevas:
            v.nombre, v.tipo = sub(v.nombre), sub(v.tipo)
    f.citados = [(i, sub(p), fu) for i, p, fu in f.citados]
    return cuenta[0]


#: las CLASES de un solo argumento que «sea X un …» nombra: con ellas, `X : Clase` es
#: `X : Type*` con esa estructura. Una ESTRUCTURA con parámetros (`SimpleGraph`,
#: `Polynomial`, `Measure`, `Module R`) no: `G : SimpleGraph` no es «un tipo con un grafo»
#: (la revisión adversarial, 29-11-2026)
CLASES_DE_UN_TIPO = frozenset({
    "Group", "AddGroup", "CommGroup", "AddCommGroup", "Monoid", "AddMonoid", "CommMonoid",
    "AddCommMonoid", "Semigroup", "Semiring", "CommSemiring", "Ring", "CommRing", "Field",
    "DivisionRing", "LinearOrder", "PartialOrder", "Preorder", "Lattice", "Fintype",
    "TopologicalSpace", "MetricSpace", "PseudoMetricSpace", "EMetricSpace", "UniformSpace",
    "MeasurableSpace", "NormedAddCommGroup", "NormedField", "NormedRing", "CompleteSpace",
    "T2Space", "CompactSpace", "LinearOrderedField", "OrderedRing"})


def clase_como_tipo(f: "Formal", clase: str) -> bool:
    """Una variable declarada con una CLASE como tipo (`G : Group`, `X :
    TopologicalSpace`) pasa a ser un tipo con esa estructura: `G : Type*` y, justo
    detrás, `inst_G : Group G`. Es lo que dice el texto («sea G un grupo»): no añade nada.
    Solo con las clases de un argumento (`CLASES_DE_UN_TIPO`).

    POR QUÉ (29-11-2026, el banco de generalidad): en Artin 2.2.9 Haiku escribió `G :
    Group`; Lean respondió «type expected» y la variable, sus elementos `a` y `b`, el
    subgrupo `H` y todas las hipótesis se quedaron fuera de la base: 0 de 5 pasos."""
    if clase.rsplit(".", 1)[-1] not in CLASES_DE_UN_TIPO:
        return False
    hecho, nuevas = False, []
    for v in f.variables:
        nuevas.append(v)
        if " ".join((v.tipo or "").split()) == clase:
            v.tipo = "Type*"
            nuevas.append(Variable("inst_%s" % re.sub(r"\W", "_", v.nombre),
                                   "%s %s" % (clase, v.nombre)))
            f.avisos.append("%s se declaró con la clase %s como si fuera un tipo: en Lean, "
                            "%s es un tipo con la estructura %s." % (v.nombre, clase,
                                                                     v.nombre, clase))
            hecho = True
    f.variables = nuevas
    return hecho


def ids_que_se_formalizan(lect: Lectura) -> list:
    out = []
    for p in lect.pasos:
        out.append(p.id)
        out += ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]
    return out


#: LO QUE LA PRUEBA CITA DEL PROPIO DOCUMENTO (29-11-2026): el enunciado tal como lo
#: escribe el documento, para que la cita no se formalice como la necesita la prueba (así
#: se escondía el hueco de cita del paper modelo). `pruebas_del_documento.enunciados_citados`
_CITADOS_DEL_DOCUMENTO = """

Resultados DEL PROPIO DOCUMENTO que esta prueba cita por su nombre. Escríbelos en "citados" TAL COMO LOS ENUNCIA EL DOCUMENTO, con todas sus hipótesis, aunque la prueba los use de otra forma o les falte alguna de ellas, y con su nombre en "fuente":
{lista}"""


def prompt_de_formalizar(lect: Lectura, citables=()) -> str:
    p = PROMPT_FORMALIZAR.format(lectura=lectura_para_el_prompt(lect))
    if citables:
        p += _CITADOS_DEL_DOCUMENTO.format(lista="\n".join(
            "- %s: %s" % (t, " ".join(str(e).split())) for t, e in citables))
    return p


async def formalizar(nucleo, lect: Lectura, citables=()) -> Formal:
    """Una llamada al modelo, sin historial y con el gasto medido. `citables`: [(título,
    enunciado)] de los resultados del propio documento que la prueba cita."""
    from nucleo.llm.contador import gasto_de_la_consulta
    if not getattr(nucleo, "_initialized", True):
        await nucleo.initialize()
    p = prompt_de_formalizar(lect, citables)
    with gasto_de_la_consulta() as gasto:
        try:
            from nucleo.revisor.lectura import pedir_json
            f = await pedir_json(nucleo, p, SISTEMA_FORMALIZAR,
                                 lambda c: leer_respuesta(c, lect))
        except Exception as e:                                  # noqa: BLE001
            f = Formal(error="No se pudo formalizar: %s" % e)
    f.gasto = gasto.a_dict()
    if getattr(f, "corte_superado", False):
        f.gasto["corte_de_red"] = True
    if citables and not f.error:
        # lo que se hizo, no lo que se quería: que el modelo lo copiara no lo comprueba nadie
        # (la revisión adversarial, 29-11-2026)
        uno = len(citables) == 1
        f.avisos.append("La prueba cita del propio documento %s: al modelo se le %s tal "
                        "como %s el documento. Compara en la tabla que %s lo mismo."
                        % (", ".join(t for t, _e in citables),
                           "dio su enunciado" if uno else "dieron sus enunciados",
                           "lo escribe" if uno else "los escribe",
                           "la cita dice" if uno else "las citas dicen"))
    return f


# ═══════════════════════════════════════════════════════════════════════════
# EL MONTAJE
# ═══════════════════════════════════════════════════════════════════════════
def lean_id(id_: str, prefijo: str = "paso_") -> str:
    return prefijo + re.sub(r"\W", "_", id_)


@dataclass
class Binder:
    nombre: str
    tipo: str
    #: var · hip · objeto · prop_objeto · supuesto · citado · razon
    rol: str
    ref: str = ""


@dataclass
class Declaracion:
    #: el id del paso (o «pegamento»); `nombre` es el de Lean
    id: str
    nombre: str
    binders: list
    prop: str
    #: «citado», «maximo» o «citado+<id>»
    contexto: str = "citado"

    def firma(self) -> str:
        bs = " ".join("(%s : %s)" % (b.nombre, b.tipo) for b in self.binders)
        return "theorem %s %s : %s" % (self.nombre, bs, self.prop) if bs else \
            "theorem %s : %s" % (self.nombre, self.prop)

    def texto(self, tactica: str = "sorry") -> str:
        if tactica == "sorry":
            return "%s := by sorry" % self.firma()
        return "%s := by\n  %s" % (self.firma(), tactica.replace("\n", "\n  "))

    def variables(self) -> list:
        return [b for b in self.binders if b.rol in ("var", "objeto")]

    def proposiciones(self) -> list:
        return [b for b in self.binders if b.rol not in ("var", "objeto")]


def _por_id(lect: Lectura) -> dict:
    return {p.id: p for p in lect.pasos}


def _encierran(lect: Lectura, paso) -> list:
    """Los `supone` que encierran al paso, de fuera a dentro."""
    por_id, cadena, x, vistos = _por_id(lect), [], paso.dentro_de, set()
    while x and x in por_id and x not in vistos:
        vistos.add(x)
        cadena.insert(0, por_id[x])
        x = por_id[x].dentro_de
    return cadena


def lo_que_da_el_absurdo(pf: "PasoFormal") -> str:
    """Lo que concluye una reducción al absurdo ya cerrada: ¬ (lo supuesto).

    UNA SUPOSICIÓN QUE INTRODUCE OBJETOS (29-11-2026, el banco de generalidad: Rudin 1.2,
    «supongamos m² = 12n² con m y n sin factores comunes», salió con 14 de 15 pasos «no se
    pudo escribir en Lean»: los objetos de un «supone» no llegaban a los pasos de su bloque
    y fuera de él `¬ (m ^ 2 = 12 * n ^ 2)` hablaba de una `m` que no existe). Fuera del
    bloque, lo que da es que NO HAY tales objetos: `¬ ∃ (m : ℤ) (n : ℤ), …`."""
    if pf.nuevas:
        return "¬ (∃ %s, %s)" % (" ".join("(%s : %s)" % (v.nombre, v.tipo) for v in pf.nuevas),
                                 pf.prop)
    return "¬ (%s)" % pf.prop


def _afirmaciones_previas(lect: Lectura, paso) -> list:
    """Las afirmaciones (y los hechos de su porque) anteriores al paso y a su
    alcance, como ids formales, en orden."""
    out = []
    for p in en_su_ambito(lect.pasos, paso.id):
        if p.clase in ("afirma", "casos"):
            out += ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]
            out.append(p.id)
    return out


def _disyuntos(prop: str) -> int:
    """Cuántos disyuntos de primer nivel tiene `prop` (`A ∨ B ∨ C` → 3)."""
    n, prof = 1, 0
    for ch in _sin_parentesis(prop or ""):
        prof += {"(": 1, "[": 1, "{": 1, "⟨": 1, ")": -1, "]": -1, "}": -1, "⟩": -1}.get(ch, 0)
        n += ch == "∨" and prof == 0
    return n


def _ultima_afirmacion(lect: Lectura, caso_id: str) -> str:
    """El id de la última afirmación de primer nivel dentro del caso, o ""."""
    ultimos = [x for x in lect.pasos if x.dentro_de == caso_id and x.clase == "afirma"]
    return ultimos[-1].id if ultimos else ""


def _casos_del_reparto(pasos: list, k: int, delante: bool) -> list:
    """Los «supone caso» del reparto pasos[k], en su mismo nivel: los que le siguen
    o, con `delante`, los que tiene justo delante (en el orden en que aparecen)."""
    p, casos = pasos[k], []
    for q in (reversed(pasos[:k]) if delante else pasos[k + 1:]):
        if delante and q.id == p.dentro_de:
            break                           # el principio del bloque que lo encierra
        if q.dentro_de != p.dentro_de:
            continue                        # lo de dentro de un caso
        if q.clase == "supone" and q.subclase == "caso":
            casos.append(q)
        else:
            break                           # el primer paso del mismo nivel cierra el reparto
    return casos[::-1] if delante else casos


def resultados_de_casos(lect: Lectura, f: "Formal") -> dict:
    """{id del «casos»: (Q, [ids de los casos], [último paso de cada caso, o ""])}
    de los repartos BIEN FORMADOS: en el mismo nivel que el «casos», tantos
    «supone caso» como disyuntos tiene. Entonces, cerrado el reparto, Q vale:
      · si todos los casos acaban en la MISMA proposición, Q es esa;
      · si no, y el reparto es de primer nivel, Q es la conclusión, y cada caso
        que no acaba en ella lleva un CIERRE («de lo que tiene el caso, Q») que
        decide Lean como un pegamento (`declaraciones_de_casos`); su último paso
        va entonces como "".

    POR QUÉ (21-11-2026, el banco de verdad): una prueba por casos nunca podía
    salir «bien hecha» —ni el paso de detrás («en ambos casos…») tenía delante lo
    que dan los casos, ni la composición los juntaba—. Que encajen lo comprueba
    Lean en la composición (`rcases`), no esta función.
    Y CON HAIKU (21-11-2026, de punta a punta): escribió el «casos» DETRÁS de sus
    casos, y el segundo caso acabó en «(−x)(−x) ≥ 0» y no en «x² ≥ 0». Las dos
    cosas dejaban el reparto «mal formado» y la prueba sin componer. Un «casos»
    sin casos detrás toma los que tiene justo delante, si no son de otro."""
    out, pasos = {}, lect.pasos
    repartos = [k for k, p in enumerate(pasos)
                if p.clase == "casos" and f.pasos.get(p.id) and f.pasos[p.id].prop]
    suyos = {}
    for k in repartos:                      # primero los que tienen los casos detrás
        casos = _casos_del_reparto(pasos, k, delante=False)
        if casos:
            suyos[pasos[k].id] = casos
    tomados = {q.id for cs in suyos.values() for q in cs}
    for k in repartos:
        casos = [] if pasos[k].id in suyos else _casos_del_reparto(pasos, k, delante=True)
        if casos and not ({q.id for q in casos} & tomados):
            suyos[pasos[k].id] = casos
            tomados |= {q.id for q in casos}
    for k in repartos:
        p = pasos[k]
        casos = suyos.get(p.id) or []
        if not casos or len(casos) != _disyuntos(f.pasos[p.id].prop):
            continue
        finales = []
        for q in casos:
            u = _ultima_afirmacion(lect, q.id)
            pf = f.pasos.get(u) if u else None
            finales.append((u, " ".join(pf.prop.split()) if pf and pf.prop else ""))
        comunes = {x for _u, x in finales}
        if len(comunes) == 1 and "" not in comunes:
            out[p.id] = (comunes.pop(), [q.id for q in casos], [u for u, _x in finales])
        elif not p.dentro_de and (f.conclusion or "").strip():
            q_ = " ".join(f.conclusion.split())
            out[p.id] = (q_, [q.id for q in casos], [u if x == q_ else "" for u, x in finales])
    return out


def supuestos_que_repiten_hipotesis(lect: Lectura, f: "Formal") -> list:
    """«SUPONGAMOS AHORA» LO QUE YA ES HIPÓTESIS (28-11-2026). En el Lema 3.3 del paper modelo
    («…y actúa con estabilizadores finitos. Si el cociente es compacto, el grupo es
    finitamente generado»), Haiku puso «el cociente es compacto» como la hipótesis h4 del
    enunciado, y la lectura leyó «Suppose now that the quotient is compact» como un caso
    suelto: sin un reparto que lo cerrara, nada de lo de dentro le llegaba a la
    conclusión y el pegamento no se podía decidir. Si un «supone» (que no es un absurdo,
    ni una inducción, ni un caso de un reparto) dice exactamente una hipótesis del
    enunciado, no abre nada: pasa a ser un paso que la repite, y lo de dentro sube a su
    nivel. Lo de dentro ya tenía delante esa hipótesis (va en la base): nadie ve nada
    nuevo. Cambia la lectura y devuelve [(id del paso, id de la hipótesis)]."""
    hip = {" ".join((p or "").split()): h for h, p in f.hipotesis}
    out = []
    for p in lect.pasos:
        if p.clase != "supone" or p.subclase in ("absurdo", "induccion"):
            continue
        pf = f.pasos.get(p.id)
        h = hip.get(" ".join((pf.prop if pf else "").split()))
        if not h:
            continue
        if any(q.clase == "casos" and q.dentro_de == p.dentro_de for q in lect.pasos):
            continue                        # un caso de un reparto: es un caso de verdad
        out.append((p.id, h))
        padre = p.dentro_de
        p.clase, p.subclase = "afirma", ""
        for q in lect.pasos:
            if q.dentro_de == p.id:
                q.dentro_de = padre
    return out


def declaraciones_de_casos(lect: Lectura, f: "Formal") -> list:
    """Los CIERRES de los casos que no acaban en lo que da su reparto: `Q` con lo
    que el caso tiene delante al acabar (su supuesto, sus pasos, los hechos de sus
    razones y lo de antes del reparto). Se deciden como un pegamento y, si no se
    deciden, el reparto no se compone. Nunca se refutan: Q la eligió el revisor."""
    out = []
    for _c, (q, casos, ultimos) in resultados_de_casos(lect, f).items():
        for caso, u in zip(casos, ultimos):
            if u:
                continue                    # acaba en Q: no hace falta cerrarlo
            fin = _ultima_afirmacion(lect, caso)
            if fin:
                bs, pf, rol, nombre = (contexto(lect, f, fin, "maximo"), f.pasos.get(fin),
                                       "citado", lean_id(fin, "c_"))
            else:                           # un caso sin afirmaciones: solo su supuesto
                fin = caso
                bs, pf, rol, nombre = (contexto(lect, f, caso, "maximo"), f.pasos.get(caso),
                                       "supuesto", lean_id(caso, "a_"))
            if pf and pf.prop and fin not in f.no_tipan:
                bs.append(Binder(nombre, pf.prop, rol, fin))
            out.append(Declaracion(id="cierre:" + caso, nombre=lean_id(caso, "cierre_"),
                                   binders=bs, prop=q, contexto="maximo"))
    return out


def es_contradiccion(prop: str) -> bool:
    return " ".join((prop or "").split()) in ("False", "⊥")


def declaraciones_de_absurdos(lect: Lectura, f: "Formal") -> list:
    """Las CONTRADICCIONES de las reducciones al absurdo que no acaban en `False`:
    `False` con lo que el bloque tiene delante al acabar. Haiku cerró «eso
    contradice que n² es impar» con `¬ (Even (n ^ 2) ∧ Odd (n ^ 2))`, y la
    composición necesita `False` (21-11-2026, Haiku de punta a punta)."""
    out = []
    for p in lect.pasos:
        if p.clase != "supone" or p.subclase != "absurdo":
            continue
        fin = _ultima_afirmacion(lect, p.id)
        pf = f.pasos.get(fin) if fin else None
        if not (pf and pf.prop) or es_contradiccion(pf.prop) or fin in f.no_tipan:
            continue                        # sin pasos, o ya acaba en `False`
        bs = contexto(lect, f, fin, "maximo")
        bs.append(Binder(lean_id(fin, "c_"), pf.prop, "citado", fin))
        out.append(Declaracion(id="contradiccion:" + p.id,
                               nombre=lean_id(p.id, "contradiccion_"), binders=bs,
                               prop="False", contexto="maximo"))
    return out


def induccion(lect: Lectura, f: "Formal") -> Optional[dict]:
    """La inducción BIEN FORMADA de la prueba, o None: un solo «supone induccion» de
    primer nivel cuya proposición es la conclusión, sobre la ÚNICA variable natural
    del enunciado, que ninguna hipótesis nombra (con hipótesis sobre n haría falta
    otra inducción). Devuelve {id, var, conclusion C(n), base C(0), paso C(n+1),
    antes: pasos de primer nivel anteriores, dentro: pasos del bloque}.

    POR QUÉ (21-11-2026, el banco de verdad): una prueba por inducción nunca podía
    salir «bien hecha»; que la base y el paso valgan lo decide Lean como un
    pegamento, y que encajen, la composición (`induction`)."""
    bloques = [p for p in lect.pasos
               if p.clase == "supone" and p.subclase == "induccion" and not p.dentro_de]
    naturales = [v.nombre for v in f.variables if (v.tipo or "").strip() in ("ℕ", "Nat")]
    if len(bloques) != 1 or len(naturales) != 1 or not f.conclusion:
        return None
    q, n = bloques[0], naturales[0]
    pf = f.pasos.get(q.id)
    if not (pf and " ".join(pf.prop.split()) == " ".join(f.conclusion.split())):
        return None
    if any(menciona(h, n) for _i, h in f.hipotesis):
        return None
    patron = _patron_de(n)
    indice = {p.id: k for k, p in enumerate(lect.pasos)}
    tipo = next(v.tipo for v in f.variables if v.nombre == n).strip()
    # LO QUE DA LA INDUCCIÓN ES UNIVERSAL (21-11-2026, Haiku de punta a punta): la
    # persona cierra con «vale para todo n» y Haiku lo escribió `∀ n : ℕ, C n`; con
    # solo `C n` (la del `n` del teorema) delante, eso no se podía deducir. De
    # `∀ n, C n` salen las dos formas (`solve_by_elim`, `simp_all`)
    return {"id": q.id, "var": n, "conclusion": f.conclusion,
            "universal": "∀ %s : %s, %s" % (n, tipo, f.conclusion),
            "base": patron.sub(lambda _m: "0", f.conclusion),
            "paso": patron.sub(lambda _m: "(%s + 1)" % n, f.conclusion),
            "antes": [p.id for p in lect.pasos if not p.dentro_de and indice[p.id] < indice[q.id]],
            "dentro": [p.id for p in lect.pasos if p.dentro_de == q.id]}


def declaraciones_de_induccion(lect: Lectura, f: "Formal", ind: dict) -> tuple:
    """(base, paso): `C(0)` con lo de primer nivel anterior al bloque delante, y
    `C(n+1)` con la hipótesis de inducción y lo del bloque."""
    antes, dentro = set(ind["antes"]), set(ind["dentro"])

    def lo_de(ids: set) -> list:
        bs = []
        for p in lect.pasos:
            pf = f.pasos.get(p.id)
            if p.id not in ids or not (pf and pf.prop) or p.id in f.no_tipan:
                continue
            if p.clase in ("sea", "obtiene", "define"):
                bs += [Binder(v.nombre, v.tipo, "objeto", p.id) for v in pf.nuevas]
                bs.append(Binder(lean_id(p.id, "o_"), pf.prop, "prop_objeto", p.id))
            elif p.clase in ("afirma", "casos"):
                bs.append(Binder(lean_id(p.id, "c_"), pf.prop, "citado", p.id))
        return bs

    base_ = Declaracion(id="induccion_base", nombre="induccion_base",
                        binders=base(f) + lo_de(antes), prop=ind["base"], contexto="maximo")
    hip = Binder(lean_id(ind["id"], "a_"), ind["conclusion"], "supuesto", ind["id"])
    paso = Declaracion(id="induccion_paso", nombre="induccion_paso",
                       binders=base(f) + [hip] + lo_de(dentro), prop=ind["paso"],
                       contexto="maximo")
    return base_, paso


def ref_de_casos(id_casos: str) -> str:
    """La referencia del resultado de un reparto: `p1:res` → `c_p1_res`, `s_p1_res`."""
    return "%s:res" % id_casos


def _objetos_previos(lect: Lectura, paso) -> list:
    return [p for p in en_su_ambito(lect.pasos, paso.id)
            if p.clase in ("sea", "obtiene", "define")]


def contexto(lect: Lectura, f: Formal, id_: str, modo: str = "citado",
             extra: tuple = ()) -> list:
    """Los binders del paso `id_` (o de un hecho «pX.rK»), en orden fijo:
    variables, hipótesis, objetos con su propiedad, supuestos, pasos."""
    padre_id, _, razon = id_.partition(".r")
    paso = _por_id(lect)[padre_id]
    bs = base(f)
    fuera = set(f.no_tipan)
    # los objetos de los pasos anteriores y los SUPUESTOS que encierran al paso, en el
    # orden de la prueba: un «supone» puede introducir objetos («supongamos que hay n con
    # 2n = 1», `lo_que_da_el_absurdo`) y un «obtiene» de dentro de su bloque hablar de
    # ellos («sea r con n = 2r»), así que los suyos van delante de los de su bloque
    indice = {p.id: k for k, p in enumerate(lect.pasos)}
    for o in sorted(_objetos_previos(lect, paso) + _encierran(lect, paso),
                    key=lambda p: indice.get(p.id, 0)):
        pf = f.pasos.get(o.id)
        if o.clase == "supone":
            if pf and pf.nuevas and o.id not in f.objetos_fuera:
                bs += [Binder(v.nombre, v.tipo, "objeto", o.id) for v in pf.nuevas]
            if pf and pf.prop and o.id not in fuera:
                bs.append(Binder(lean_id(o.id, "a_"), pf.prop, "supuesto", o.id))
            continue
        if not pf or o.id in f.objetos_fuera:
            continue
        bs += [Binder(v.nombre, v.tipo, "objeto", o.id) for v in pf.nuevas]
        if pf.prop and o.id not in fuera:
            bs.append(Binder(lean_id(o.id, "o_"), pf.prop, "prop_objeto", o.id))
    # LO QUE CONCLUYE UN ABSURDO YA CERRADO (21-11-2026, el banco de verdad): detrás
    # de «supongamos n par … contradicción», «luego n es impar» no tenía delante
    # ¬(n par) —el pegamento sí— y no se podía decidir. Dentro del bloque no: ahí
    # está el supuesto, y con su negación delante todo sería vacuo.
    encierran = {s.id for s in _encierran(lect, paso)}
    absurdos = [p.id for p in en_su_ambito(lect.pasos, paso.id)
                if p.clase == "supone" and p.subclase == "absurdo"
                and p.id not in encierran and p.id != paso.id]
    # lo que da un reparto en casos ya cerrado, igual que un absurdo: fuera de sus
    # casos y detrás de ellos (dentro de un caso no: sería circular)
    resultados = resultados_de_casos(lect, f)
    visibles = {p.id for p in en_su_ambito(lect.pasos, paso.id)}
    indice = {p.id: k for k, p in enumerate(lect.pasos)}
    repartos = [c for c, (_q, casos, _u) in resultados.items()
                if c in visibles and not (set(casos) & encierran) and paso.id not in casos
                and all(indice.get(q, 0) < indice.get(paso.id, 0) for q in casos)]
    previas = absurdos + _afirmaciones_previas(lect, paso)
    #: lo que dan los repartos y la inducción: referencia → proposición
    res_prop = {ref_de_casos(c): resultados[c][0] for c in repartos}
    for c in repartos:
        if c in previas:
            previas.insert(previas.index(c) + 1, ref_de_casos(c))
    ind = induccion(lect, f)
    if (ind and not paso.dentro_de and paso.id not in ind["dentro"]
            and indice.get(paso.id, -1) > indice.get(ind["id"], len(indice))):
        # detrás del bloque de inducción, lo que la inducción da: ∀ n, C(n)
        res_prop[ref_de_casos(ind["id"])] = ind["universal"]
        previas.append(ref_de_casos(ind["id"]))
    if modo == "maximo":
        # TODO lo que el paso podría usar, también los hechos de su propia razón:
        # así el máximo contiene al citado, y si con el máximo no cierra, con lo
        # citado tampoco (decidir.py lo aprovecha para no probar dos veces)
        citados = previas + ([] if razon else
                             ["%s.r%d" % (paso.id, i) for i in range(1, len(paso.hechos) + 1)])
    else:
        # citar un paso es usar lo que concluye, no los hechos de su razón: esos
        # solo entran en su propio contexto (y en el máximo de los de detrás).
        # Citar un reparto (o un paso de sus casos) es citar lo que da.
        usa = set(paso.usa)
        for c in repartos:
            _q, casos, ultimos = resultados[c]
            if usa & ({c} | set(casos) | set(ultimos)):
                usa.add(ref_de_casos(c))
        if ind and ref_de_casos(ind["id"]) in res_prop and \
                usa & ({ind["id"]} | set(ind["dentro"])):
            usa.add(ref_de_casos(ind["id"]))
        citados = [x for x in previas if x in usa]
        citados += [x for x in extra if x in previas and x not in citados]
        if not razon:
            # los hechos de su porque son parte de su razón
            citados += ["%s.r%d" % (paso.id, i) for i in range(1, len(paso.hechos) + 1)]
    for c in citados:
        if c in res_prop:                   # lo que da un reparto o la inducción
            bs.append(Binder(lean_id(c, "c_"), res_prop[c], "citado", c))
            continue
        pf = f.pasos.get(c)
        if pf and pf.prop and c not in fuera:
            if c in absurdos:               # lo que el bloque concluye: ¬ (supuesto)
                bs.append(Binder(lean_id(c, "c_"), lo_que_da_el_absurdo(pf), "citado", c))
                continue
            rol = "razon" if ".r" in c else "citado"
            bs.append(Binder(lean_id(c, "c_"), pf.prop, rol, c))
    return bs


def excluidos_delante(lect: Lectura, f: Formal, id_: str) -> list:
    """Lo que el paso `id_` (o el pegamento) tendría delante y se dejó fuera por
    no tipar. Con algo así fuera, un contraejemplo de lo que queda NO prueba que
    el paso no se siga: lo que falta podría descartarlo."""
    if f.fuera_de_la_base:
        return [x[1] for x in f.fuera_de_la_base]   # la base la tiene delante todo
    if f.hipotesis_fuera:
        return list(f.hipotesis_fuera)     # le faltan a todo lo de la prueba
    if f.sin_escribir:
        return list(f.sin_escribir)        # lo que el modelo no escribió, también
    if not (f.no_tipan or f.objetos_fuera):
        return []
    if id_ != "pegamento" and id_.partition(".r")[0] not in _por_id(lect):
        # la base y el paso de una inducción, el cierre de un caso: no son pasos de
        # la lectura (con ellos, `contexto` reventaba con KeyError). Lo prudente:
        # todo lo que quedó fuera podría hacerles falta
        return sorted(set(f.no_tipan) | set(f.objetos_fuera))

    def lo_de_delante():
        bs = (pegamento(lect, f).binders if id_ == "pegamento"
              else contexto(lect, f, id_, "maximo"))
        return {(b.ref, b.rol) for b in bs if b.ref}

    con = lo_de_delante()
    guardado = (f.no_tipan, f.objetos_fuera)
    f.no_tipan, f.objetos_fuera = [], []
    try:
        sin = lo_de_delante()
    finally:
        f.no_tipan, f.objetos_fuera = guardado
    return sorted({ref for ref, _rol in sin - con})


def ligadas_por_para_todo(prop: str) -> set:
    """Los nombres que liga un «para todo» de `prop`, esté donde esté:
    `∀ p : ℕ, …`, `∀ (x y : ℝ), …`, `∀ ε > 0, …`, `∀ x ∈ S, …`."""
    out = set()
    for m in re.finditer(r"∀\s*(.*?),", prop or ""):
        for trozo in re.split(r"[()\[\]{}⦃⦄]", m.group(1)):
            cabeza = re.split(r"[:∈∉<>≤≥≠⊆⊂]", trozo, maxsplit=1)[0]
            out |= set(re.findall(r"[^\W\d][\w'₀-₉]*", cabeza))
    return out


def religadas_en_el_pegamento(lect: Lectura, f: Formal) -> list:
    """Lo que el pegamento tiene delante y no le llega a la conclusión (27-11-2026).

    Con Haiku, «todo primo es impar» salió `∀ p : ℕ, Nat.Prime p → Odd p` y la
    prueba tomó «sea p primo»: el pegamento pedía el «para todo» a partir de lo
    que los pasos dicen de UN p, y un contraejemplo del enunciado (p = 2) se
    certificaba como «tus pasos no dan la conclusión» cuando la estructura estaba
    bien (lo falso era «2 no divide a p»). Igual que con lo excluido, con esto
    delante un contraejemplo no prueba que no se siga: son los nombres que la
    conclusión vuelve a ligar y, si es un «para todo», los objetos que la prueba
    toma con «sea» (con otro nombre no los ensombrece, pero tampoco les llega)."""
    conclusion = (f.conclusion or "").strip()
    if "∀" not in conclusion:
        return []
    delante = {b.nombre for b in pegamento(lect, f).binders if b.rol in ("var", "objeto")}
    out = sorted(ligadas_por_para_todo(conclusion) & delante)
    if conclusion.startswith("∀"):
        for p in lect.pasos:
            if p.clase == "sea" and not p.dentro_de and p.id in f.pasos:
                out += [v.nombre for v in f.pasos[p.id].nuevas if v.nombre not in out]
    return out


def religadas_en_el_enunciado(f: Formal) -> list:
    """Las variables del enunciado que su conclusión vuelve a ligar: lo que el
    enunciado supone de ellas no le llega, y un contraejemplo de la conclusión
    no lo es del enunciado (27-11-2026, como `religadas_en_el_pegamento`)."""
    return sorted(ligadas_por_para_todo(f.conclusion) & {v.nombre for v in f.variables})


def declaracion(lect: Lectura, f: Formal, id_: str, modo: str = "citado",
                extra: tuple = ()) -> Declaracion:
    pf = f.pasos[id_]
    sufijo = "" if modo == "citado" and not extra else (
        "_max" if modo == "maximo" else "_con_" + "_".join(re.sub(r"\W", "_", e) for e in extra))
    return Declaracion(id=id_, nombre=lean_id(id_) + sufijo,
                       binders=contexto(lect, f, id_, modo, extra), prop=pf.prop,
                       contexto=modo if not extra else "citado+" + "+".join(extra))


def pegamento(lect: Lectura, f: Formal) -> Declaracion:
    """La conclusión desde los pasos de primer nivel (y los resultados de sus
    bloques de absurdo y de sus repartos en casos): «¿se sigue la conclusión de
    lo que dijiste?»."""
    bs = base(f)
    resultados = resultados_de_casos(lect, f)
    for p in lect.pasos:
        if p.dentro_de:
            continue
        pf = f.pasos.get(p.id)
        if not pf or not pf.prop:
            continue
        # los objetos que introducen los pasos de primer nivel, con su
        # propiedad: sin ellos, un paso que habla de `k` no tipa aquí (caso A
        # del 20-11: el pegamento salía «no se pudo escribir en Lean»)
        if p.clase in ("sea", "obtiene", "define"):
            if p.id not in f.objetos_fuera:
                bs += [Binder(v.nombre, v.tipo, "objeto", p.id) for v in pf.nuevas]
            if p.id not in f.no_tipan:
                bs.append(Binder(lean_id(p.id, "o_"), pf.prop, "prop_objeto", p.id))
            continue
        if p.id in f.no_tipan:
            continue                        # no tipa: fuera, como en `contexto`
        if p.clase in ("afirma", "casos"):
            bs.append(Binder(lean_id(p.id, "c_"), pf.prop, "citado", p.id))
            if p.id in resultados:          # y lo que da el reparto, si está bien formado
                bs.append(Binder(lean_id(ref_de_casos(p.id), "c_"), resultados[p.id][0],
                                 "citado", ref_de_casos(p.id)))
        elif p.clase == "supone" and p.subclase == "absurdo":
            bs.append(Binder(lean_id(p.id, "c_"), lo_que_da_el_absurdo(pf), "citado", p.id))
        elif p.clase == "supone" and p.subclase == "induccion":
            ind = induccion(lect, f)
            if ind and ind["id"] == p.id:   # lo que da la inducción bien formada: ∀ n, C(n)
                bs.append(Binder(lean_id(ref_de_casos(p.id), "c_"), ind["universal"],
                                 "citado", ref_de_casos(p.id)))
    return Declaracion(id="pegamento", nombre="pegamento", binders=bs, prop=f.conclusion)


def base(f: Formal) -> list:
    """Lo que toda declaración lleva delante: las nociones abstractas, las
    variables y las hipótesis del enunciado, y los resultados citados. Como
    son ARGUMENTOS, no axiomas, lo que se certifica vale para cualquier cosa
    que cumpla lo citado, y no añade ningún axioma."""
    bs = [Binder(v.nombre, v.tipo, rol) for v, rol in en_orden(
        [(v, "abstracto") for v in f.abstractos] + [(v, "var") for v in f.variables],
        instancias_tarde=f.instancias_tarde)]
    bs += [Binder(h_id, prop, "hip", h_id) for h_id, prop in f.hipotesis]
    bs += [Binder(c_id, prop, "externo", c_id) for c_id, prop, _ in f.citados]
    return bs


def enunciado(f: Formal, nombre: str = "enunciado") -> Declaracion:
    bs = base(f)
    return Declaracion(id="enunciado", nombre=nombre, binders=bs, prop=f.conclusion)


# ═══════════════════════════════════════════════════════════════════════════
# LOS VALORES QUE LEAN DEFINE POR CONVENIO
# ═══════════════════════════════════════════════════════════════════════════
#: En Lean x/0 = 0, 0⁻¹ = 0, log 0 = 0, √(negativo) = 0, la resta en ℕ se trunca
#: y deriv, ∑' e ∫ valen 0 donde no existen. Un «contraejemplo» justo ahí no lo es
#: (el crítico de solidez; es la forma sistemática del caso Shakarchi 1.13b/c).
_DIVIDE = re.compile(r"/|⁻¹")
_RAIZ_LOG = re.compile(r"Real\.log|Real\.sqrt|√|Real\.logb")
_SIN_TESTIGO = re.compile(r"\bderiv\b|∑'|∫|tsum|integral")


#: un denominador, un `⁻¹`, un log o una raíz sobre algo que NO es una variable
#: suelta (o un número) puede anularse donde ninguna variable vale 0: `sin_cero`
#: no lo evita (21-11-2026: `(x² - 1)/(x - 1)` en x = 1 da 0/0 = 0)
_DENOMINADOR_SIMPLE = re.compile(r"/\s*(?:[^\W\d][\w'₀-₉]*|\d+(?:\.\d+)?)(?![\w'(₀-₉.])")
_INVERSO_SIMPLE = re.compile(r"(?:[^\W\d][\w'₀-₉]*|\d+)⁻¹")
_FUNCION_COMPLEJA = re.compile(r"(?:Real\.log|Real\.sqrt|Real\.logb|√)\s*\(")
#: la resta, con o sin espacios (`n-1`), y no la flecha ni un negativo suelto
_RESTA = re.compile(r"[\w)'₀-₉]\s*-(?![>-])\s*[\w(]")


def _division_compleja(texto: str) -> bool:
    divisiones = len(re.findall(r"/(?!/)", texto))
    inversos = texto.count("⁻¹")
    return (divisiones > len(_DENOMINADOR_SIMPLE.findall(texto))
            or inversos > len(_INVERSO_SIMPLE.findall(texto))
            or bool(_FUNCION_COMPLEJA.search(texto)))


def convenios(declaracion_: Declaracion) -> dict:
    """Qué evitar al buscar un contraejemplo de esta declaración.

    Los tipos se miran también DENTRO de la proposición (`∀ n : ℕ, …`, `(1 : ℕ)`)
    y no solo en sus variables: 21-11-2026, la revisión adversarial, `∀ n : ℕ,
    n - 1 + 1 = n` sin variables salía «falso» certificado con n = 0, que es la
    resta truncada de Lean y no un contraejemplo."""
    texto = " ".join([declaracion_.prop] + [b.tipo for b in declaracion_.binders])
    tipos = {b.tipo.strip() for b in declaracion_.variables()}
    naturales = bool(tipos & {"ℕ", "Nat"}) or bool(re.search(r":\s*(?:ℕ|Nat)\b", texto))
    enteros = naturales or bool(tipos & {"ℤ", "Int"}) or bool(
        re.search(r":\s*(?:ℤ|Int)\b", texto))
    return {
        "sin_cero": bool(_DIVIDE.search(texto)),
        "solo_positivos": bool(_RAIZ_LOG.search(texto)),
        # en ℕ y ℤ, `/` y `%` son la división entera; y la resta en ℕ se trunca
        "no_buscar": bool(_SIN_TESTIGO.search(texto))
                     or (enteros and bool(re.search(r"/|%", texto)))
                     or (naturales and bool(_RESTA.search(texto)))
                     or _division_compleja(texto),
    }


def aviso_de_introduce(pid: str, nombres: list) -> str:
    """Un «afirma» que introduce objetos se lee como «obtiene». Decía «se lee como «existe …
    con lo que dice»» y nada más (20-12-2026): lo que pierde quien lee es la definición."""
    cuales = ", ".join(nombres)
    return ("El paso %s introduce %s: en Lean queda «existe %s con lo que dice el paso». Si tu "
            "texto %s define, esa definición tiene que estar en lo que dice el paso; si no, lo que "
            "dependa de ella no puede salir." % (pid, cuales, cuales,
                                                 "lo" if len(nombres) == 1 else "los"))


def aviso_de_religadas(religa: list) -> str:
    """La conclusión vuelve a cuantificar una letra del enunciado. Decía «vuelve a ligar», que
    es jerga (20-12-2026)."""
    uno = len(religa) == 1
    return ("La conclusión vuelve a cuantificar «%s» («para todo…»), y el enunciado ya tenía %s: "
            "dentro de la conclusión %s, y lo que el enunciado supone de %s no %s llega. Por eso no "
            "se buscan contraejemplos del enunciado."
            % (", ".join(religa), "esa letra" if uno else "esas letras",
               "es otra" if uno else "son otras", "la suya" if uno else "las suyas",
               "le" if uno else "les"))
