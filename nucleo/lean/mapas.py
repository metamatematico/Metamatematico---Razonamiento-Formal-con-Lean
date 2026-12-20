# -*- coding: utf-8 -*-
"""Los mapas curados de Mathlib: de la pregunta a los nombres que ofrecer, y
los nombres en español de los teoremas famosos.

DE DONDE SALEN. Mathlib trae en `docs/` cuatro mapas tema -> declaracion
—`overview.yaml`, `undergrad.yaml`, `100.yaml`, `1000.yaml`— que su
comunidad mantiene y un CI comprueba contra la libreria.
`scripts/mapas_de_mathlib.py` los junta en `data/mapas_de_mathlib.json`, con
el tipo y el modulo de cada declaracion y, para los teoremas de `1000.yaml`,
su nombre en español sacado de Wikidata.

POR QUE ESTAN AQUI. «¿No estamos siendo redundantes con el carcaj?», pregunto
el usuario el 23-10-2026. Medido con la vara de L1
(`scripts/mapas_de_mathlib_contra_el_carcaj.py`): a igual volumen una busqueda
lexica sobre estos mapas EMPATA con el carcaj, y aciertan en enunciados
distintos, asi que juntos cubren mas. Y tenian el nombre que le falto al
sistema en las consultas que fallaron: «teorema del punto fijo» ->
`ContractingWith.exists_fixedPoint`, «interpolacion de Lagrange» ->
`Lagrange.interpolate`.

LA REGLA es la que se midio, y vive aqui para que medidor y sistema no tengan
dos copias: un tema entra si TODAS las palabras de contenido de su titulo
estan en la pregunta, o todas menos una cuando el titulo tiene tres o mas; se
ordenan por la fraccion del titulo que aparece, luego por cuantas palabras
casan y por longitud.
"""
from __future__ import annotations

import io
import json
import re
from typing import Optional

#: palabras que no distinguen un tema de otro
VACIAS = frozenset("""of the a an in on for and to its is are with by from at as or be that
this these those theorem theorems lemma proof prove show shows let if then every any all
there exist exists some which such whose it into over under""".split())

#: Un nombre en español solo se protege si dice que es un resultado o lleva un
#: nombre propio: Wikidata da tambien alias como «congruente a», que casaria
#: con cualquier «x es congruente a 3 modulo 5».
_NUCLEOS = frozenset("""teorema lema conjetura ley principio formula desigualdad identidad
regla criterio paradoja axioma hipotesis problema""".split())

_DATOS: Optional[dict] = None
_TEMAS: Optional[list] = None
_ESPANOL: Optional[tuple] = None
_DECLS: Optional[dict] = None


def _cargar() -> dict:
    global _DATOS
    if _DATOS is None:
        try:
            from nucleo.rutas import dato
            _DATOS = json.load(io.open(dato("mapas_de_mathlib.json"), encoding="utf-8"))
        except Exception:                                      # noqa: BLE001
            _DATOS = {}                 # sin el fichero, los mapas callan
    return _DATOS


def disponible() -> bool:
    return bool(_cargar().get("temas"))


def palabras(texto: str) -> set:
    """Las palabras de contenido, normalizadas y en singular."""
    from nucleo.texto import normalizar
    out = set()
    # LA «s» DEL POSESIVO NO ES UNA PALABRA (19-12-2026): «Fatou's lemma» pedía {fatou, s},
    # y «lemma of Fatou» no la tenía
    sin_posesivo = re.sub(r"(?<=\w)['’´`]s\b", "", texto or "")
    for t in re.split(r"[^0-9a-zñ]+", normalizar(sin_posesivo)):
        if len(t) > 3 and t.endswith("s"):
            t = t[:-1]                       # plural: groups -> group
        if t and t not in VACIAS and not t.isdigit():
            out.add(t)
    return out


def _temas() -> list:
    global _TEMAS
    if _TEMAS is None:
        _TEMAS = [(t["titulo"], palabras(t["titulo"]), t["declaraciones"])
                  for t in _cargar().get("temas", [])]
        _TEMAS = [t for t in _TEMAS if t[1]]
    return _TEMAS


