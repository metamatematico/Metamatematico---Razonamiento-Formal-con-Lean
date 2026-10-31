# -*- coding: utf-8 -*-
"""La campaña central: ¿aporta el aparato?, ¿aporta el grafo?

La del 10-09 (Sonnet, 20 enunciados) dio 4, 11 y 12 de 20 para el modelo solo,
el sistema sin vocabulario y el sistema completo. El 25-10 se repitió con
Haiku 5.5 sobre el sistema de octubre, en ficheros propios para no pisar
aquella, y con un suelo más: el código del modelo compilado TAL CUAL con
Mathlib entera, porque `check_code` le cambiaba el `import Mathlib` por la
cabecera estrecha y el suelo sufría los huecos de esa cabecera sin la
reparación que los arregla.
"""
import inspect
import io
import json

import pytest

from nucleo.rutas import dato


def test_el_suelo_tal_cual_entra_como_rama(tmp_path, monkeypatch):
    from scripts import analisis_campana as A
    campana = tmp_path / "campana.json"
    base = tmp_path / "base.json"
    campana.write_text(json.dumps({"filas": [
        {"consulta": "q1", "config": "completo", "veredicto": "LeanResultStatus.SUCCESS"},
    ]}), encoding="utf-8")
    base.write_text(json.dumps({"filas": [
        {"consulta": "q1", "veredicto": "LeanResultStatus.ERROR",
         "veredicto_tal_cual": "LeanResultStatus.SUCCESS"},
    ]}), encoding="utf-8")
    monkeypatch.setattr(A, "CAMPANA", str(campana))
    monkeypatch.setattr(A, "RESPALDO", str(tmp_path / "no_hay.json"))
    monkeypatch.setattr(A, "LINEA_BASE", str(base))
    ramas = {f["config"]: f["veredicto"] for f in A.cargar_filas()}
    assert ramas == {"completo": "LeanResultStatus.SUCCESS",
                     "modelo-solo": "LeanResultStatus.ERROR",
                     "modelo-solo-tal-cual": "LeanResultStatus.SUCCESS"}


def test_el_analisis_de_septiembre_sigue_igual(tmp_path, monkeypatch):
    """Las opciones nuevas no cambian lo que el análisis de siempre lee."""
    from scripts import analisis_campana as A
    if not dato("campana_de_grabacion.json").exists():
        pytest.skip("falta la campaña del 10-09")
    salida = tmp_path / "analisis.json"
    monkeypatch.setattr(A, "SALIDA", str(salida))
    assert A.main() == 0
    rama = json.load(io.open(salida, encoding="utf-8"))["por_rama"]
    assert (rama["modelo-solo"]["verifica"], rama["sin-vocabulario"]["verifica"],
            rama["completo"]["verifica"]) == (4, 11, 12)


def test_una_tanda_nueva_no_pisa_la_vieja():
    """La campaña y el suelo escriben donde se les dice, y la campaña puede
    grabar fuera del corpus de las 66 formalizaciones."""
    from scripts import campana_de_grabacion as C
    from scripts import linea_base_llm as L
    assert {"salida", "grabaciones"} <= set(inspect.signature(C.main).parameters)
    assert "salida" in inspect.signature(L.main).parameters


def test_la_campana_y_el_suelo_leen_el_banco():
    """Con 20 casos la potencia no llega (26-10-2026): las dos leen el mismo
    banco y graban el id de cada consulta, para casar por id y no por orden;
    `desde` deja correr solo lo que el banco ha crecido."""
    from scripts import campana_de_grabacion as C
    from scripts import linea_base_llm as L
    assert {"banco", "desde"} <= set(inspect.signature(C.main).parameters)
    assert {"banco", "n_casos", "desde"} <= set(inspect.signature(L.main).parameters)


def test_la_mitad_b_corre_lo_que_a_no_corrio():
    from scripts import tanda_de_la_transicion as T
    a, b = (dict(T.comandos(m)) for m in "AB")
    campana_a, campana_b = a["A-campana"], b["B-campana"]
    assert campana_a[campana_a.index("--desde") + 1] == "0"
    assert campana_a[campana_a.index("--casos") + 1] == str(T.EN_A)
    assert campana_b[campana_b.index("--desde") + 1] == str(T.EN_A)
    assert "--casos" not in campana_b                      # todo lo que falte
    # cada mitad en sus ficheros, y nada gasta sin que lo pida quien lo corre
    assert campana_a[campana_a.index("--salida") + 1] != campana_b[campana_b.index("--salida") + 1]
    assert all("--ejecutar" not in args for args in list(a.values()) + list(b.values()))
    # y volver a lanzar la tanda corre solo lo que falta
    assert all("--reanudar" in args for args in list(a.values()) + list(b.values()))
    # el suelo primero: si el saldo se acaba en la campaña, lo hecho ya se parea
    assert [n for n, _ in T.comandos("A")] == ["A-suelo", "A-campana"]
    solo = dict(T.comandos("A", ("completo",)))["A-campana"]
    assert solo[solo.index("--configs") + 1] == "completo"


