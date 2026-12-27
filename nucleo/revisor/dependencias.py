# -*- coding: utf-8 -*-
"""De qué depende cada paso, y quién puso eso de lo que depende (19-12-2026).

POR QUÉ
-------
El usuario: «Al parecer Metamatemático todavía no distingue suficientemente entre
verificar una demostración y verificar una demostración bajo hipótesis introducidas por
su propio proceso de traducción». Tenía razón. Al pasar la prueba a Lean, el sistema
escribe hechos que el texto usa o da por sabidos («hecho del texto», «hecho estándar», los
`enl_` de la pasada de enlace). Entran como ARGUMENTOS de cada declaración, así que la
auditoría de axiomas sale limpia, y un paso que se apoya en uno salía «✅ Se sigue» igual
que uno que sale de lo que escribió la persona.

QUÉ HACE
--------
Lean dice qué hipótesis usa la prueba de cada paso (`nucleo/lean/hipotesis_usadas.py`);
este módulo dice QUIÉN puso cada una y lo sigue por los pasos: si p5 usa p3 y p3 se
apoya en un hecho del sistema, p5 también. Con eso, cada paso que se sigue es

  limpio          nada de lo que puso el sistema
  si_vale         depende de algo que puso el sistema: se sigue SI eso vale
  no_comprobado   SOLO usa lo que puso el sistema, y por pura lógica: el paso es ese
                  hecho (o sale de él sin más). Lean no comprobó nada del texto. O
                  (20-12-2026) el hecho dice ya el paso para sus mismos objetos, con lo de
                  delante como premisas: Lean solo comprobó que eso encaja (`lo_afirma`)
  vacio           lo que quedó escrito en Lean es cierto por sí solo (`∃ C, … ≤ C`): Lean
                  lo cierra sin usar nada y por pura lógica. Lo que decía el paso se perdió
                  al pasarlo. 5 pasos de los 577 que había certificados el 19-12-2026
  mas_debil       lo escrito en Lean dice MENOS que el texto: el texto niega que C dependa de n
                  y en Lean C se elige después de n (`cuantificadores.py`). Lean comprobó eso
                  otro
  no_se_sabe      no se pudo leer (una revisión de antes del 19-12-2026, o la orden de
                  Lean falló) y el sistema puso hechos delante

Es el ÚNICO sitio que lo decide y que le pone rótulo: la página, el PDF, el resumen del
documento y la explicabilidad preguntan aquí. `Decision.estado` no cambia: sigue diciendo
CÓMO cerró Lean el paso.

LO QUE NO DICE
--------------
«Se sigue si vale X» es cierto, pero no dice que X haga falta: es lo que usa ESTA prueba.
Por eso, antes de certificar, lo que cerró se vuelve a intentar con lo del sistema BORRADO
(`decidir.sin_lo_del_sistema`), y si cierra se guarda esa prueba. Lo que queda es lo que las
tácticas de Lean no supieron cerrar sin X, que tampoco es una demostración de que haga falta.
"""
from __future__ import annotations

import re
from typing import Optional

# ── quién puso una hipótesis ────────────────────────────────────────────────
HECHO = "hecho"            # un hecho que escribió el sistema (`enlace.es_hecho`)
DE_MAS = "de_mas"          # una hipótesis que la formalización trae y la lectura no
CITA = "cita"              # un resultado que la prueba cita
AUTOR = "autor"            # una hipótesis del enunciado
DOCUMENTO = "documento"    # un supuesto general que la lectura tomó del documento
PASO = "paso"              # otro paso, un hecho de su razón, la propiedad de un objeto
SUPUESTO = "supuesto"      # lo que abre un caso, un absurdo o una inducción
#: lo que puso el sistema al traducir, y nadie ha comprobado
DEL_SISTEMA = (HECHO, DE_MAS)

# ── lo que se puede decir de un paso que se sigue ───────────────────────────
LIMPIO = "limpio"
SI_VALE = "si_vale"
NO_COMPROBADO = "no_comprobado"
VACIO = "vacio"
MAS_DEBIL = "mas_debil"
NO_SE_SABE = "no_se_sabe"
#: lo que Lean cerró sin comprobar lo que dice el paso
SIN_COMPROBAR = (NO_COMPROBADO, VACIO, MAS_DEBIL)

#: los módulos de donde salen los teoremas de PURA LÓGICA (repartir conjunciones, aplicar
#: una implicación). Ojo: los de `ring`, `norm_num` y `linarith` viven en
#: `Mathlib.Tactic.*`, y esos sí son un cálculo que Lean comprobó
_LOGICA = ("Init.Core", "Init.Prelude", "Init.Classical", "Init.PropLemmas",
           "Init.SimpLemmas", "Init.ByCases", "Mathlib.Logic.Basic")
#: `Init.Prelude` y `Init.Core` traen también teoremas de números (`Nat.le_trans`)
_NO_ES_LOGICA = ("Nat.", "Int.", "Fin.", "UInt", "BitVec.", "Bool.")
#: `decide` es un CÁLCULO, y su teorema vive en `Init.Prelude`: con él, `∃ k < 10, k * k = 49`
#: salía «quedó vacío» (19-12-2026, la revisión adversarial; comprobado en Lean)
_ES_UN_CALCULO = ("of_decide_eq_true", "of_decide_eq_false", "decide_eq_true", "decide_eq_false")
#: lo que tampoco es un cálculo: la reflexividad y `a ≥ b` por `b ≤ a`
_TAMBIEN_LOGICA = ("le_refl", "le_rfl", "ge_iff_le", "gt_iff_lt", "ge_of_eq", "le_of_eq")
#: sin la lectura de constantes, las tácticas que solo hacen lógica
_TACTICAS_LOGICAS = ("assumption", "rfl", "trivial", "tauto", "solve_by_elim", "casesm")


def _la_de_la_lectura(h_id: str, lect) -> Optional[object]:
    """La hipótesis de la lectura a la que corresponde `h_id`: la del mismo id, o la que está
    partida en varias (h1 en h1 y h1b, o en h1_1 y h1_2). Ni `h10` sale de `h1`, ni
    `h1_supuesto`: ese nombre es nuevo, y lo puso el sistema."""
    ids = {h.id: h for h in (lect.hipotesis if lect is not None else [])}
    if h_id in ids:
        return ids[h_id]
    for i in sorted(ids, key=len, reverse=True):
        if h_id.startswith(i) and re.fullmatch(r"_?[a-z']|_\d", h_id[len(i):]):
            return ids[i]
    return None


