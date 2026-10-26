# -*- coding: utf-8 -*-
"""Exporta el grafo ENTERO del runtime a JSON, con posiciones ya calculadas.

Nodos: id, nombre, descripcion, sort, area, nivel, keywords, nombres de
Mathlib, dependencias y vecinos. Aristas: origen, destino, tipo. Y (x, y).
Y, si `data/verdad.json` se decidió sobre este mismo grafo, lo que dijo Lean:
qué constantes denota cada nodo y el veredicto de cada arista.

LA DISPOSICION es radial por AREA, no por pilar: el area es la base de la
proyeccion pi y es lo que una persona busca cuando mira el grafo («enseñame
el algebra»). Cada area recibe un sector proporcional a su tamaño, y dentro
del sector el radio lo da el nivel — los fundacionales al centro, las
sub-ramas fuera. Asi dos nodos no pueden caer encima porque cada uno tiene su
porcion de angulo, y se comprueba al final.

Las 9 tacticas y las 6 estrategias van en su propio sector: no son de ningun
area (`area=None`) y meterlas dentro seria afirmar que lo son.

No gasta API.
"""
import collections
import io
import json
import math
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "E:/Metamatematico")

SALIDA = "E:/Metamatematico/data/grafo_web.json"
#: El explorador publicado incrusta este JSON. Para regenerarlo:
#:     python scripts/exportar_grafo_web.py
#:     python scripts/incrustar_grafo_web.py
VERDAD = "E:/Metamatematico/data/verdad.json"

R0, R_MAX = 62.0, 470.0

#: El veredicto de Lean de cada arista, en una letra para que el JSON no
#: engorde: V verdadera, P pertenencia verdadera (área -> concepto), R al
#: revés, N sin relación que Lean vea, D sin denotación (un extremo no denota
#: nada y Lean no puede juzgarla). Sin letra: fuera de la pasada, que son las
#: traducciones hacia tácticas y estrategias.
LETRA = {"verdadera": "V", "al revés": "R", "sin relación": "N",
         "sin denotación": "D", "misma denotación": "Q"}
#: la clase de lo que Lean no confirma, en una letra; `c` es la narrativa
#: conjuntista, que sale de `zfc-axioms` o de `sets`
CLASE = {"grano": "g", "teorema": "t", "narrativa": "c", "navegación": "n"}
FORMA = "E:/Metamatematico/data/forma_sobre_verdad.json"
NARRATIVA = "E:/Metamatematico/data/narrativa.json"
#: el triángulo F = F'∘τ y el testigo de que F no es un funtor
TRIANGULO = "E:/Metamatematico/data/triangulo.json"
DOS_CATEGORIAS = "E:/Metamatematico/data/dos_categorias.json"
TRANSCRIPCION = "E:/Metamatematico/MetamathProver/Verdad/LasDosCategorias.lean"