def test_b_se_traduce_barato_y_cada_consulta_dice_quien_la_tradujo():
    """Con el presupuesto casi nulo (27-10-2026) B se traduce con el modelo de
    la tanda, no con el Opus del 18-10: la mezcla de métodos queda anotada."""
    from scripts import banco_de_la_transicion as B
    from scripts import tanda_de_la_transicion as T
    assert T.TRADUCIR_B[-2:] == ["--modelo", T.MODELO]
    banco = [{"id": "caso-01", "fuente": "campaña"},
             {"id": "Rudin|viejo", "fuente": "Rudin"},
             {"id": "Artin|nuevo", "fuente": "Artin"}]
    previo = {"traduccion": "claude-opus-5", "consultas": [{"id": "Rudin|viejo"}]}
    cuenta = B.traductores(banco, previo, {"Artin|nuevo"}, T.MODELO, "claude-opus-5")
    assert [c["traductor"] for c in banco] == ["", "claude-opus-5", T.MODELO]
    assert cuenta == {"claude-opus-5": 1, T.MODELO: 1}
    # y un banco ya anotado conserva lo que decía cada consulta
    assert B.traductores([dict(banco[2])], {"traduccion": cuenta, "consultas": banco},
                         set(), "otro", "claude-opus-5") == {T.MODELO: 1}
    # lo que junta R con B sale con su nombre, y el de A no cambia
    assert T.sufijo("RB") == "_rb_2026-10-27"
    assert T.sufijo("A") == "_a_2026-10-26"


def test_la_repeticion_de_a_no_pisa_a_ni_paga_otra_vez_su_suelo():
    """R repite completo con la reparación arreglada (27-10-2026): en sus
    ficheros, contra el suelo de A, que ya está pagado y no se vuelve a correr;
    el censo y el análisis de A conservan su nombre."""
    from scripts import analisis_del_banco as AB
    from scripts import censo_de_la_transicion as C
    from scripts import tanda_de_la_transicion as T
    pasos = dict(T.comandos("R", ("completo",)))
    assert list(pasos) == ["R-campana"]
    campana = pasos["R-campana"]
    assert campana[campana.index("--salida") + 1] != str(T.MITADES["A"]["campana"])
    assert campana[campana.index("--grabaciones") + 1] != str(T.MITADES["A"]["grabaciones"])
    assert campana[campana.index("--casos") + 1] == str(T.EN_A)
    assert T.MITADES["R"]["suelo"] == T.MITADES["A"]["suelo"]
    assert C.salida_del_banco("A").name == "censo_del_banco_a_2026-10-26.json"
    assert AB.salida_de("AB").name == "analisis_del_banco_2026-10-26.json"
    assert C.salida_del_banco("R") != C.salida_del_banco("A")
    assert AB.salida_de("R") != AB.salida_de("A")


def test_reanudar_deja_lo_pagado_y_corre_lo_que_falta(tmp_path, capsys):
    """El 26-10 el saldo se acabó en la consulta 77 de A: las filas sin error
    se quedan, las que fallaron se repiten, y solo con el mismo modelo."""
    import asyncio
    from scripts import campana_de_grabacion as C
    from scripts import linea_base_llm as L
    m = "claude-haiku-5-5"
    sin_saldo = "BadRequestError: Your credit balance is too low"
    campana, suelo = tmp_path / "c.json", tmp_path / "s.json"
    campana.write_text(json.dumps({"modelo": m, "banco": "", "filas": [
        {"id": "caso-01", "config": "completo", "veredicto": "LeanResultStatus.SUCCESS",
         "error": None},
        {"id": "caso-02", "config": "completo", "veredicto": "", "error": sin_saldo}]}),
        encoding="utf-8")
    suelo.write_text(json.dumps({"modelo": m, "banco": "", "filas": [
        {"id": "caso-01", "veredicto": "", "veredicto_tal_cual": "", "error": None},
        {"id": "caso-02", "veredicto": "", "veredicto_tal_cual": "", "error": sin_saldo}]}),
        encoding="utf-8")
    assert asyncio.run(C.main(3, ("completo", "sin-reparacion"), False, 1.0, m,
                              str(campana), reanudar=True)) == 0
    out = capsys.readouterr().out
    assert "completo 2, sin-reparacion 3" in out and "1 filas sin error se quedan" in out
    assert asyncio.run(C.main(3, ("completo",), False, 1.0, "claude-sonnet-5",
                              str(campana), reanudar=True)) == 1
    assert asyncio.run(L.main(False, m, 1.0, str(suelo), "", 3, 0, True)) == 0
    assert "1 filas sin error se quedan" in capsys.readouterr().out
    # y una reanudación sin nada que correr no reescribe la tanda: dejaba
    # `gastado_esta_tanda` en 0 sobre la que sí gastó (27-10-2026)
    assert "if filas or not hechas:" in inspect.getsource(C.main)


def test_el_suelo_piensa_con_los_tokens_del_sistema():
    """El suelo pedía 2048 y el sistema 4096, y con el pensamiento adaptativo
    lo pensado cuenta contra el tope: en A cortó 34 de 123 respuestas del suelo,
    que contaron como fallos del modelo (27-10-2026)."""
    from scripts import campana_de_grabacion as C
    from scripts import linea_base_llm as L
    assert "max_tokens=%d" % L.MAX_TOKENS in inspect.getsource(C)
    assert inspect.signature(L.main).parameters["max_tokens"].default == L.MAX_TOKENS