def _la_puso_el_sistema(h) -> bool:
    """¿La hipótesis `h` de la lectura no es de quien escribió? No está (None), o el modelo dice
    que sale del documento con una frase que no está allí."""
    return h is None or bool(h.del_contexto and h.en_el_documento is False)


def hipotesis_de_mas(lect, f) -> list:
    """[(id, proposición)] de las hipótesis de la formalización que puso el sistema."""
    return [(h_id, prop) for h_id, prop in f.hipotesis
            if _la_puso_el_sistema(_la_de_la_lectura(h_id, lect))]


def _que_faltan(lect, ids) -> list:
    estan = {h.id for h in (_la_de_la_lectura(i, lect) for i in ids) if h is not None}
    return [h.id for h in (lect.hipotesis if lect is not None else []) if h.id not in estan]


def hipotesis_que_faltan(lect, f) -> list:
    """Los ids de las hipótesis de la lectura que la formalización no trae, ni partidas."""
    return _que_faltan(lect, [h_id for h_id, _p in f.hipotesis])


def origen(b: dict, fuentes: dict, lect) -> tuple:
    """(quién puso la hipótesis del binder `b`, de dónde): la fuente de lo citado, o el
    paso. ("", "") si no es una proposición."""
    from nucleo.revisor.enlace import es_hecho
    rol, nombre = b.get("rol"), b.get("nombre") or ""
    if rol == "externo":
        fuente = " ".join(str(fuentes.get(nombre) or "").split())
        return (HECHO if es_hecho(nombre, fuente) else CITA), fuente
    if rol == "hip":
        h = _la_de_la_lectura(nombre, lect)
        return (DE_MAS if _la_puso_el_sistema(h) else DOCUMENTO if h.del_contexto
                else AUTOR), ""
    if rol in ("citado", "razon", "prop_objeto"):
        return PASO, b.get("ref") or ""
    if rol == "supuesto":
        return SUPUESTO, b.get("ref") or ""
    return "", ""


def lo_del_sistema(binders, f, lect) -> list:
    """Los nombres de las hipótesis que puso el sistema entre las ligaduras de una
    declaración (dicts o `Binder`)."""
    fuentes = {c[0]: (c[2] if len(c) > 2 else "") for c in f.citados}
    bs = [b if isinstance(b, dict) else vars(b) for b in binders or []]
    return [b["nombre"] for b in bs if origen(b, fuentes, lect)[0] in DEL_SISTEMA]


def _usadas(decl: dict, teoremas: dict, fuentes: dict, lect) -> Optional[list]:
    """[[nombre, quién, de dónde]] de lo que usa la prueba de una declaración, o None si
    Lean no lo leyó. Por el SITIO: lo que una táctica introduce de la propia proposición va
    detrás de los argumentos y puede llamarse igual que una hipótesis.

    Lean solo da PROPOSICIONES: una que venga entre los objetos o las nociones (`ley : ∀ x, …`,
    una estructura supuesta como `Finite D`) es una hipótesis colada. La puso el sistema, y
    salía «sin nada que pusiera el sistema» (19-12-2026, la revisión adversarial). Salvo que a
    la lectura le falte alguna: entonces puede ser esa, escrita junto a sus objetos."""
    t = teoremas.get(decl.get("nombre"))
    if t is None or t.get("sorry"):
        return None
    bs, out = decl.get("binders") or [], []
    for sitio, nombre in t.get("usadas") or []:
        if sitio >= len(bs):
            continue
        b = bs[sitio]
        if str(nombre).strip("«»") != b["nombre"]:
            return None                     # no es la declaración que se montó: no se cree
        quien, de = origen(b, fuentes, lect)
        if not quien and b.get("rol") == "objeto" and b.get("ref"):
            quien, de = PASO, b["ref"]          # la propiedad de un objeto, escrita con él
        elif not quien:
            quien = AUTOR if b.get("rol") == "var" and _que_faltan(
                lect, [x["nombre"] for x in bs if x.get("rol") == "hip"]) else DE_MAS
        out.append([b["nombre"], quien, de])
    return out


def _pruebas_de(lect, f):
    """La función referencia → ids de las decisiones que prueban lo que dice. Casi siempre
    es el propio paso; lo que da un reparto en casos, un absurdo o una inducción lo prueban
    otros, los mismos que usa `decidir.composicion` para montar la prueba."""
    from nucleo.revisor.formal import (es_contradiccion, induccion, ref_de_casos,
                                       resultados_de_casos)
    mapa = {}
    for c, (_q, casos, ultimos) in resultados_de_casos(lect, f).items():
        mapa[ref_de_casos(c)] = [c] + [u or "cierre:%s" % k for k, u in zip(casos, ultimos)]
    ind = induccion(lect, f)
    if ind:
        mapa[ref_de_casos(ind["id"])] = ["induccion_base", "induccion_paso"]
    for p in lect.pasos:
        if p.clase == "supone" and p.subclase == "absurdo":
            dentro = [q for q in lect.pasos if q.dentro_de == p.id and q.clase == "afirma"]
            if dentro:
                fin = f.pasos.get(dentro[-1].id)
                mapa[p.id] = ([dentro[-1].id] if fin and es_contradiccion(fin.prop)
                              else ["contradiccion:%s" % p.id])
    return lambda ref: mapa.get(ref, [ref])


def solo_logica(nombre: str, constantes: Optional[dict], tactica: str = "") -> bool:
    """¿La prueba de `nombre` usa solo teoremas de pura lógica? Se lo dice Lean: las
    constantes de la prueba y el módulo de cada una. Lo auxiliar que deja una táctica en el
    fichero (`paso_p1._simp_1`) se mira por dentro. Sin esa lectura, por la táctica."""
    from nucleo.revisor.decidir import tactica_de
    c, tactica = constantes or {}, tactica_de(tactica)[0]
    declaraciones = c.get("declaraciones") or {}
    if not c.get("completa") or nombre not in declaraciones:
        return (tactica or "").lstrip().startswith(_TACTICAS_LOGICAS) \
            and "aesop" not in (tactica or "")
    lemas, modulos = c.get("lemas") or {}, c.get("modulos") or {}
    vistos, pendientes = set(), [nombre]
    while pendientes:
        n = pendientes.pop()
        if n in vistos:
            continue
        vistos.add(n)
        for k in declaraciones[n].get("prueba") or []:
            if k in declaraciones:
                pendientes.append(k)
            elif k in lemas and k not in _TAMBIEN_LOGICA \
                    and (modulos.get(k) not in _LOGICA or k in _ES_UN_CALCULO
                         or k.startswith(_NO_ES_LOGICA)):
                return False
    return True