def _triangulo(g):
    """El triángulo F = F'∘τ, y el testigo de que F no es un funtor, si se
    midieron sobre ESTE grafo; `None` si no.

    Tres objetos que no se mezclan: el carcaj (el grafo vivo), su
    transcripción τ a datos de Lean (`Verdad/LasDosCategorias.lean`) y el mapa
    de Lean. F juzga cada flecha desde el grafo; F' la juzga desde la
    transcripción, dentro de Lean. `data/triangulo.json` dice si dan lo mismo,
    y `data/dos_categorias.json` trae el testigo de `F_no_es_funtor`.

    De la transcripción se lee la posición de cada nodo en cada orden: es lo
    que τ le hace a un objeto, y lo que la ficha le enseña al lector. Se lee
    del fichero de Lean y no se recalcula: la posición que vale es la que
    Lean comprobó.
    """
    import os
    from nucleo.graph.huella import desajuste, huella
    hg = huella(g)
    for f in (TRIANGULO, DOS_CATEGORIAS, TRANSCRIPCION):
        if not os.path.exists(f):
            print("  sin %s: el explorador sale sin el triángulo" % f)
            return None
    tri = json.load(io.open(TRIANGULO, encoding="utf-8"))
    dos = json.load(io.open(DOS_CATEGORIAS, encoding="utf-8"))
    for nombre, x in (("triangulo.json", tri), ("dos_categorias.json", dos)):
        d = desajuste(x.get("grafo"), hg)
        if d:
            print("  AVISO: %s es de otro grafo (%s): sin el triángulo" % (nombre, d))
            return None
    lean = io.open(TRANSCRIPCION, encoding="utf-8").read()
    if hg["hash"] not in lean[:400]:
        print("  AVISO: la transcripción es de otro grafo: sin el triángulo")
        return None

    def lista(prefijo):
        partes = sorted((int(i), cuerpo) for i, cuerpo in re.findall(
            r"def %s_(\d+) : List String :=\s*\[(.*?)\]" % prefijo, lean, re.S))
        return [x for _, c in partes for x in re.findall(r'"([^"]*)"', c)]

    estudio, lean_ = lista("nombresEstudio"), lista("nombresLean")
    ids = set(g.skill_ids)
    if not (len(estudio) == len(lean_) == len(ids)
            and set(estudio) == set(lean_) == ids):
        print("  AVISO: la transcripción no tiene los mismos nodos: sin el triángulo")
        return None
    pe = {s: i for i, s in enumerate(estudio)}
    pl = {s: i for i, s in enumerate(lean_)}
    o, F, nu = tri["ordenes"], dos["F"], dos["nuestra"]
    testigo = [x.split(" -> ") for x in F["testigo"]]
    meta = {
        "fecha": tri.get("fecha"), "compila": tri.get("compila"),
        "conmuta": tri.get("conmuta", {}), "objetos": hg["nodos"],
        "lean": {"flechas": o["Lean"]["flechas_transcripcion"],
                 "fuera": o["Lean"].get("fuera", [])},
        "estudio": {"flechas": o["Estudio"]["flechas_transcripcion"],
                    "fuera": o["Estudio"].get("fuera", [])},
        "K": {"aristas": nu.get("aristas_K"),
              "entre_ring_y_field": nu.get("K_entre_ring_y_field")},
        "jerarquia": dos.get("lean", {}),
        "F": {"es_funtor": F["es_funtor"], "testigo": testigo,
              "den": F["denotaciones_del_testigo"],
              "aditivos": {"monoids": F["aditivos_monoids"],
                           "group-theory": F["aditivos_group_theory"]},
              # cuántas elecciones de clases respeta cada flecha del testigo SOLA
              "solas": {" -> ".join(p): F["cada_flecha_sola_admite"].get(" -> ".join(p))
                        for p in testigo}},
    }
    return {"tau": {s: [pe[s], pl[s]] for s in ids}, "meta": meta}


TEORIAS = "E:/Metamatematico/data/teorias.json"

#: Teoremas documentados de la teoría que se nombran en el panel; el resto se
#: cuenta.
DESTACADOS_EN_EL_PANEL = 12


def _teorias(g):
    """La teoría de cada concepto (`scripts/teorias_en_lean.py`), si se leyó
    sobre ESTE grafo; `None` si no. Por nodo, compacta: axiomas como
    [campo, enunciado, clase de la que viene, táctica con que Mathlib lo
    intenta], la firma, los enunciados de las anclas que son teoremas y los
    recuentos con la palabra de Mathlib."""
    import os
    from nucleo.graph.huella import desajuste, huella
    if not os.path.exists(TEORIAS):
        print("  sin %s: el explorador sale sin la teoría de cada concepto" % TEORIAS)
        return None
    t = json.load(io.open(TEORIAS, encoding="utf-8"))
    d = desajuste(t.get("grafo"), huella(g))
    if d:
        print("  AVISO: teorias.json es de otro grafo (%s): sin la teoría" % d)
        return None
    out = {}
    for cid, v in t["por_concepto"].items():
        k = v["teoremas"]
        lt = {"t": k["de_la_teoria"], "f": k["fibra"], "th": k["theorem"],
              "le": k["lemma"], "al": k["alias"], "ge": k["generado"],
              "sf": k["sin fuente"], "do": k["documentados"]}
        # LA CLASE PRINCIPAL, entera; de las demás, solo lo que añaden. Con las
        # anclas de la tanda 3, group-theory lo denotan 17 clases y sus 57
        # axiomas repetían `mul_assoc` en cada una
        conx = [a["ancla"] for a in v["axiomas"]] + [o["ancla"] for o in v["operaciones"]]
        pr = v["teoria_de"] if v["teoria_de"] in conx else (conx[0] if conx else None)
        if pr:
            lt["pr"] = pr
        if v["axiomas"]:
            suyos = [a for a in v["axiomas"] if a["ancla"] == pr]
            vistos = {a["campo"] for a in suyos}
            otras = collections.OrderedDict()
            for a in v["axiomas"]:
                if a["ancla"] != pr and a["campo"] not in vistos:
                    otras.setdefault(a["ancla"], []).append(a["campo"])
            lt["ax"] = [[a["campo"], a["enunciado"], a["viene_de"],
                         a.get("se_intenta_con", "")] for a in suyos]
            if otras:
                lt["ot"] = [[k, vs] for k, vs in otras.items()]
        if v["operaciones"]:
            lt["op"] = [o["campo"] for o in v["operaciones"] if o["ancla"] == pr]
        if v["enunciados"]:
            lt["en"] = [[e["ancla"], e["enunciado"]] for e in v["enunciados"]]
        if v["corolarios"]:
            lt["co"] = v["corolarios"]
        if v["destacados"]:
            lt["de"] = v["destacados"][:DESTACADOS_EN_EL_PANEL]
            lt["dn"] = v["destacados_total"]
        out[cid] = lt
    return out