def test_lo_que_corto_el_tope_se_reconoce():
    from scripts import linea_base_llm as L
    # las de antes del 27-10, por lo que deja el corte
    assert L.cortada({"codigo": "", "error": None})                  # pensaba
    assert L.cortada({"codigo": "```lean\ntheorem t : 1 = 1 := b"})  # escribía
    assert not L.cortada({"codigo": "theorem t : 1 = 1 := rfl"})
    assert not L.cortada({"codigo": "```lean\ntheorem t : 1 = 1 := rfl\n```"})
    assert not L.cortada({"codigo": "", "error": "APIError: 529"})   # eso es otra cosa
    # las nuevas, por sus tokens
    assert L.cortada({"codigo": "theorem t", "tokens_salida": 4096, "max_tokens": 4096})
    assert not L.cortada({"codigo": "", "tokens_salida": 3000, "max_tokens": 4096})


def test_repetir_las_cortadas_no_pisa_el_suelo(tmp_path, capsys):
    import asyncio
    from scripts import linea_base_llm as L
    m = "claude-haiku-5-5"
    suelo, nuevo = tmp_path / "s.json", tmp_path / "n.json"
    suelo.write_text(json.dumps({"modelo": m, "banco": "", "gastado": 0.08, "filas": [
        {"id": "caso-01", "codigo": "theorem t : 1 = 1 := rfl", "error": None},
        {"id": "caso-02", "codigo": "", "error": None},
        {"id": "caso-03", "codigo": "```lean\ntheorem", "error": None}]}), encoding="utf-8")
    assert asyncio.run(L.main(False, m, 1.0, str(suelo), "", 3, repetir=str(suelo))) == 1
    assert asyncio.run(L.main(False, m, 1.0, str(nuevo), "", 3, repetir=str(suelo))) == 0
    out = capsys.readouterr().out
    assert "2 que cortó el tope · corren 2 · se quedan 1" in out
    assert "4096 tokens de salida" in out and not nuevo.exists()
    # y al reanudar la repetición, lo ya repetido no se paga otra vez, salvo lo
    # que salió más corto que el tope viejo
    nuevo.write_text(json.dumps({"modelo": m, "banco": "", "filas": [
        {"id": "caso-02", "codigo": "theorem t", "max_tokens": 4096, "tokens_salida": 3000,
         "error": None},
        {"id": "caso-03", "codigo": "theorem t", "max_tokens": 4096, "tokens_salida": 1200,
         "error": None}]}),
        encoding="utf-8")
    assert asyncio.run(L.main(False, m, 1.0, str(nuevo), "", 3, reanudar=True,
                              repetir=str(suelo))) == 0
    assert "corren 1 · se quedan 2" in capsys.readouterr().out


def test_una_repeticion_corta_no_es_la_respuesta_cortada(tmp_path, monkeypatch):
    """Una respuesta que cortó el tope de 2048 era larga; si al repetirla sale
    más corta, es otro intento, que las demás consultas no tuvieron: se pide
    otra vez, hasta INTENTOS (27-10-2026; en A, 9 de 34, y verificaron dos)."""
    import asyncio
    from types import SimpleNamespace
    from nucleo.lean import client as lean_client
    from nucleo.llm import client as llm_client
    from scripts import campana_de_grabacion as C
    from scripts import linea_base_llm as L
    from scripts import restos_con_mathlib_entera as RM
    assert L.corta({"tokens_salida": 1066}) and not L.corta({"tokens_salida": 2500})
    assert not L.corta({"tokens_salida": 900, "descartadas": [900] * (L.INTENTOS - 1)})
    tokens = {C.CASOS[1]: [1000, 1500, 3000], C.CASOS[2]: [900] * L.INTENTOS}

    class LLMFalso:
        def __init__(self, config):
            self.config = config

        async def generate(self, prompt, system=None, context=None, stream=False,
                           sin_historial=False):
            q = next(c for c in tokens if c in prompt)
            return SimpleNamespace(content="```lean\ntheorem t : 1 = 1 := rfl\n```",
                                   usage={"output_tokens": tokens[q].pop(0)})

    class LeanFalso:
        async def check_code(self, codigo):
            return SimpleNamespace(status="LeanResultStatus.ERROR")

    monkeypatch.setattr(llm_client, "LLMClient", LLMFalso)
    monkeypatch.setattr(lean_client, "LeanClient", LeanFalso)
    monkeypatch.setattr(RM, "compilar", lambda codigo: ("ERROR", [], 0.0))
    # `libro` cambia la ruta del contador para todo el proceso: se devuelve al
    # acabar, o los tests del coste leen un libro y el contador escribe en otro
    from nucleo.llm import contador
    monkeypatch.setattr(contador, "RUTA", contador.RUTA)
    for k, v in (("_por_modelo", {}), ("_pendiente", {}), ("_cargado", False)):
        monkeypatch.setattr(contador.Contador, k, v)
    monkeypatch.setattr(L, "_cargar_clave", lambda: True)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "falsa")
    m = "claude-haiku-5-5"
    suelo, nuevo = tmp_path / "s.json", tmp_path / "n.json"
    suelo.write_text(json.dumps({"modelo": m, "banco": "", "gastado": 0.0, "filas": [
        {"id": "caso-01", "codigo": "theorem t : 1 = 1 := rfl", "veredicto": "",
         "veredicto_tal_cual": "", "error": None},
        {"id": "caso-02", "codigo": "", "error": None},
        {"id": "caso-03", "codigo": "```lean\ntheorem", "error": None}]}), encoding="utf-8")
    assert asyncio.run(L.main(True, m, 1.0, str(nuevo), "", 3, repetir=str(suelo),
                              libro=str(tmp_path / "libro.json"))) == 0
    filas = {f["id"]: f for f in json.load(io.open(nuevo, encoding="utf-8"))["filas"]}
    assert "descartadas" not in filas["caso-01"]                      # acabó sola
    assert (filas["caso-02"]["descartadas"], filas["caso-02"]["tokens_salida"]) == ([1000, 1500], 3000)
    assert filas["caso-02"]["larga"]
    # sin intentos por gastar se queda la última, y dice que es corta
    assert len(filas["caso-03"]["descartadas"]) == L.INTENTOS - 1 and not filas["caso-03"]["larga"]