# ── EL HECHO QUE YA DICE EL PASO (20-12-2026) ───────────────────────────────
#: Un hecho que el sistema escribió para LOS MISMOS objetos del paso, con lo de delante como
#: premisas («EsProducto Y S → P (Y ^ n) = n * w Y»), es el paso dicho otra vez: Lean solo
#: comprueba que lo de delante encaja en él. Salía «🟡 Se sigue si vale F4 (certificado)»: 69 de
#: los 275 «si vale» de 101 revisiones de tres artículos de áreas distintas. Un paso que es un
#: caso de una ley general (`∀ m, Even m → 2 < m → …` aplicada a n) sigue siendo «se sigue si
#: vale»: es lo que hace `formal.citas_que_no_valen` con lo que cita la persona (una cita
#: escrita para los objetos de la prueba no vale; una general aplicada a ellos, sí)
_ABRE, _CIERRA = "([{⟨⦃", ")]}⟩⦄"
_LIGA = ("∃", "fun ", "λ", "∑", "∏", "⋃", "⋂", "⨆", "⨅")
_ID = re.compile(r"[^\W\d][\w'₀-₉]*")


def _normal(s) -> str:
    """Sin espacios de más, y «∀ (n : ℕ), P» como «∀ n : ℕ, P»."""
    return re.sub(r"∀ \(([^()]*)\),", r"∀ \1,", " ".join(str(s or "").split()))


def _a_nivel_cero(s: str, que: str, desde: int = 0) -> Optional[int]:
    """Dónde está el primer `que` fuera de todo paréntesis, desde `desde`; None si no está."""
    prof = 0
    for i in range(desde, len(s)):
        if s[i] in _ABRE:
            prof += 1
        elif s[i] in _CIERRA:
            prof -= 1
        elif prof == 0 and s.startswith(que, i):
            return i
    return None


def _sin_parentesis(s: str) -> str:
    """`s` sin los paréntesis que lo envuelven entero."""
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        prof, i = 0, 0
        for i, c in enumerate(s):
            prof += (c in _ABRE) - (c in _CIERRA)
            if prof == 0:
                break
        if i != len(s) - 1:
            return s
        s = s[1:-1].strip()
    return s


def _ligadas(binder: str) -> list:
    """Los nombres que liga «∀ <binder>,»: los de antes de «:», «∈» o una relación, en cada
    grupo entre paréntesis si los hay («(x y : T) {z}», «x ∈ S», «ε > 0»)."""
    b, grupos = binder.strip(), []
    if b[:1] in _ABRE:
        prof, ini = 0, 0
        for i, c in enumerate(b):
            if c in _ABRE:
                ini = i + 1 if prof == 0 else ini
                prof += 1
            elif c in _CIERRA:
                prof -= 1
                if prof == 0:
                    grupos.append(b[ini:i])
    else:
        grupos = [b]
    return [n for g in grupos for n in _ID.findall(re.split(r":|∈|∉|⊆|⊂|<|≤|>|≥|≠", g, 1)[0])]


def _forma(s) -> str:
    """Para comparar: sin espacios de más y sin los paréntesis que lo envuelven."""
    return _normal(_sin_parentesis(_normal(s)))


def premisas(prop) -> list:
    """Las premisas de delante de `prop` («A → B → C» da A y B), quitados sus ∀ si lo que
    ligan no sale en ellas, en la forma con que se comparan."""
    out, s, ligadas = [], _normal(prop), []
    while s:
        t = _sin_parentesis(s)
        if t.startswith("∀"):
            i = _a_nivel_cero(t, ",", 1)
            if i is None:
                break
            ligadas += _ligadas(t[1:i])
            s = _normal(t[i + 1:])
            continue
        if t.startswith(_LIGA):
            break
        j = _a_nivel_cero(t, "→")
        if j is None:
            break
        p = _forma(t[:j])
        if not any(_nombra(p, v) for v in ligadas):
            out.append(p)
        s = _normal(t[j + 1:])
    return out


def dice_ya(hecho, paso) -> bool:
    """¿El hecho dice ya `paso` para sus mismos objetos (`lo_que_dice_de_los_suyos`)?"""
    p = _forma(paso)
    return bool(p) and p in lo_que_dice_de_los_suyos(hecho)


def _nombra(s: str, nombre: str) -> bool:
    return re.search(r"(?<![\w'.])%s(?![\w'₀-₉])" % re.escape(nombre), s) is not None


def _partes_y(s: str) -> list:
    """Las partes de una conjunción: «A ∧ B ∧ C» da A, «B ∧ C», B y C. Nada si empieza por un
    ligador, o si a nivel cero hay un →, un ↔ o un ∨, que atan menos que ∧."""
    s = _sin_parentesis(s)
    if s.startswith(("∀",) + _LIGA) or any(_a_nivel_cero(s, x) is not None
                                          for x in ("→", "↔", "∨")):
        return []
    i = _a_nivel_cero(s, "∧")
    if i is None:
        return []
    der = _normal(_sin_parentesis(s[i + 1:]))
    return [_normal(_sin_parentesis(s[:i])), der] + _partes_y(der)


def lo_que_dice_de_los_suyos(prop) -> set:
    """Lo que un hecho afirma de SUS objetos por pura lógica: él mismo, lo que queda al
    quitarle una a una sus premisas (o sus ∀, si lo que ligan no sale en lo que queda), y las
    partes de cada cosa de esas separadas por ∧. Lo que nombra una variable de un ∀ que se
    quitó es un caso de una ley general: no está."""
    out, s, ligadas = set(), _normal(prop), []
    while s:
        if not any(_nombra(s, v) for v in ligadas):
            out.add(_forma(s))
            out.update(p for p in _partes_y(s) if not any(_nombra(p, v) for v in ligadas))
        t = _sin_parentesis(s)
        if t.startswith("∀"):
            i = _a_nivel_cero(t, ",", 1)
            if i is None:
                break
            ligadas += _ligadas(t[1:i])
            t = t[i + 1:]
        elif t.startswith(_LIGA):
            break
        else:
            j = _a_nivel_cero(t, "→")
            if j is None:
                break
            t = t[j + 1:]
        t = _normal(t)
        if not t or t == s:
            break
        s = t
    return out


NOTA_VACIO = ("Lo que quedó escrito en Lean es cierto por sí solo, diga lo que diga tu prueba "
              "(Lean lo cierra sin usar nada de lo que tiene delante): lo que afirma tu paso se "
              "perdió al pasarlo. Compara tu frase con lo de Lean; no es un fallo tuyo.")
NOTA_CONCLUSION_VACIA = ("La conclusión, tal como quedó escrita en Lean, es cierta por sí sola: lo "
                         "que dice tu enunciado se perdió al pasarlo. No es un fallo tuyo.")