def _verdad(g):
    """Lo que Lean decidió del grafo (`scripts/verdad_en_lean.py`), si lo
    decidió sobre ESTE grafo; `None` si no.

    Un veredicto sobre otro grafo enseñado como de éste es la cifra rancia que
    nadie ve: si la huella no casa, el explorador sale sin la capa de Lean y
    el script lo dice, en vez de pintar flechas con la verdad de otro grafo.
    """
    import os
    from nucleo.graph.huella import desajuste, huella
    if not os.path.exists(VERDAD):
        print("  sin %s: el explorador sale sin la capa de Lean" % VERDAD)
        return None
    v = json.load(io.open(VERDAD, encoding="utf-8"))
    d = desajuste(v.get("grafo"), huella(g))
    if d:
        print("  AVISO: verdad.json es de otro grafo (%s): sin la capa de Lean"
              % d)
        return None
    from scripts.verdad_en_lean import denotaciones, prefijos_de_area

    flechas = {}
    for f in v["flechas"]:
        per = f.get("pertenencia") or {}
        if per.get("veredicto") == "verdadera":
            e = {"v": "P", "w": per["testigo"]}
        else:
            e = {"v": LETRA[f["veredicto"]]}
            if f.get("relacion"):
                e["r"], e["w"] = f["relacion"], f["testigo"]
        # LO QUE LEAN NO CONFIRMA, CON SU CLASE: grano, teorema o navegación
        # (`verdad_en_lean.clasificar_lo_no_confirmado`), el testigo, y cuántos
        # colímites sostiene la arista si alguno cae sin ella.
        nc = f.get("no_confirmada")
        if nc and nc["clase"] in CLASE:
            e["c"] = CLASE[nc["clase"]]
            t = nc.get("testigo")
            m = nc.get("medido", {})
            if nc["clase"] == "grano" and t:
                e["cw"] = "%s necesita %s, %s de %s" % (
                    t["de_b"], t["necesita"], t["y_es"], t["de_a"])
            elif nc["clase"] == "teorema" and t:
                e["cw"] = ("%s, un teorema de b, concluye una propiedad de uno y "
                           "menciona al otro (%d así)" % (t, nc.get("teoremas", 0)))
            elif nc["clase"] == "narrativa":
                e["cw"] = ("narrativa conjuntista: Mathlib no construye esto sobre "
                           "ZFC; demuestra sus axiomas, sobre ZFSet")
            elif nc["clase"] == "navegación":
                # navegación no es «nada»: dice qué NO hay, con la cifra
                if not m.get("T1"):
                    e["cw"] = "ningún teorema de Mathlib menciona a los dos"
                elif not m.get("T2"):
                    e["cw"] = ("%d teoremas los mencionan a los dos, pero uno solo "
                               "como contexto de instancia" % m["T1"])
                else:
                    e["cw"] = ("%d teoremas los mencionan a los dos; ninguno concluye "
                               "la propiedad de uno a partir del otro" % m["T2"])
            if nc.get("discrimina") is False:
                e["cd"] = 0
        # UNA FLECHA DE ESTUDIO QUE LEAN VE AL REVÉS no es un error: es el orden
        # de enseñanza contra el de construcción (`homological-algebra =>
        # homological-algebra-cat`), y en el orden de estudio manda ella
        if f.get("lectura") == "estudio" and f["veredicto"] == "al revés":
            e["cw"] = ("orden de enseñanza: se estudia así y Lean lo construye al "
                       "revés; en el orden de estudio manda esta flecha")
        # LOS MÓDULOS: un área contiene un módulo (certificado), un concepto
        # está usado en unos módulos (medido, no certifica: su nulo no pasa)
        # `m: 1` marca lo que sale de una relación de MÓDULOS: el resumen de las
        # dependencias no lo cuenta, que es otra relación con otra puerta
        con = f.get("contiene") or {}
        if con.get("veredicto") == "verdadera":
            e = {"v": "K", "w": [con.get("testigo", "")], "m": 1}
        uso = f.get("uso") or {}
        if uso:
            if uso.get("veredicto") == "verdadera":
                e = {"v": "U", "w": list(uso.get("testigo") or []), "cd": 0, "m": 1}
            elif uso.get("veredicto") == "sin relación":
                e = {"v": "N", "m": 1, "c": "c" if uso.get("narrativa") else "n",
                     "cw": ("narrativa conjuntista: ninguna declaración de esos módulos "
                            "menciona los axiomas de ZFC" if uso.get("narrativa") else
                            "ninguna declaración de esos módulos menciona al concepto")}
        if f.get("sostiene_colimites"):
            e["k"] = f["sostiene_colimites"]
        flechas[(f["de"], f["a"])] = e

    # Lo que denota cada nodo es lo que Lean recibió: los nombres que esta
    # Mathlib no tiene se apartan, porque `denota_si_existe` los saltó.
    ausentes = collections.defaultdict(list)
    for c, nombre in v.get("ausentes", []):
        ausentes[c].append(nombre)
    den = {c: [x for x in xs if x not in ausentes.get(c, ())]
           for c, xs in denotaciones(g).items()}
    den.update(prefijos_de_area())
    meta = {"fecha": v.get("fecha"), "mathlib": (v.get("mathlib") or "")[:7],
            "teoremas": v.get("teoremas")}
    cs = v.get("colimites_sobre_verdad") or {}
    if cs:
        meta["colimites"] = {"registrados": cs.get("registrados"),
                             "siguen": cs.get("siguen"),
                             "siguen_con_grano": cs.get("siguen_con_grano"),
                             "siguen_con_teorema": cs.get("siguen_con_teorema"),
                             "por_que": cs.get("por_que", {}),
                             "aristas": len(cs.get("aristas_que_los_sostienen", []))}
        # LOS DOS ÓRDENES: los colímites del de Lean se calculan en él
        cl = v.get("colimites_del_orden_de_lean") or {}
        if cl:
            meta["colimites"]["lean"] = {"colimites": cl.get("colimites"),
                                         "en_los_dos": cl.get("en_los_dos"),
                                         "certificados": cl.get("certificados", {})}
        if os.path.exists(FORMA):
            fo = json.load(io.open(FORMA, encoding="utf-8"))
            if not desajuste(fo.get("grafo"), huella(g)):
                meta["colimites"]["kernel"] = {k: x["kernel_confirma"]
                                               for k, x in fo["niveles"].items()}
                if fo.get("ordenes"):
                    meta["colimites"]["kernel_por_orden"] = {
                        "estudio": fo["ordenes"]["estudio"]["kernel_confirma"],
                        "lean": fo["ordenes"]["lean"]["kernel_confirma"],
                        "lean_certificado": fo["lean_certificado"]["kernel_confirma"]}
    le = v.get("lecturas") or {}
    if le:
        meta["lecturas"] = {"lean": le.get("lean", {}), "estudio": le.get("estudio", {}),
                            "lean_no_ve": len(le.get("dependencias_que_lean_no_ve", [])),
                            "estudio_confirmado": len(le.get("estudio_que_lean_confirma", []))}
    if os.path.exists(NARRATIVA):
        hs = json.load(io.open(NARRATIVA, encoding="utf-8"))["hechos"]
        meta["narrativa"] = {"hechos": len(hs), "clasicos": sum(1 for x in hs if x["clasico"])}
    nc = v.get("no_confirmadas") or {}
    if nc:
        meta["clases"] = {
            fam: {"variante": var, "discrimina": nc["elegida"].get(fam) is not None,
                  "nulo": nc["puertas"][var]["tasa_nulo"]}
            for fam, var in nc["marca_con"].items()}
    return {"flechas": flechas, "den": den, "ausentes": dict(ausentes),
            "fibra": v.get("fibra", {}), "proy": v.get("proyeccion", {}),
            "meta": meta}