def test_las_consultas_rotas_en_la_fuente_no_se_comparan(tmp_path, monkeypatch):
    """ProofNet trae «Let» como enunciado de Putnam 2014 A5 (27-10-2026): las
    dos ramas recibían media frase. Siguen en el banco, para que no se muevan
    las posiciones de B, y ni la tanda ni la comparación simétrica las cuentan."""
    from scripts import banco_de_la_transicion as B
    from scripts import comparacion_simetrica as S
    from scripts import tanda_de_la_transicion as T
    assert "Putnam|exercise_2014_a5" in B.ROTAS
    rota, buena = sorted(B.ROTAS)[0], "Rudin|1"
    monkeypatch.setattr(B, "leer", lambda ruta=None: [{"id": rota, "es": "Sea"},
                                                      {"id": buena, "es": "Demuestra algo"}])
    campana, suelo = tmp_path / "c.json", tmp_path / "s.json"
    campana.write_text(json.dumps({"modelo": "m", "filas": [
        {"id": i, "config": "completo", "veredicto": "", "codigo": "", "error": None}
        for i in (rota, buena)]}), encoding="utf-8")
    suelo.write_text(json.dumps({"modelo": "m", "filas": [
        {"id": i, "veredicto": "", "veredicto_tal_cual": "", "codigo": "", "error": None}
        for i in (rota, buena)]}), encoding="utf-8")
    monkeypatch.setattr(T, "MITADES", {"X": {"campana": campana, "suelo": suelo,
                                             "grabaciones": tmp_path / "no_hay.jsonl"}})
    assert T.cargar("X")["ids"] == [buena]
    monkeypatch.setattr(S, "compilar", lambda cods, ruta=None: {})
    monkeypatch.setattr(S, "sembrar", lambda consultas, semillas=None: {})
    s = S.analizar(str(campana), str(suelo), salida=str(tmp_path / "salida.json"),
                   ruta_juicios=str(tmp_path / "juicios.json"))
    assert list(s["detalle"]) == [buena]
    # y R con B: varias campañas y varios suelos, siempre que sean del mismo grafo
    otra = tmp_path / "c2.json"
    otra.write_text(json.dumps({"grafo": {"hash": "otro"}, "filas": [
        {"id": "Artin|2", "config": "completo", "codigo": "C", "error": None}]}),
        encoding="utf-8")
    assert ("completo", "Artin|2") in S.codigos([campana, otra], [suelo])
    with pytest.raises(SystemExit):
        S.grafo_de([campana, otra])


def test_la_revision_a_mano_se_coteja_con_el_juez(tmp_path):
    """La muestra de 20 sale sin el dictamen del juez (27-10-2026); lo que el
    usuario marque, F o I, se compara con él."""
    from scripts import fidelidad_del_banco as F
    muestra, salida = tmp_path / "m.md", tmp_path / "f.json"
    F.escribir_muestra([{"n": k, "id": "Rudin|%d" % k, "consulta": "q", "enunciado": "e"}
                        for k in (1, 2, 3)], ruta=muestra)
    texto = muestra.read_text(encoding="utf-8").split("Tu juicio: ")
    muestra.write_text(texto[0] + "Tu juicio: F" + texto[1] + "Tu juicio: i, es la negación"
                       + texto[2] + "Tu juicio: " + texto[3], encoding="utf-8")
    salida.write_text(json.dumps({"muestra_para_revisar": [
        {"n": 1, "id": "Rudin|1", "juez": True}, {"n": 2, "id": "Rudin|2", "juez": True},
        {"n": 3, "id": "Rudin|3", "juez": False}]}), encoding="utf-8")
    c = F.cotejar(muestra, salida)
    assert (c["marcadas"], c["de"], c["de_acuerdo"]) == (2, 3, 1)
    assert c["desacuerdos"] == [{"n": 2, "id": "Rudin|2", "usuario": False, "juez": True,
                                 "nota": "es la negación"}]


def test_las_mitades_se_comparan_con_el_suelo_sin_cortar():
    """El suelo de A, R y B es el de 4096 tokens, como el sistema: ninguna de
    sus respuestas se quedó cortada por un tope menor (27-10-2026)."""
    from scripts import linea_base_llm as L
    from scripts import tanda_de_la_transicion as T
    assert T.MITADES["A"]["suelo"] == T.MITADES["R"]["suelo"] == T.SUELO_A
    assert T.MITADES["B"]["suelo"] == T.SUELO_B
    for ruta, n in ((T.SUELO_A, T.EN_A), (T.SUELO_B, 271)):
        if not ruta.exists():
            continue
        d = json.load(io.open(ruta, encoding="utf-8"))
        assert d["max_tokens"] == L.MAX_TOKENS and len(d["filas"]) == n
        assert not [f["id"] for f in d["filas"]
                    if L.cortada(f) and f.get("max_tokens") != L.MAX_TOKENS]