NOTA_NOMBRE = ("En Lean solo quedó que existe algo con ese valor, que es darle nombre: si tu paso "
               "dice algo más de ello, eso no está comprobado.")


def _lo_que_quedo_vacio(valen: dict, lect, constantes: Optional[dict], pruebas) -> set:
    """LA TRADUCCIÓN VACÍA (19-12-2026): los pasos que Lean cerró sin usar nada, por pura lógica
    y con la forma de lo que no dice nada. Lo contrario de depender del sistema, y salía como lo
    mejor: «no usa nada que pusiera el sistema».

    Lo que solo se apoya en un paso vacío está igual de vacío (la conclusión, casi siempre):
    se repite hasta que no cambia nada. `pruebas`: las de `_pruebas_de`.

    Un «obtiene» o un «sea» que solo da nombre («sea L = n!», `formal.da_nombre`) pasa a
    «introduce un objeto», que es lo que es. `∃ C, |x| ≤ C` no: dice algo de C, y vacío se
    queda (19-12-2026: así se colaba en una prueba «bien hecha»). Un reparto en casos («x = 0 o
    x ≠ 0») no entra: cierto por pura lógica es justo lo que tiene que ser."""
    from nucleo.revisor.formal import da_nombre, forma_vacia
    clases = {p.id: p.clase for p in (lect.pasos if lect is not None else [])}
    quedan = [k for k, d in valen.items()
              if d.usa is not None and d.estado != "depende_de_falso" and clases.get(k) != "casos"
              and forma_vacia(d.declaracion.get("prop") or "")
              and solo_logica(d.declaracion["nombre"], constantes, d.tactica)]
    vacios, nombres, antes = set(), set(), None
    while antes != len(quedan):
        antes = len(quedan)
        for k in list(quedan):
            d = valen[k]
            if not all(quien == PASO and set(pruebas(de)) <= vacios | nombres
                       for _n, quien, de in d.usa):
                continue
            quedan.remove(k)
            if clases.get(k) in ("obtiene", "sea") and da_nombre(d.declaracion.get("prop")):
                nombres.add(k)
                d.estado, d.nota = "objeto", NOTA_NOMBRE
            else:
                vacios.add(k)
                d.nota = NOTA_CONCLUSION_VACIA if k == "pegamento" else NOTA_VACIO
    return vacios


def dados(decisiones: dict, lect, f) -> set:
    """Las definiciones que dicen algo más que dar nombre y que nadie juzgó: Lean las toma como
    dadas (`formal.toma_por_dado`)."""
    from nucleo.revisor.formal import toma_por_dado
    ds = {k: d if isinstance(d, dict) else vars(d) for k, d in (decisiones or {}).items()}
    return {k for k, d in ds.items() if d.get("estado") == "objeto" and not d.get("declaracion")
            and lect is not None and toma_por_dado(lect, f, k)}


def donde_falla(decisiones: dict, enunciado: str, sin_juzgar=()) -> list:
    """DÓNDE ESTÁ EL FALLO (19-12-2026): los pasos entre los que tiene que estar, si Lean refutó
    el enunciado y nadie lo ha señalado ya. «Para todo entero n, n² es par: sea k con n = 2k…»
    decía «Lean no decidió p1» y, aparte, «el enunciado es falso».

    Es una deducción, no una sospecha. De lo que supone el enunciado, de lo que se cita y de lo
    que Lean no confirmó sale la conclusión, porque lo demás está certificado. En el
    contraejemplo vale lo que se supone y lo que se cita (van de hipótesis en lo que Lean
    refutó) y la conclusión no: falla algo de lo no confirmado. `sin_juzgar`: las definiciones
    que se toman como dadas (`dados`)."""
    from nucleo.revisor.documento import SE_SIGUEN, _orden
    ds = {k: d if isinstance(d, dict) else vars(d) for k, d in (decisiones or {}).items()}
    if enunciado != "falso" or any(d.get("estado") == "no_se_sigue" and d.get("certificado")
                                   for d in ds.values()):
        return []
    valen = {k for k, d in ds.items() if d.get("certificado") and d.get("estado") in SE_SIGUEN}
    if "pegamento" in valen and all(ds[k].get("usa") is not None for k in valen):
        return sorted(ds["pegamento"].get("sin_confirmar") or [], key=_orden)
    return sorted({k for k, d in ds.items() if k not in valen
                   and d.get("estado") not in ("supuesto", "objeto")} | set(sin_juzgar),
                  key=_orden)