def main():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.interpretacion import marca, nombres_de_trabajo

    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    S = list(g.skills)
    meta = {s.id: (s.metadata or {}) for s in S}

    # EL ROTULO DE LA BASE SE CUENTA, NO SE ESCRIBE.
    #
    # Decia «· la base: 22 áreas» a mano, y el sector dibujaba 24. Hay TRES
    # cifras distintas rondando y cada una es de otra cosa:
    #
    #     24  nodos con sort=AREA   (los 22 `area-*` mas `zfc-axioms` y
    #                                `lean-kernel`, que el veredicto movio a
    #                                esta capa)
    #     22  areas matematicas     (las `area-*`)
    #     23  objetos de la base    (las 22 mas `fundacional`, que NO es un
    #                                area: es donde caen tacticas y estrategias)
    #
    # Un numero escrito a mano aqui envejece en cuanto se mueve un nodo, y
    # ademas no dice de cual de las tres habla. Se cuenta, y se rotula lo que
    # el sector ES —la base de pi— sin prometer que todos sus nodos sean areas.
    _n_area = sum(1 for s in S if (s.metadata or {}).get("sort") == "AREA")
    _n_matematicas = sum(1 for s in S
                         if (s.metadata or {}).get("sort") == "AREA"
                         and s.id.startswith("area-"))
    _ROTULO_BASE = ("· la base de π: %d nodos (%d áreas)"
                    % (_n_area, _n_matematicas))

    def area_de(sid):
        """El sector en que se dibuja el nodo.

        Los nodos AREA van JUNTOS y no repartidos por su propia rama: son la
        base de la proyeccion pi, y verlos como un anillo es lo que hace
        legible que las demas fibras se proyectan sobre ellos. Repartidos,
        cada uno abria un sector de un solo nodo y el dibujo se deshacia en
        quince cuñas vacias.
        """
        so = meta[sid].get("sort")
        if so == "AREA":
            return _ROTULO_BASE
        if so in ("TACTICA", "ESTRATEGIA"):
            return "· tácticas y estrategias"
        return meta[sid].get("category") or "· fundacional"

    # ── agrupar y ordenar los sectores por tamaño ────────────────────────
    grupos = collections.defaultdict(list)
    for s in S:
        grupos[area_de(s.id)].append(s.id)
    orden = sorted(grupos, key=lambda k: (-len(grupos[k]), k))

    total = len(S)
    pos, ang_area = {}, {}
    a0 = -math.pi / 2
    for area in orden:
        ids = grupos[area]
        span = 2 * math.pi * len(ids) / total
        ang_area[area] = (a0, a0 + span)
        # dentro del sector: por nivel, y dentro del nivel por id
        porniv = collections.defaultdict(list)
        for i in ids:
            sk = g.get_skill(i)
            lv = getattr(sk, "level", None)
            if lv is None:
                lv = meta[i].get("level", 2)
            porniv[int(lv)].append(i)
        # el angulo se reparte entre TODOS los del sector, nivel a nivel
        k = 0
        for lv in sorted(porniv):
            for i in sorted(porniv[lv]):
                # margen del 6 % a cada lado para que los sectores se separen
                t = (k + 0.5) / max(1, len(ids))
                ang = a0 + span * (0.06 + 0.88 * t)
                rad = R0 + (R_MAX - R0) * (min(lv, 3) / 3.0) ** 0.82
                # Desplazamiento radial en 5 carriles, no en 3: con sectores
                # de 96 nodos tres carriles dejaban vecinos a menos de 3 px.
                rad += ((k % 5) - 2) * 15.0
                pos[i] = (round(600 + rad * math.cos(ang), 1),
                          round(560 + rad * math.sin(ang), 1))
                k += 1
        a0 += span

    # ── comprobacion: nadie encima de nadie ─────────────────────────────
    encimados = 0
    ps = list(pos.items())
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            dx = ps[i][1][0] - ps[j][1][0]
            dy = ps[i][1][1] - ps[j][1][1]
            if dx * dx + dy * dy < 9:
                encimados += 1
    print("nodos colocados: %d · encimados (<3 px): %d" % (len(pos), encimados))

    ver = _verdad(g)
    tri = _triangulo(g)
    teo = _teorias(g)

    # ── nodos ────────────────────────────────────────────────────────────
    ent = collections.Counter()
    sal = collections.Counter()
    for m in g.morphisms:
        if m.morphism_type.name == "IDENTITY":
            continue
        sal[m.source_id] += 1
        ent[m.target_id] += 1

    nodos = []
    for s in S:
        nm = [p.strip() for p in
              re.split(r"[,+]", nombres_de_trabajo(s.id) or "") if p.strip()]
        lv = getattr(s, "level", None)
        if lv is None:
            lv = meta[s.id].get("level", 2)
        nodos.append({
            "id": s.id,
            "n": s.name or s.id,
            "d": (s.description or "")[:240],
            "s": meta[s.id].get("sort") or "CONCEPTO",
            "a": meta[s.id].get("category"),
            "ar": area_de(s.id),
            "lv": int(lv),
            "k": [k for k in (meta[s.id].get("keywords") or []) if k.strip()],
            "m": nm,
            # LA MARCA DEL VEREDICTO, que es lo unico del grafo que no se
            # puede deducir mirandolo. Falto aqui desde el principio: el
            # explorador ensenaba los 352 nodos sin distinguir los 105 que
            # son vertices legitimos de los 43 que son aristas disfrazadas,
            # y esa distincion es la que sostiene la categoria. `null` en los
            # 147 que no llevan marca —125 modulos de Mathlib y 22 areas—,
            # que no son del autor y no les toca tenerla.
            "mc": marca(s.id),
            "x": pos[s.id][0], "y": pos[s.id][1],
            "ent": ent[s.id], "sal": sal[s.id],
        })
        if tri:
            # τ: la posición del nodo en la transcripción, en cada orden
            nodos[-1]["te"], nodos[-1]["tl"] = tri["tau"][s.id]
        if ver:
            # lo que el nodo ES en Lean: constantes, o prefijos de módulo si
            # es un área; los teoremas cuyo enunciado las menciona; y dónde
            # declara Lean sus anclas frente al área que le da el grafo
            nd = nodos[-1]
            if ver["den"].get(s.id):
                nd["ln"] = ver["den"][s.id]
            if ver["ausentes"].get(s.id):
                nd["la"] = ver["ausentes"][s.id]
            if ver["fibra"].get(s.id):
                nd["lf"] = ver["fibra"][s.id]
            p = ver["proy"].get(s.id)
            if p:
                nd["lp"] = [p["area_declarada"], p["areas_de_sus_anclas"],
                            bool(p["coincide"])]
        if teo and teo.get(s.id):
            # su teoría: axiomas, firma, enunciados y teoremas (Verdad/Teorias.lean)
            nodos[-1]["lt"] = teo[s.id]

    aristas = []
    for m in g.morphisms:
        t = m.morphism_type.name
        if t == "IDENTITY":
            continue
        a = {"o": m.source_id, "d": m.target_id, "t": t[:3]}
        if ver:
            a.update(ver["flechas"].get((m.source_id, m.target_id), {}))
        aristas.append(a)

    datos = {
        "nodos": nodos,
        "aristas": aristas,
        "identidades": sum(1 for m in g.morphisms
                           if m.morphism_type.name == "IDENTITY"),
        "sectores": [{"a": a, "d": round(ang_area[a][0], 4),
                      "h": round(ang_area[a][1], 4), "n": len(grupos[a])}
                     for a in orden],
    }
    if ver:
        datos["verdad"] = ver["meta"]
    if tri:
        datos["triangulo"] = tri["meta"]
    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    import os
    print("nodos %d · aristas dibujables %d · identidades %d"
          % (len(nodos), len(aristas), datos["identidades"]))
    if ver:
        print("veredictos de Lean: %s"
              % dict(collections.Counter(a.get("v", "-") for a in aristas)))
    print("sectores: %s" % ", ".join("%s(%d)" % (s["a"], s["n"])
                                     for s in datos["sectores"]))
    print("-> %s  (%.0f KB)" % (SALIDA, os.path.getsize(SALIDA) / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