def test_la_puerta_entre_a_y_b():
    """B solo vale si se puede sumar a A."""
    from scripts import tanda_de_la_transicion as T
    ids = ["caso-01", "Rudin|1"]
    campana = {"filas": [{"id": i, "config": r, "veredicto": "LeanResultStatus.ERROR",
                          "error": None} for r in T.RAMAS for i in ids]}
    suelo = {"filas": [{"id": i, "codigo": "theorem t : True := trivial", "error": None}
                       for i in ids]}
    assert T.puerta_de_la_mitad(ids, campana, suelo) == []
    # el tope la cortó
    corta = {"filas": campana["filas"][:-1]}
    assert T.puerta_de_la_mitad(ids, corta, suelo) == ["sin-reparacion: 1 de 2 consultas"]
    # el instrumento roto que no protesta: veredictos vacíos
    vacia = {"filas": [dict(f, veredicto="") for f in campana["filas"]]}
    assert len(T.puerta_de_la_mitad(ids, vacia, suelo)) == len(T.RAMAS)
    # excepciones de más
    rota = {"filas": [dict(f, error="APIError: 529") for f in suelo["filas"]]}
    assert T.puerta_de_la_mitad(ids, campana, rota) == ["2 de 6 filas son excepciones"]
    # sin la rama sin reparación, que no se corrió, no le falta nada
    solo = {"filas": [f for f in campana["filas"] if f["config"] == "completo"]}
    assert T.puerta_de_la_mitad(ids, solo, suelo, ("completo",)) == []
    # y el banco traducido tiene que empezar por A
    banco = [{"id": i} for i in ids + ["Pugh|3"]]
    assert T.puerta_del_banco(ids, banco) == []
    assert T.puerta_del_banco(ids, banco[::-1]) != []
    assert T.puerta_del_banco(ids, banco[:2]) == ["la traducción no añadió ninguna consulta"]


def _tanda_de_juguete(tmp_path, monkeypatch, sin_reparacion=True):
    """Tres consultas en la mitad A; la B sin correr. Sin `sin_reparacion`, esa
    rama solo tiene la fila con la que el saldo la cortó (26-10-2026)."""
    from scripts import tanda_de_la_transicion as T
    ids = ["caso-01", "Rudin|1", "Pugh|3"]
    banco = tmp_path / "banco.json"
    banco.write_text(json.dumps({"consultas": [
        {"id": i, "fuente": i.split("|")[0] if "|" in i else "campaña", "es": "Demuestra %s" % i,
         "en": ""} for i in ids]}), encoding="utf-8")
    t = "theorem t (n : Nat) : n = n := rfl"
    debil = "theorem t (n : Nat) (h : False) : n = n := rfl"
    ok, mal = "LeanResultStatus.SUCCESS", "LeanResultStatus.ERROR"
    verdictos = {"completo": [ok, ok, mal], "sin-reparacion": [ok, mal, mal]}
    camp = {"modelo": "m", "grafo": {"nodos": 1, "morfismos": 0, "hash": "x"}, "filas": [
        {"id": i, "config": r, "veredicto": verdictos[r][k], "seg": 1.0, "error": None,
         "codigo": debil if (r, i) == ("completo", "Rudin|1") else t}
        for r in T.RAMAS for k, i in enumerate(ids)
        if sin_reparacion or r == "completo"]}
    if not sin_reparacion:
        camp["filas"].append({"id": ids[0], "config": "sin-reparacion", "veredicto": "",
                              "seg": 1.2, "codigo": "",
                              "error": "BadRequestError: Your credit balance is too low"})
    suelo = {"modelo": "m", "filas": [
        {"id": i, "veredicto": mal, "veredicto_tal_cual": v, "codigo": t, "seg": 2.0, "error": None}
        for i, v in zip(ids, [ok, mal, mal])]}
    grab = [{"id": i, "config": r, "consulta": "Prove %s" % i, "codigo": t, "skills": []}
            for r in T.RAMAS for i in ids if (r, i) != ("sin-reparacion", "Pugh|3")
            and (sin_reparacion or r == "completo")]
    rutas = {"campana": tmp_path / "c.json", "suelo": tmp_path / "s.json",
             "grabaciones": tmp_path / "g.jsonl"}
    rutas["campana"].write_text(json.dumps(camp), encoding="utf-8")
    rutas["suelo"].write_text(json.dumps(suelo), encoding="utf-8")
    rutas["grabaciones"].write_text("\n".join(json.dumps(x) for x in grab) + "\n{\"a medio",
                                    encoding="utf-8")
    monkeypatch.setattr(T, "BANCO", banco)
    monkeypatch.setattr(T, "MITADES", {
        "A": dict(T.MITADES["A"], **rutas),
        "B": dict(T.MITADES["B"], campana=tmp_path / "no.json", suelo=tmp_path / "no.json",
                  grabaciones=tmp_path / "no.jsonl")})
    return T, ids


def test_la_tanda_se_casa_por_id(tmp_path, monkeypatch):
    T, ids = _tanda_de_juguete(tmp_path, monkeypatch)
    d = T.cargar()
    assert d["ids"] == ids and list(d["grafos"]) == ["A"]
    assert "Pugh|3" not in d["grabadas"]["sin-reparacion"]       # no se inventa
    assert d["ramas"]["completo"]["Rudin|1"]["veredicto"].endswith("SUCCESS")