def anotar(decisiones: dict, lect, f, hipotesis: Optional[dict] = None,
           constantes: Optional[dict] = None) -> None:
    """Rellena `usa`, `del_sistema` y `depende` de cada decisión que se sigue y está
    certificada. `hipotesis` y `constantes`: lo que leyó Lean (`LeanResult`); sin ellas, lo
    que se puede decir por lo que cada declaración tiene delante."""
    from nucleo.revisor.documento import SE_SIGUEN
    from nucleo.revisor.formal import menciona
    fuentes = {c[0]: (c[2] if len(c) > 2 else "") for c in f.citados}
    h = hipotesis or {}
    teoremas = (h.get("teoremas") or {}) if h.get("completa") else {}
    valen = {}
    for k, d in decisiones.items():
        d.usa, d.del_sistema, d.depende, d.sin_confirmar = None, {}, "", []
        d.lo_afirma = []
        if d.certificado and d.declaracion and d.estado in SE_SIGUEN + ("depende_de_falso",):
            d.usa = _usadas(d.declaracion, teoremas, fuentes, lect)
            valen[k] = d
    if not valen:
        return
    pruebas = _pruebas_de(lect, f)
    vacios = _lo_que_quedo_vacio(valen, lect, constantes, pruebas)

    def delante(d) -> list:
        """Lo que usa; si no se leyó, todo lo que tiene delante (nunca menos)."""
        if d.usa is not None:
            return d.usa
        out = []
        for b in d.declaracion.get("binders") or []:
            quien, de = origen(b, fuentes, lect)
            if quien:
                out.append([b["nombre"], quien, de])
        return out

    memo: dict = {}

    def cierre(k: str, camino: tuple = (), objetos: bool = False) -> dict:
        """{lo que puso el sistema: (seguro, paso por el que llega)}. «Seguro» si cada
        paso del camino se leyó. Con `objetos` (la conclusión), también lo que sostiene la
        EXISTENCIA de los objetos que se nombran: el «sea k» de un «obtiene»."""
        if (k, objetos) in memo:
            return memo[(k, objetos)]
        d = valen.get(k)
        if d is None or k in camino:
            return {}
        out: dict = {}
        leida = d.usa is not None
        suyas = delante(d)
        refs = []
        for nombre, quien, de in suyas:
            if quien in DEL_SISTEMA:
                out[nombre] = (leida, "")
            elif quien == PASO:
                refs.append(de)
        if objetos:
            tipos = {b["nombre"]: b.get("tipo") or "" for b in d.declaracion["binders"]}
            dicho = " ".join([d.declaracion.get("prop") or ""]
                             + [tipos.get(n, "") for n, _q, _d in suyas])
            refs += [b["ref"] for b in d.declaracion["binders"]
                     if b.get("rol") == "objeto" and b.get("ref")
                     and menciona(dicho, b["nombre"])]
        for ref in refs:
            for p in pruebas(ref):
                for nombre, (seguro, _por) in cierre(p, camino + (k,), objetos).items():
                    if nombre not in out or (leida and seguro and not out[nombre][0]):
                        out[nombre] = (leida and seguro, ref)
        memo[(k, objetos)] = out
        return out

    def solo_del_sistema(k: str, camino: tuple = ()) -> bool:
        """¿Todo lo que usa lo puso el sistema, o es un paso que a su vez es solo eso?"""
        d = valen.get(k)
        if k in vacios:
            return True                         # no aporta nada: es como si no estuviera
        if d is None or not d.usa or k in camino:
            return False
        for _nombre, quien, de in d.usa:
            if quien in DEL_SISTEMA:
                continue
            if quien != PASO or not all(solo_del_sistema(p, camino + (k,))
                                        for p in pruebas(de)):
                return False
        return solo_logica(d.declaracion["nombre"], constantes, d.tactica)

    props = {c[0]: (c[1] if len(c) > 1 else "") for c in f.citados}
    for h_id, prop in f.hipotesis:
        props.setdefault(h_id, prop)

    def lo_afirma(k: str, c: dict) -> list:
        """Lo que puso el sistema y dice YA el paso `k` para sus mismos objetos, si Lean lo
        cerró por pura lógica (`lo_que_dice_de_los_suyos`). `c`: su `cierre`, porque le puede
        llegar por otro paso («la conclusión» que solo repite un paso que es el hecho)."""
        d = valen[k]
        p = d.declaracion.get("prop")
        if not p or not d.usa or d.estado not in SE_SIGUEN \
                or not solo_logica(d.declaracion["nombre"], constantes, d.tactica):
            return []
        return [n for n, (seguro, _por) in c.items() if seguro and dice_ya(props.get(n), p)]

    apoyos: dict = {}
    sin_juzgar = dados(decisiones, lect, f)

    def sin_confirmar(k: str) -> set:
        """Los pasos que Lean no confirmó y de los que sale `k`, por sí mismo o por otros."""
        if k not in apoyos:
            apoyos[k] = set()                   # (y corta un círculo, si lo hubiera)
            for _n, quien, de in valen[k].usa or []:
                for p in pruebas(de) if quien == PASO else ():
                    if p in valen:
                        apoyos[k] |= sin_confirmar(p)
                    elif p in sin_juzgar or p in decisiones and \
                            decisiones[p].estado not in ("supuesto", "objeto"):
                        apoyos[k].add(p)
        return apoyos[k]

    from nucleo.revisor.cuantificadores import las_que_niega
    niega = las_que_niega(lect, f) if lect is not None else {}
    for k, d in valen.items():
        d.sin_confirmar = sorted(sin_confirmar(k))
        c = cierre(k, objetos=(k == "pegamento"))
        d.del_sistema = {n: por for n, (_s, por) in c.items()}
        if d.estado == "objeto":
            d.depende = ""
        elif k in vacios:
            d.depende = VACIO
        elif c and solo_del_sistema(k):
            d.depende = NO_COMPROBADO
        elif c and lo_afirma(k, c):
            # el hecho ya dice el paso, con lo de delante como premisas (20-12-2026)
            d.depende, d.lo_afirma = NO_COMPROBADO, lo_afirma(k, c)
        elif ("conclusión" if k == "pegamento" else k) in niega and d.estado in SE_SIGUEN:
            d.depende = MAS_DEBIL
        elif not c:
            d.depende = LIMPIO
        elif any(s for s, _por in c.values()) or d.estado == "se_sigue_con_enlace":
            # la pasada de enlace solo mira lo que sin sus hechos no se seguía
            d.depende = SI_VALE
        else:
            d.depende = NO_SE_SABE


def del_enunciado(decisiones: dict, cert: dict, lect, f, hipotesis: Optional[dict] = None,
                  constantes: Optional[dict] = None) -> tuple:
    """(lo que puso el sistema y de lo que depende el enunciado que Lean demostró, ¿está
    comprobado?). Lean lo demuestra por los pasos de la persona, por una prueba directa, o
    por las dos: cuenta la que menos pide. Comprobado es False si cada una es solo un hecho
    del sistema (Lean tomó la conclusión como hipótesis) o si la conclusión quedó vacía, o
    diciendo menos que la tuya, al pasarla a Lean: entonces lo primero viene sin nada."""
    from dataclasses import asdict
    from nucleo.revisor.cuantificadores import las_que_niega
    from nucleo.revisor.enlace import es_hecho
    from nucleo.revisor.formal import enunciado, forma_vacia
    todo = [c[0] for c in f.citados if es_hecho(c[0], c[2] if len(c) > 2 else "")] \
        + [h for h, _p in hipotesis_de_mas(lect, f)]
    caminos = []                                    # [(lo que pide, ¿comprueba algo?)]
    if cert.get("composicion_certificada"):
        pg = decisiones.get("pegamento")
        # si un hecho ya dice la conclusión (`lo_afirma`), se nombra ese y no todo lo de detrás
        caminos.append((list(getattr(pg, "lo_afirma", None) or pg.del_sistema),
                        pg.depende not in SIN_COMPROBAR)
                       if pg is not None and pg.depende else (todo, True))
    if cert.get("enunciado_directo_certificado"):
        h = hipotesis or {}
        decl = {"nombre": "enunciado_directo",
                "binders": [asdict(b) for b in enunciado(f).binders]}
        usa = _usadas(decl, (h.get("teoremas") or {}) if h.get("completa") else {},
                      {c[0]: (c[2] if len(c) > 2 else "") for c in f.citados}, lect)
        if usa is None:
            caminos.append((todo, True))
        else:
            suyos = [n for n, quien, _d in usa if quien in DEL_SISTEMA]
            nada = len(suyos) == len(usa) and (suyos or forma_vacia(f.conclusion))
            solo = solo_logica("enunciado_directo", constantes)
            # LA MISMA REGLA QUE EN LOS PASOS (B1, 20-12-2026): un hecho del sistema que dice ya
            # la conclusión para sus mismos objetos, con las hipótesis como premisas, no deja
            # nada comprobado aunque la prueba directa use también una hipótesis tuya. El
            # banco lo cazó: «Even n → Even (n ^ 2)» escrito para el mismo n daba «verdadero si
            # vale F1» de «n² es par», y F1 es el enunciado (V12)
            props = {c[0]: (c[1] if len(c) > 1 else "") for c in f.citados}
            afirman = [n for n in suyos if dice_ya(props.get(n), f.conclusion)]
            caminos.append((afirman, False) if afirman and solo else
                           (suyos, not (nada and solo)))
    if not caminos:
        return [], True
    if lect is not None and "conclusión" in las_que_niega(lect, f):
        return [], False
    buenos = [ids for ids, vale in caminos if vale]
    return (min(buenos, key=len), True) if buenos else (min((i for i, _v in caminos), key=len),
                                                        False)