def temas_para(texto: str, plazas: int) -> list:
    """[(titulo, [declaraciones])] de los temas que nombra la pregunta.

    Cada declaracion es `{"nombre", "tipo", "modulo"}`.
    """
    q = palabras(texto)
    candidatos = []
    for titulo, t, decls in _temas():
        casan = len(t & q)
        if casan == len(t) or (len(t) >= 3 and casan >= len(t) - 1):
            candidatos.append((casan / len(t), casan, len(t), titulo, decls))
    candidatos.sort(key=lambda c: (-c[0], -c[1], -c[2], c[3]))
    out, vistos = [], set()
    for _f, _c, _n, titulo, decls in candidatos:
        if len(out) >= plazas:
            break
        if titulo in vistos:
            continue
        vistos.add(titulo)
        out.append((titulo, decls))
    return out


def _declaraciones() -> dict:
    global _DECLS
    if _DECLS is None:
        _DECLS = {d["nombre"]: d for t in _cargar().get("temas", [])
                  for d in t["declaraciones"]}
    return _DECLS


def tipo_de(nombre: str) -> str:
    """theorem, def, structure... de una declaracion de los mapas, o ""."""
    return (_declaraciones().get(nombre) or {}).get("tipo", "")


def modulo_de(nombre: str) -> str:
    """El modulo donde se declara un nombre de los mapas, o ""."""
    return (_declaraciones().get(nombre) or {}).get("modulo", "")


def _clave(nombre: str) -> str:
    from nucleo.texto import normalizar
    return " ".join(normalizar(nombre).replace("-", " ").split())


def teoremas_en_espanol() -> tuple:
    """(patron, {nombre normalizado -> titulo en ingles}) de los teoremas con
    nombre en español, el mas largo primero.

    Solo nombres de dos palabras o mas: uno de una sola palabra («Cauchy»)
    casaria con cualquier cosa. Si dos claves de `1000.yaml` comparten nombre
    —`Q180345` y su variante `Q180345X`— manda la que no lleva sufijo.

    UN NOMBRE QUE COMPARTEN DOS TEOREMAS DISTINTOS NO SE SUSTITUYE (19-12-2026). Son 10
    —«teorema de Lagrange», «de Euler», «de Liouville», «de Cauchy», «de Newton»…— y
    ganaba el de codigo de Wikidata menor: «el teorema de Lagrange para grupos finitos»
    le llegaba al modelo como «the Mean value theorem for finite groups». Elegir la
    lectura no le toca a una tabla: se traduce el nombre y la decide el resto de la frase.
    """
    global _ESPANOL
    if _ESPANOL is None:
        ingles, de = {}, {}
        orden = sorted(_cargar().get("teoremas", []),
                       key=lambda t: (not re.fullmatch(r"Q\d+", t["wikidata"]), t["wikidata"]))
        for t in orden:
            for nombre in t.get("es", []):
                de.setdefault(_clave(nombre), set()).add(
                    re.match(r"Q\d+", t["wikidata"]).group(0))
        for t in orden:
            for nombre in t.get("es", []):
                n = _clave(nombre)
                propio = any(c.isupper() for c in nombre[1:])
                if (len(de[n]) == 1 and len(n.split()) >= 2 and len(n) >= 10
                        and (propio or _NUCLEOS & set(n.split()))):
                    ingles.setdefault(n, t["titulo"])
        if not ingles:
            _ESPANOL = (None, {})
        else:
            def letra(c: str) -> str:
                return {"a": "[aáàä]", "e": "[eéèë]", "i": "[iíìï]", "o": "[oóòö]",
                        "u": "[uúùü]", " ": r"[-\s]+"}.get(c, re.escape(c))
            alternativas = sorted(ingles, key=len, reverse=True)
            patron = re.compile(
                r"(?<![\wáéíóúñ])(?:%s)(?![\wáéíóúñ])"
                % "|".join("".join(letra(c) for c in n) for n in alternativas),
                re.I)
            _ESPANOL = (patron, ingles)
    return _ESPANOL


def titulo_en_ingles(nombre_es: str) -> str:
    """El titulo en ingles de un teorema dado su nombre en español, o ""."""
    _p, ingles = teoremas_en_espanol()
    return ingles.get(_clave(nombre_es), "")