def test_el_analisis_del_banco_parea_y_mira_el_enunciado(tmp_path, monkeypatch):
    T, ids = _tanda_de_juguete(tmp_path, monkeypatch)
    from scripts import analisis_del_banco as A
    from scripts import censo_de_la_transicion as C
    monkeypatch.setattr(C, "salida_del_banco", lambda mitades="AB": tmp_path / "no_hay.json")
    s = A.analizar("A")
    assert s["consultas"] == 3 and "primera_formalizacion" not in s
    assert s["por_rama"]["completo"]["verifica"] == 2
    assert s["por_rama"]["modelo-solo-tal-cual"]["verifica"] == 1
    p = s["pares"]["completo_vs_suelo_tal_cual"]
    assert (p["rescata"], p["rompe"], p["ids_rescata"]) == (1, 0, ["Rudin|1"])
    assert s["pares"]["completo_vs_sin_reparacion"]["rescata"] == 1
    ig = s["integridad"]
    # el éxito de completo en Rudin|1 trae una hipótesis que la primera no tenía
    assert ig["exito_con_el_enunciado_cambiado"] == {"completo": ["Rudin|1"], "sin-reparacion": []}
    assert ig["sin_primera_formalizacion_grabada"]["sin-reparacion"] == ["Pugh|3"]
    assert s["por_grupo"]["ProofNet"]["n"] == 2
    # cualificar un nombre no cambia el enunciado
    assert A.enunciado("theorem a (p : Nat) (h : Prime p) : p = p := rfl") == \
        A.enunciado("theorem a (p : Nat) (h : Nat.Prime p) : p = p := by rfl")
    assert A.wilson(0, 10)[0] == 0.0 and A.wilson(10, 10)[1] == 1.0


def test_un_verificado_sin_teorema_no_cuenta():
    """El 27-10 el verificador dio SUCCESS a ficheros con solo imports: el
    modelo había agotado sus tokens sin escribir nada. Sin teorema no hay éxito."""
    from scripts import analisis_del_banco as A
    vacio = "import Mathlib\nopen Real\nset_option relaxedAutoImplicit false\n"
    assert not A.tiene_teorema(vacio)
    assert not A.tiene_teorema("noncomputable def f : ℕ → ℕ := id")
    assert not A.tiene_teorema("-- theorem en un comentario\nimport Mathlib")
    assert A.tiene_teorema("theorem t : True := trivial")
    assert A.tiene_teorema("@[simp] lemma l : 1 = 1 := rfl")
    d = {"ids": ["x", "y"], "corridas": ("completo",),
         "suelo": {i: {"veredicto": "", "veredicto_tal_cual": ""} for i in ("x", "y")},
         "ramas": {"completo": {"x": {"veredicto": "LeanResultStatus.SUCCESS", "codigo": vacio},
                                "y": {"veredicto": "LeanResultStatus.SUCCESS",
                                      "codigo": "theorem t : True := trivial"}}}}
    v = A.lecturas(d)
    assert v["x"]["completo"] == "SIN TEOREMA" and A.exito(v["y"]["completo"])


def test_la_comparacion_simetrica_mide_igual_las_dos_ramas(tmp_path, monkeypatch):
    """27-10-2026: las dos ramas compiladas tal cual con Mathlib entera, con un
    teorema, los tres axiomas de Lean y fieles; lo ya compilado y lo ya
    juzgado no se repite. Y desde el 30-10, también contra una rama de campaña."""
    from scripts import comparacion_simetrica as S
    tres = ["Classical.choice", "Quot.sound", "propext"]
    ok = {"estado": "SUCCESS", "axiomas": tres}
    assert S.verificada(ok) and not S.verificada(dict(ok, axiomas=tres + ["Mio.trampa"]))
    assert S.lectura(None, None) == "SIN CÓDIGO"
    assert S.lectura({"estado": "SIN ELABORAR", "axiomas": []}, None) == "SIN ELABORAR"
    assert S.lectura(dict(ok, axiomas=["Mio.trampa"]), {"fiel": True}) == "OTROS AXIOMAS"
    assert S.lectura(ok, None) == "SIN JUZGAR"
    assert S.lectura(ok, {"fiel": False}) == "INFIEL" and S.lectura(ok, {"fiel": True}) == "SUCCESS"
    # se compila cada rama una vez, y nada de lo que ya está
    llamadas = []
    monkeypatch.setattr(S.R, "con_mathlib_entera",
                        lambda cods: llamadas.append(list(cods)) or [ok for _ in cods])
    cache = tmp_path / "compilados.json"
    cods = {("completo", "x"): "A", ("modelo-solo", "x"): "B", ("modelo-solo", "y"): ""}
    assert set(S.compilar(cods, cache)) == {S.huella("A"), S.huella("B")}
    S.compilar(cods, cache)
    assert llamadas == [["A"], ["B"]]
    # lo juzgado se reconoce por la consulta y el código que vio el juez
    campana, suelo, semilla = (tmp_path / n for n in ("c.json", "s.json", "f.json"))
    campana.write_text(json.dumps({"filas": [{"id": "x", "config": "completo", "codigo": "A"}]}),
                       encoding="utf-8")
    suelo.write_text(json.dumps({"filas": [{"id": "x", "codigo": "B"}]}), encoding="utf-8")
    semilla.write_text(json.dumps({"campana": str(campana), "suelo": str(suelo), "juicios": [
        {"rama": "modelo-solo", "id": "x", "fiel": False, "motivo": "otra cosa"},
        {"rama": "completo", "id": "x", "fiel": None, "motivo": "sin dictamen"}]}),
        encoding="utf-8")
    j = S.sembrar({"x": "la consulta"}, (str(semilla), str(tmp_path / "no_hay.json")))
    assert list(j) == [S.huella("la consulta", "B")] and not j[S.huella("la consulta", "B")]["fiel"]
    # y se parea por consulta, en todo el banco y por grupos
    v = {"caso-01": {"completo": "SUCCESS", "modelo-solo": "INFIEL"},
         "Rudin|1": {"completo": "SUCCESS", "modelo-solo": "SUCCESS"},
         "Rudin|2": {"completo": "SIN JUZGAR", "modelo-solo": "ERROR"}}
    c = S.comparar(list(v), v)
    assert (c["todas"]["completo"]["verifica"], c["todas"]["modelo-solo"]["verifica"]) == (2, 1)
    assert (c["todas"]["rescata"], c["todas"]["rompe"]) == (1, 0)
    assert c["ProofNet"]["n"] == 2 and c["campana"]["ids_rescata"] == ["caso-01"]
    # contra una rama de campaña: de lo que va en `suelo` solo cuentan sus
    # filas, y se parea con ella y no con el suelo
    otra = tmp_path / "sin_vocabulario.json"
    otra.write_text(json.dumps({"filas": [{"id": "x", "config": "sin-vocabulario", "codigo": "C"},
                                          {"id": "x", "config": "completo", "codigo": "Z"}]}),
                    encoding="utf-8")
    assert S.codigos(str(campana), str(otra), "sin-vocabulario") == {
        ("completo", "x"): "A", ("sin-vocabulario", "x"): "C"}
    c = S.comparar(["x"], {"x": {"completo": "SUCCESS", "sin-vocabulario": "INFIEL"}},
                   "sin-vocabulario")
    assert c["todas"]["sin-vocabulario"]["verifica"] == 0 and c["todas"]["rescata"] == 1