# ═══════════════════════════════════════════════════════════════════════════
# LO QUE SE ENSEÑA
# ═══════════════════════════════════════════════════════════════════════════
def de_la_revision(rev: dict) -> dict:
    """Las decisiones de una revisión (`RevisionTexto.a_dict()`), con su `depende`. Una
    grabada antes del 19-12-2026 no lo trae: se calcula por lo que cada declaración tiene
    delante, y donde no se puede saber se dice que no se sabe. Nunca lanza."""
    dec = (rev or {}).get("decisiones") or {}
    if not dec or any((d or {}).get("depende") for d in dec.values()):
        return dec
    try:
        from dataclasses import asdict, fields
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.formal import Formal
        from nucleo.revisor.lectura import Lectura
        campos = {c.name for c in fields(Decision)}
        ds = {k: Decision(**{"id": k, **{c: v for c, v in d.items() if c in campos}})
              for k, d in dec.items()}
        anotar(ds, Lectura.de_dict(rev.get("lectura") or {}),
               Formal.de_dict(rev.get("formal") or {}))
        return {k: {**dec[k], **{c: v for c, v in asdict(d).items()
                                 if c in ("usa", "del_sistema", "depende", "sin_confirmar",
                                          "lo_afirma")}}
                for k, d in ds.items()}
    except Exception:                                           # noqa: BLE001
        return dec


def numeros(formal: dict) -> dict:
    """{id del hecho: «F1»…}, en el orden en que entraron. Es como se nombran en todas
    partes: los ids de Lean (`enl_p8_p9`) no le dicen nada a quien lee, y la tabla de los
    hechos va con el mismo número."""
    from nucleo.revisor.enlace import es_hecho
    out: dict = {}
    for c in (formal or {}).get("citados") or []:
        c = [c.get("id"), c.get("prop"), c.get("fuente")] if isinstance(c, dict) else list(c)
        if es_hecho(c[0], (c[2] if len(c) > 2 else "") or "") and c[0] not in out:
            out[c[0]] = "F%d" % (len(out) + 1)
    return out


def _y(xs) -> str:
    xs = list(xs)
    return ("%s y %s" % (", ".join(xs[:-1]), xs[-1]) if len(xs) > 1 else
            xs[0] if xs else "")


def _nombrados(ids, num: dict, tope: int = 3) -> tuple:
    """(«el hecho F2» / «los hechos F2 y F5» / «5 hechos (F1, F2, F3…)», ¿uno solo?). Una
    hipótesis de más va con su id: «la hipótesis h5»."""
    hechos = sorted((num[i] for i in ids if i in num), key=lambda x: int(x[1:]))
    demas = [i for i in ids if i not in num]
    partes = []
    if hechos:
        partes.append("el hecho %s" % hechos[0] if len(hechos) == 1 else
                      "los hechos %s" % _y(hechos) if len(hechos) <= tope else
                      "%d hechos (%s…)" % (len(hechos), ", ".join(hechos[:tope])))
    if demas:
        partes.append("la hipótesis %s" % demas[0] if len(demas) == 1 else
                      "las hipótesis %s" % _y(demas))
    return _y(partes), len(hechos) + len(demas) == 1


def etiqueta(d: dict, num: Optional[dict] = None) -> tuple:
    """(icono, rótulo) de una decisión: lo único que enseñan la página, el PDF y la
    explicabilidad de lo que dijo Lean de un paso. `num`: `numeros(formal)`."""
    from nucleo.revisor.decidir import ESTADOS
    d, num = d or {}, num or {}
    estado = d.get("estado") or ""
    icono, rotulo = ESTADOS.get(estado, ("", estado))
    que, suyos = d.get("depende"), list(d.get("del_sistema") or {})
    if estado == "no_decidido":
        # TRES COSAS CON UN RÓTULO (20-12-2026): las tácticas no llegaron, falta lo que une el
        # paso con lo anterior, o habla de nociones abstractas sin caso en contra
        return sin_decidir(d)
    if not d.get("certificado") or not que or estado == "depende_de_falso":
        return icono, rotulo
    if que == NO_COMPROBADO and d.get("lo_afirma"):
        afirma = list(d["lo_afirma"])
        return "⚠️", ("No comprobado: lo afirma %s, que %s el sistema" % (
            _nombrados(afirma, num)[0], "escribió" if all(i in num for i in afirma) else "puso"))
    if que == NO_COMPROBADO:
        return "⚠️", ("No comprobado: el sistema lo tomó como hipótesis (%s)"
                      % _nombrados(suyos, num)[0])
    if que == VACIO:
        return "⚠️", "No comprobado: quedó vacío al pasarlo a Lean"
    if que == MAS_DEBIL:
        return "⚠️", "No comprobado: lo escrito en Lean dice menos que tu texto"
    if que == SI_VALE and (d.get("usa") is not None or estado != "se_sigue_con_enlace"):
        cuales, uno = _nombrados(suyos, num)
        return "🟡", ("%s si val%s %s, que %s el sistema" % (
            "Cierto" if estado == "cierto_biblioteca" else "Se sigue",
            "e" if uno else "en", cuales,
            "escribió" if all(i in num for i in suyos) else "puso"))
    if que == SI_VALE:
        return "🟡", rotulo
    if que == NO_SE_SABE:
        return icono, rotulo + " (no se leyó si usa los hechos que escribió el sistema)"
    if estado == "se_sigue_con_enlace":
        return icono, ESTADOS["se_sigue"][1]        # al final no usa ninguno
    if estado == "trivial" and d.get("usa") is not None:
        return icono, _que_repite(d["usa"])
    return icono, rotulo