def test_la_curacion_del_29_10_no_mueve_la_transicion():
    """30-10-2026: el grafo curado («ampliar los que hay») contra el anterior,
    los dos contra el mismo suelo y medidos igual. El sistema sigue batiendo al
    modelo solo (153 frente a 122, p = 0,001), y la curación —con el
    emparejador del 28-10— no se distingue de no curar: gana 23 consultas y
    pierde 24. Si al volver a medir cambia, esto falla hasta que se diga."""
    rutas = [dato("comparacion_simetrica_banco_%s.json" % m) for m in ("curado_2026-10-29", "rb_2026-10-27")]
    if not all(p.exists() for p in rutas):
        pytest.skip("faltan las comparaciones simétricas")
    n, v = (json.load(io.open(p, encoding="utf-8")) for p in rutas)
    assert n["suelo"] == v["suelo"] and n["grafo"]["hash"] != v["grafo"]["hash"]
    t = n["comparacion"]["todas"]
    assert (t["n"], t["completo"]["verifica"], t["modelo-solo"]["verifica"]) == (392, 153, 122)
    assert t["p_mcnemar"] < 0.01 and not n["por_juzgar"]
    ok = lambda d, i: d["detalle"][i]["completo"] == "SUCCESS"            # noqa: E731
    ids = [i for i in n["detalle"] if i in v["detalle"]]
    assert all(n["detalle"][i]["modelo-solo"] == v["detalle"][i]["modelo-solo"] for i in ids)
    gana = sum(ok(n, i) and not ok(v, i) for i in ids)
    pierde = sum(ok(v, i) and not ok(n, i) for i in ids)
    assert (len(ids), gana, pierde) == (392, 23, 24)


def test_sin_la_rama_sin_reparacion_se_analiza_lo_que_hay(tmp_path, monkeypatch):
    """Con el presupuesto casi nulo (27-10-2026) A se termina sin la rama sin
    reparación: la fila de error que dejó el saldo no cuenta como rama."""
    T, ids = _tanda_de_juguete(tmp_path, monkeypatch, sin_reparacion=False)
    from scripts import analisis_del_banco as A
    from scripts import censo_de_la_transicion as C
    d = T.cargar("A")
    assert d["corridas"] == ("completo",) and d["ids"] == ids
    assert d["descartadas"]["sin-reparacion"] == 1
    monkeypatch.setattr(C, "salida_del_banco", lambda mitades="AB": tmp_path / "no_hay.json")
    s = A.analizar("A")
    assert set(s["por_rama"]) == {"modelo-solo", "modelo-solo-tal-cual", "completo"}
    assert set(s["pares"]) == {"completo_vs_suelo_tal_cual",
                               "suelo_tal_cual_vs_suelo_por_el_sistema"}
    assert C.fuente_del_banco("A")["censadas"] == ("modelo-solo", "completo")


def test_el_censo_lee_la_tanda_del_banco(tmp_path, monkeypatch):
    """La primera formalización que no se grabó entra vacía: no se inventa."""
    T, ids = _tanda_de_juguete(tmp_path, monkeypatch)
    from scripts import censo_de_la_transicion as C
    f = C.fuente_del_banco("A")
    assert f["ids"] == ids and f["censadas"] == ("modelo-solo",) + T.RAMAS
    assert f["ramas"]["sin-reparacion"][0][2] == "" and f["grabadas"]["sin-reparacion"][2] is None
    assert f["suelo_tal_cual"][0].endswith("SUCCESS") and f["previos"] is None