#: los rótulos de un paso que Lean no decidió (20-12-2026: los tres decían «Lean no lo decidió»)
FALTA_LO_QUE_LO_UNE = "Falta lo que lo une con lo anterior"
NO_DECIDIDO_ABSTRACTAS = "Lean no lo decidió (nociones abstractas)"


def _con_abstractas(d: dict) -> bool:
    return any((b or {}).get("rol") == "abstracto"
               for b in ((d or {}).get("declaracion") or {}).get("binders") or [])


def sin_decidir(d: dict) -> tuple:
    """(icono, rótulo) de un paso que Lean no decidió: usa una noción que nada de lo de delante
    menciona (`sueltas`), habla de nociones abstractas, o las tácticas no llegaron."""
    from nucleo.revisor.decidir import ESTADOS
    if (d or {}).get("sueltas"):
        return "🧩", FALTA_LO_QUE_LO_UNE
    if _con_abstractas(d):
        return ESTADOS["no_decidido"][0], NO_DECIDIDO_ABSTRACTAS
    return ESTADOS["no_decidido"]


def rotulo_general(d: dict) -> str:
    """El rótulo sin nombrar los hechos, para contar cuántos pasos hay de cada clase."""
    from nucleo.revisor.decidir import ESTADOS
    d = d or {}
    estado, que = d.get("estado") or "", d.get("depende")
    if estado == "no_decidido":
        return sin_decidir(d)[1]
    if d.get("certificado") and que and estado != "depende_de_falso":
        if que == NO_COMPROBADO:
            return ("No comprobado: lo afirma un hecho que escribió el sistema"
                    if d.get("lo_afirma") else "No comprobado: es un hecho que escribió el sistema")
        if que == VACIO:
            return "No comprobado: quedó vacío al pasarlo a Lean"
        if que == MAS_DEBIL:
            return "No comprobado: lo escrito en Lean dice menos que el texto"
        if que == SI_VALE:
            return "%s solo si vale algo que escribió el sistema" % (
                "Cierto" if estado == "cierto_biblioteca" else "Se sigue")
        if que == LIMPIO and estado == "se_sigue_con_enlace":
            estado = "se_sigue"
        if que == LIMPIO and estado == "trivial" and d.get("usa") is not None:
            return "La formalización repite lo que tiene delante"
        if que == NO_SE_SABE:
            return ESTADOS.get(estado, ("", estado))[1] + " (no se leyó de qué depende)"
    return ESTADOS.get(estado, ("", estado or "?"))[1]


def _que_repite(usa: list) -> str:
    """Qué repite un paso que Lean cerró copiando lo que tenía delante. Decía siempre «lo
    que citas», también cuando el paso no cita nada (19-12-2026)."""
    if not usa:
        return "Cierto por definición, sin usar nada de delante"
    de = {CITA: lambda n, x: "lo que citas (%s)" % (x or n),
          AUTOR: lambda n, x: "tu hipótesis %s" % n,
          DOCUMENTO: lambda n, x: "un supuesto del documento (%s)" % n,
          SUPUESTO: lambda n, x: "lo que supones en %s" % x,
          PASO: lambda n, x: "lo que dice %s" % x.replace(":res", "")}
    return "La formalización repite %s" % _y(de[q](n, x) if q in de else n for n, q, x in usa)


def de_que_sale(d: dict, num: Optional[dict] = None, decisiones: Optional[dict] = None) -> str:
    """De qué sale el paso, en una frase corta, o "" si no se leyó: «Usa h1 y p2, y el hecho
    F3 del sistema». Con `decisiones`, dice también si se apoya en un paso sin confirmar."""
    d, num = d or {}, num or {}
    usa = d.get("usa")
    if usa is None:
        return ""
    if not usa:
        return "No usa nada de lo que tiene delante"
    tuyas = [n if q == AUTOR else "%s (del documento)" % n if q == DOCUMENTO else
             "lo citado (%s)" % (x or n) if q == CITA else
             "lo supuesto en %s" % x if q == SUPUESTO else x.replace(":res", "")
             for n, q, x in usa if q not in DEL_SISTEMA]
    tuyas = list(dict.fromkeys(tuyas))
    suyas = [n for n, q, _x in usa if q in DEL_SISTEMA]
    partes = ["usa %s" % _y(tuyas + ([_nombrados(suyas, num, 9)[0] + " del sistema"]
                                    if suyas else []))]
    por = sorted({p.replace(":res", "") for p in (d.get("del_sistema") or {}).values() if p})
    if por:
        partes.append("%s se apoya%s en hechos del sistema"
                      % (_y(por), "" if len(por) == 1 else "n"))
    flojos = sorted({x for _n, q, x in usa if q == PASO and x in (decisiones or {})
                     and (x in (d.get("sin_confirmar") or ())
                          or not decisiones[x].get("certificado")
                          and decisiones[x].get("estado") not in ("supuesto", "objeto"))})
    if flojos:
        partes.append("Lean no confirmó %s" % _y(flojos))
    frase = "; ".join(partes)
    return frase[:1].upper() + frase[1:]


def uso_de_los_hechos(rev: dict) -> Optional[dict]:
    """{lo que puso el sistema (hechos e hipótesis de más): [pasos que lo usan ELLOS]}, o
    None si de algún paso que lo tiene delante no se leyó qué usa: entonces, para quien
    pregunta, pueden contar todos."""
    from nucleo.revisor.documento import SE_SIGUEN
    out: dict = {}
    dec = de_la_revision(rev)
    if not dec:
        return None
    for k, d in dec.items():
        if not d.get("depende"):
            if d.get("certificado") and d.get("estado") in SE_SIGUEN:
                return None                     # sin su declaración no hay qué mirar
            continue
        if d.get("usa") is None:
            if d["depende"] != LIMPIO:
                return None
            continue
        for nombre, quien, _de in d["usa"]:
            if quien in DEL_SISTEMA:
                out.setdefault(nombre, []).append(k)
    return out