def test_la_traduccion_guarda_cada_lote_y_reintenta_una_vez(tmp_path, monkeypatch):
    """Un lote mal formado se pide otra vez; si vuelve mal, se para sin
    llevarse los lotes buenos, que ya están guardados (26-10-2026)."""
    import asyncio
    import types
    from scripts import traductor_local_contra_claude as T
    respuestas = ["no es una lista", json.dumps(["es %d" % i for i in range(20)]),
                  "[]", json.dumps(["solo uno"])]

    class Falso:
        async def generate(self, *a, **k):
            return types.SimpleNamespace(content=respuestas.pop(0))

    monkeypatch.setattr(T, "BANCO_ES", tmp_path / "es.json")
    monkeypatch.setattr(T, "_cliente", lambda modelo: Falso())
    filas = [("L|%d" % i, "Prove %d." % i, "f") for i in range(25)]
    with pytest.raises(SystemExit):
        asyncio.run(T._banco_es(filas))
    guardado = json.load(io.open(tmp_path / "es.json", encoding="utf-8"))
    assert len(guardado) == 20 and guardado["L|0"] == "es 0" and not respuestas


def test_la_tanda_de_haiku_dice_de_donde_sale():
    p = dato("analisis_campana_haiku_2026-10-25.json")
    if not p.exists():
        pytest.skip("falta la tanda del 25-10")
    d = json.load(io.open(p, encoding="utf-8"))
    assert d.get("grafo", {}).get("hash")
    assert set(d["fuentes"]["modelos"].values()) == {"claude-haiku-5-5"}
    assert "completo_vs_modelo_solo_tal_cual" in d


def test_la_grabacion_traducida_casa_por_orden(tmp_path, monkeypatch):
    """La grabación guarda la consulta que le llega al Núcleo, ya traducida;
    la campaña, la original. Sin casar por orden, «[mismo codigo]» no salía."""
    from scripts import analisis_campana as A
    grab = tmp_path / "g.jsonl"
    grab.write_text("\n".join(json.dumps(x) for x in [
        {"consulta": "Proves A", "config": "completo", "codigo": "theorem a : True := trivial"},
        {"consulta": "Proves B", "config": "completo", "codigo": "theorem b : True := trivial"},
        {"consulta": "Proves A", "config": "sin-vocabulario", "codigo": "theorem a : True := trivial"},
        {"consulta": "Proves B", "config": "sin-vocabulario", "codigo": "theorem c : True := trivial"},
    ]), encoding="utf-8")
    monkeypatch.setattr(A, "GRABACIONES", str(grab))
    filas = [{"consulta": q, "config": c} for c in ("completo", "sin-vocabulario")
             for q in ("Demuestra A", "Demuestra B")]
    h = A.huellas_por_config(filas)
    assert h["Demuestra A"]["completo"] == h["Demuestra A"]["sin-vocabulario"]
    assert h["Demuestra B"]["completo"] != h["Demuestra B"]["sin-vocabulario"]
    # la rama cuyas listas no tienen la misma longitud no se adivina; la otra, sí
    h = A.huellas_por_config(filas[:1] + filas[2:])
    assert "completo" not in h.get("Demuestra A", {})
    assert h["Demuestra A"]["sin-vocabulario"]


def test_el_nombre_del_teorema_sin_sus_universos():
    from scripts.ramas_con_mathlib_entera import nombres_de_teoremas
    cuerpo = ("theorem vector_space_has_basis.{u, v} (K : Type u) : True := trivial\n"
              "  lemma otro {G : Type*} [Group G] : True := trivial\n")
    assert nombres_de_teoremas(cuerpo) == ["vector_space_has_basis", "otro"]


def test_un_lote_no_para_a_los_cien_errores(monkeypatch):
    """Con las 271 del suelo de B, Lean paraba a los 101 errores: lo de detrás
    quedaba sin elaborar y el censo no llegaba a su volcado (27-10-2026)."""
    from types import SimpleNamespace
    from scripts import ramas_con_mathlib_entera as R
    visto = []
    monkeypatch.setattr(R.subprocess, "run",
                        lambda args, **k: visto.append(args) or SimpleNamespace(stdout=b""))
    R.compilar_casos(["theorem t : True := trivial"])
    assert any(a.startswith("-DmaxErrors=") and int(a.split("=")[1]) > 10_000 for a in visto[0])


def test_las_dos_medidas_del_suelo_cuadran():
    """El suelo con Mathlib entera se midió dos veces: tal cual al correr la
    línea base y, en las ramas, con `relaxedAutoImplicit false`. Si no dan lo
    mismo, algún éxito del suelo se apoyaba en un nombre ligado como variable."""
    p = dato("ramas_con_mathlib_entera_haiku_2026-10-25.json")
    b = dato("linea_base_haiku_2026-10-25.json")
    if not (p.exists() and b.exists()):
        pytest.skip("falta la tanda del 25-10")
    d = json.load(io.open(p, encoding="utf-8"))
    base = json.load(io.open(b, encoding="utf-8"))
    assert d.get("grafo", {}).get("hash")
    suelo = d["ramas"]["modelo-solo"]
    assert suelo["verifica_con_mathlib_entera"] == base["verifica_tal_cual"]
    assert suelo["verifica_el_sistema"] == base["verifica"]
    for rama in d["ramas"].values():
        for f in rama["detalle"]:
            if f["estado"] == "SUCCESS":
                assert "sorryAx" not in f["axiomas"]