def recuento(decisiones: dict, razones: bool = False) -> dict:
    """Los pasos de la PERSONA que Lean cerró, según de qué dependen: {clase: [ids]}. Se
    siguen los de `LIMPIO`, `SI_VALE` y `NO_SE_SABE`; los de `SIN_COMPROBAR` van aparte.
    Una decisión sin anotar cuenta como siempre: limpia, salvo la de un hecho de enlace.
    Las razones de dentro de un paso («p3.r1») no son pasos: solo con `razones`."""
    from nucleo.revisor.decidir import es_razon, frase_de_estructura
    from nucleo.revisor.documento import SE_SIGUEN, _orden
    out: dict = {LIMPIO: [], SI_VALE: [], NO_COMPROBADO: [], VACIO: [], MAS_DEBIL: [],
                 NO_SE_SABE: []}
    for k, d in (decisiones or {}).items():
        d = d if isinstance(d, dict) else vars(d)
        if not d.get("certificado") or d.get("estado") not in SE_SIGUEN \
                or frase_de_estructura(k) or (es_razon(k) and not razones):
            continue
        out[d.get("depende") or (SI_VALE if d["estado"] == "se_sigue_con_enlace"
                                 else LIMPIO)].append(k)
    return {c: sorted(ks, key=_orden) for c, ks in out.items()}


def reparto(rec: dict, nombrar: bool = True) -> str:
    """De qué salen los pasos que se siguen, en una frase («4, sin nada que pusiera el
    sistema; 5, solo si valen hechos que escribió él (p1 y p2)»), o "" si todos son limpios.
    Si todos son de la misma clase no se repite la cuenta: «los 3, solo si valen…»."""
    def _cuales(ks):
        return " (%s)" % _y(ks) if nombrar and len(ks) <= 8 else ""
    limpios, si_vale, no_se = rec[LIMPIO], rec[SI_VALE], rec[NO_SE_SABE]
    if not si_vale and not no_se:
        return ""
    if not limpios and not (si_vale and no_se):
        ks = si_vale or no_se
        return "%s%s%s" % ("" if len(ks) == 1 else "los %d, " % len(ks),
                           "solo si vale%s que escribió el sistema"
                           % (" algún hecho" if len(ks) == 1 else "n hechos") if si_vale else
                           "sin que se leyera si %s hechos que escribió el sistema"
                           % ("usa" if len(ks) == 1 else "usan"), _cuales(ks))
    partes = (["%d, sin nada que pusiera el sistema" % len(limpios)] if limpios else []) + (
        ["%d, solo si vale%s que escribió el sistema%s"
         % (len(si_vale), " algún hecho" if len(si_vale) == 1 else "n hechos",
            _cuales(si_vale))] if si_vale else []) + (
        ["de %d no se leyó si %s hechos que escribió el sistema%s"
         % (len(no_se), "usa" if len(no_se) == 1 else "usan", _cuales(no_se))] if no_se else [])
    return "; ".join(partes[:-1] + [("y " if len(partes) > 1 else "") + partes[-1]])


def frase_sin_comprobar(ks: list, decisiones: dict, num: dict) -> str:
    """Los pasos que son un hecho del sistema: qué quiere decir y qué se puede hacer."""
    if not ks:
        return ""
    num = num or {}

    def _d(k):
        d = decisiones[k]
        return d if isinstance(d, dict) else vars(d)

    def _ids(kk, campo):
        out: list = []
        for k in kk:
            out += [i for i in _d(k).get(campo) or {} if i not in out]
        return out

    def _quien(kk):
        # las razones de dentro de un paso («p3.r1») no son pasos (20-12-2026)
        from nucleo.revisor.decidir import es_razon
        pasos, razones = [k for k in kk if not es_razon(k)], [k for k in kk if es_razon(k)]
        if not razones:
            return ("El paso %s no está comprobado" % kk[0] if len(kk) == 1 else
                    "Los pasos %s no están comprobados" % _y(kk))
        if not pasos:
            return ("La razón %s no está comprobada" % kk[0] if len(kk) == 1 else
                    "Las razones %s no están comprobadas" % _y(kk))
        return "%s y %s no están comprobados" % (
            "El paso %s" % pasos[0] if len(pasos) == 1 else "Los pasos %s" % _y(pasos),
            "la razón %s" % razones[0] if len(razones) == 1 else "las razones %s" % _y(razones))
    queda = ("No es un fallo de tu prueba ni dice que sea falso: si es un resultado conocido, "
             "cítalo por su nombre en el texto; si no, escribe por qué vale.")
    # el hecho escrito para los mismos objetos del paso (20-12-2026): Lean comprobó algo, que lo
    # de delante encaja en él, y eso se dice
    afirman = [k for k in ks if _d(k).get("lo_afirma")]
    otros = [k for k in ks if k not in afirman]
    frases = []
    if otros:
        ids, uno = _ids(otros, "del_sistema"), len(otros) == 1
        frases.append("%s: lo que afirma%s %s que el sistema escribió al pasar tu prueba a "
                      "Lean%s, y Lean %s tomó como hipótesis."
                      % (_quien(otros), "" if uno else "n",
                         "es un hecho" if len(ids) == 1 else "son hechos",
                         entre_parentesis(ids, num), "lo" if len(ids) == 1 else "los"))
    if afirman:
        ids, uno = _ids(afirman, "lo_afirma"), len(afirman) == 1
        cuales, solo = _nombrados(ids, num, 9)
        frases.append("%s: lo que afirma%s ya lo dice%s %s, que %s el sistema al pasar tu prueba "
                      "a Lean, con lo de delante como premisas; Lean solo comprobó que lo de "
                      "delante encaja en %s."
                      % (_quien(afirman), "" if uno else "n", "" if solo else "n", cuales,
                         "escribió" if all(i in num for i in ids) else "puso",
                         "él" if solo else "ellos"))
    return " ".join(frases + [queda])


def frase_de_vacios(ks: list) -> str:
    """Los pasos que quedaron vacíos al pasarlos a Lean: qué quiere decir."""
    if not ks:
        return ""
    uno = len(ks) == 1
    return ("%s al pasarlo%s a Lean: lo que quedó escrito es cierto por sí solo, diga lo que diga "
            "tu prueba, así que nadie ha comprobado lo que afirma%s. Es un fallo de la traducción, "
            "no tuyo: compara tu frase con lo de Lean."
            % ("El paso %s quedó vacío" % ks[0] if uno else "Los pasos %s quedaron vacíos" % _y(ks),
               "" if uno else "s", "" if uno else "n"))


def entre_parentesis(ids, num: dict) -> str:
    """« (F1 y F3)», o "" si no hay ninguno."""
    num = num or {}
    cuales = sorted((num[i] for i in ids if i in num), key=lambda x: int(x[1:])) \
        + ["la hipótesis %s" % i for i in ids if i not in num]
    return " (%s)" % _y(cuales) if cuales else ""


def quien_vale(ids, num: dict) -> str:
    """La condición, en palabras: «si vale el hecho F2, que escribió el sistema»."""
    cuales, uno = _nombrados(ids, num, 9)
    return "si val%s %s, que %s el sistema" % (
        "e" if uno else "en", cuales, "escribió" if all(i in num for i in ids) else "puso")
