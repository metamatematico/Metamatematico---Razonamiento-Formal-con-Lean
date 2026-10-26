"""
Tests de la extraccion de identificadores de los errores de Lean.

`repair_imports` es la reparacion mas util del pipeline: busca en las fuentes
de Mathlib el identificador que Lean dice no conocer, deduce su modulo y
reintenta. Pero sus patrones solo aceptaban identificadores entre COMILLAS
SIMPLES, y Lean 4 los encomilla con ACENTO GRAVE:

    Unknown identifier `le_div_iff`

Resultado: no extraia nada de los mensajes reales y la reparacion no se
disparaba nunca. Medido auditando LeanWorkbookProofs — 0 rescates sobre una
muestra en la que los lemas existian y su modulo era localizable.
"""
import pytest

from nucleo.lean.client import LeanClient


def _extraer(mensaje: str) -> set[str]:
    encontrados: set[str] = set()
    for rx in LeanClient._RE_UNKNOWN:
        encontrados.update(rx.findall(mensaje))
    return encontrados


class TestExtraccionDeIdentificadores:

    @pytest.mark.parametrize("mensaje,esperado", [
        # El formato que Lean 4 usa de verdad.
        ("Unknown identifier `le_div_iff`", "le_div_iff"),
        ("Unknown constant `Nat.chineseRemainder`", "Nat.chineseRemainder"),
        ("unknown namespace `Topology`", "Topology"),
        # Comillas simples: formato antiguo, debe seguir funcionando.
        ("unknown identifier 'foo'", "foo"),
        ("unknown constant 'Real.sqrt'", "Real.sqrt"),
    ])
    def test_reconoce_ambos_encomillados(self, mensaje, esperado):
        assert esperado in _extraer(mensaje), (
            f"no se extrajo {esperado!r} de {mensaje!r}; "
            "repair_imports no podra reparar este error"
        )

    def test_identificadores_cualificados(self):
        """Los nombres con punto deben salir enteros, no partidos."""
        assert "Mathlib.Data.Nat" in _extraer("Unknown constant `Mathlib.Data.Nat`")

    def test_no_inventa_sobre_mensajes_ajenos(self):
        for m in ("type mismatch", "unsolved goals ⊢ False", "expected token"):
            assert not _extraer(m), f"extrajo algo espurio de {m!r}"


class TestClasificacionDeErrores:
    """El triaje decide si un error es de modulo o de matematicas."""

    def test_los_de_modulo_son_mecanicos(self):
        for err in ("Unknown identifier `le_div_iff`",
                    "Unknown constant `Nat.foo`",
                    "unknown identifier 'bar'"):
            from nucleo.core import Nucleo
            assert any(m in err.lower() for m in Nucleo._ERRORES_MECANICOS), (
                f"{err!r} deberia tratarse como error de modulo"
            )

    def test_los_semanticos_no(self):
        from nucleo.core import Nucleo
        for err in ("type mismatch", "tactic failed", "unsolved goals"):
            assert not any(m in err.lower() for m in Nucleo._ERRORES_MECANICOS)


class TestSubindicesDeMathlib:
    """
    Mathlib renombra al generalizar: `div_le_div_iff` -> `div_le_div_iff₀`.

    La clase de caracteres de _RE_DECL no incluia los subindices, asi que la
    captura se cortaba y `div_le_div_iff₀` se registraba como
    `div_le_div_iff`. find_module_for_identifier daba por HALLADO un lema
    inexistente, repair_imports anadia el modulo correcto, y Lean seguia
    diciendo "Unknown identifier": un falso positivo que impedia distinguir
    "falta el import" de "el lema se renombro".
    """

    @pytest.mark.parametrize("linea,esperado", [
        ("lemma div_le_div_iff₀ (hb : 0 < b) : True", "div_le_div_iff₀"),
        ("theorem le_div_iff₀ (h : 0 < c) : True", "le_div_iff₀"),
        ("lemma mul_inv_le_iff₀' (hc : 0 < c) : True", "mul_inv_le_iff₀'"),
        ("theorem foo_bar : True", "foo_bar"),
        ("protected theorem Nat.baz₁ : True", "Nat.baz₁"),
    ])
    def test_captura_el_nombre_completo(self, linea, esperado):
        m = LeanClient._RE_DECL.match(linea)
        assert m is not None, f"no reconoce la declaracion: {linea!r}"
        assert m.group(1) == esperado, (
            f"capturo {m.group(1)!r} en vez de {esperado!r}: el nombre se "
            "trunca y se confunde con el lema antiguo"
        )

    def test_los_sufijos_de_renombre_estan_declarados(self):
        assert "₀" in LeanClient._SUFIJOS_RENOMBRE, (
            "el sufijo de subindice cero es el mas comun en Mathlib"
        )


class TestNamespacesDeMathlib:
    """
    Un identificador puede EXISTIR, estar su modulo importado, y aun asi no
    resolverse: porque vive dentro de un `namespace`.

    Caso real: `Basis` se movio a `Module.Basis` y no quedo alias en la raiz.
    Lean respondia "Function expected at Basis but this term has type ?m.1"
    —autoImplicit lo tomaba por variable libre— y repair_imports, que solo sabia
    de modulos, añadia QuaternionBasis y una libreria de asintotica sin resolver
    nada.
    """

    def test_detecta_el_namespace_de_un_identificador(self):
        from nucleo.lean.client import LeanClient
        c = LeanClient(project_path=".")
        c.find_modules_for_identifiers(["Basis"])
        ns = getattr(c, "_namespaces_detectados", {})
        assert ns.get("Basis") == "Module", (
            f"esperaba Basis -> Module, obtuve {ns}"
        )

    def test_repair_abre_el_namespace(self):
        from nucleo.lean.client import LeanClient
        codigo = (
            "import Mathlib.LinearAlgebra.Basis.Defs\n"
            "\n"
            "theorem t : True := trivial\n"
        )
        c = LeanClient(project_path=".")
        rep = c.repair_imports(codigo, ["Unknown identifier `Basis`"])
        assert rep is not None, "repair_imports no intento nada"
        assert "open Module" in rep, f"no abrio el namespace:\n{rep[:200]}"

    def test_no_añade_imports_si_el_fallo_es_de_namespace(self):
        """
        El modulo ya estaba importado. Añadir mas es ruido, y ademas alarga el
        tiempo de compilacion sin arreglar el error.
        """
        from nucleo.lean.client import LeanClient
        codigo = (
            "import Mathlib.LinearAlgebra.Basis.Defs\n"
            "\n"
            "theorem t : True := trivial\n"
        )
        c = LeanClient(project_path=".")
        rep = c.repair_imports(codigo, ["Unknown identifier `Basis`"])
        assert "QuaternionBasis" not in rep, (
            "sigue añadiendo modulos irrelevantes para un error de namespace"
        )


class TestCampoDeNotacionDePunto:
    """
    Un campo cuyo modulo falta no da «unknown identifier»: da

        Invalid field `IsSymm`: The environment does not contain
        `Function.IsSymm` … from an expression A of type `Fin n → Fin n → ℝ`

    aunque el codigo declare `A : Matrix (Fin n) (Fin n) ℝ`. Consulta «teorema
    espectral» (15-10-2026): la cabecera estrecha no traia
    `Mathlib.LinearAlgebra.Matrix.Symmetric` ni `...Matrix.IsDiag`, ningun
    patron lo veia y la reparacion iba al modelo, que no puede adivinar un
    import. Con los dos añadidos, el enunciado del modelo compila (solo queda
    el `sorry`).
    """

    CODIGO = (
        "import Mathlib.LinearAlgebra.Matrix.Defs\n"
        "import Mathlib.Data.Real.Basic\n"
        "\n"
        "theorem t {n : ℕ} (A : Matrix (Fin n) (Fin n) ℝ) (hA : A.IsSymm) :\n"
        "    ∃ D : Matrix (Fin n) (Fin n) ℝ, D.IsDiag := sorry\n"
    )
    ERR_SYMM = ("Invalid field `IsSymm`: The environment does not contain "
                "`Function.IsSymm`, so it is not possible to project the field "
                "`IsSymm` from an expression\n  A\nof type `Fin n → Fin n → ℝ`")
    ERR_DIAG = ("Invalid field `IsDiag`: The environment does not contain "
                "`Function.IsDiag`, so it is not possible to project the field "
                "`IsDiag` from an expression\n  D\nof type `Fin n → Fin n → ℝ`")

    def test_añade_el_modulo_del_campo(self):
        from nucleo.lean.client import LeanClient
        rep = LeanClient(project_path=".").repair_imports(self.CODIGO, [self.ERR_SYMM])
        assert rep is not None, "repair_imports no vio el campo"
        assert "import Mathlib.LinearAlgebra.Matrix.Symmetric" in rep

    def test_los_dos_campos_de_una_vez(self):
        from nucleo.lean.client import LeanClient
        rep = LeanClient(project_path=".").repair_imports(
            self.CODIGO, [self.ERR_SYMM, self.ERR_DIAG])
        assert "import Mathlib.LinearAlgebra.Matrix.Symmetric" in rep
        assert "import Mathlib.LinearAlgebra.Matrix.IsDiag" in rep

    def test_el_tipo_declarado_manda(self):
        """`A : Matrix …` en el codigo da `Matrix.IsSymm`, y no `SetRel.IsSymm`."""
        from nucleo.lean.client import LeanClient
        c = LeanClient(project_path=".")
        assert c._modulos_de_campos(self.CODIGO, [self.ERR_SYMM]) == [
            "Mathlib.LinearAlgebra.Matrix.Symmetric"]

    def test_sin_candidato_claro_no_importa(self):
        from nucleo.lean.client import LeanClient
        err = ("Invalid field `IsSymm`: The environment does not contain "
               "`LinearMap.IsSymmX` … from an expression\n  f\nof type `M →ₗ[R] M`")
        assert LeanClient(project_path=".")._modulos_de_campos("theorem t := f", [err]) == []

    def test_un_error_ajeno_no_dispara_nada(self):
        from nucleo.lean.client import LeanClient
        assert LeanClient(project_path=".").repair_imports(
            self.CODIGO, ["type mismatch"]) is None


class TestLaReparacionQueAvanza:
    """
    Consulta «Demuestra el teorema de interpolación de lagranje» (18-10-2026).
    El modelo uso `Lagrange.interpolate` bajo la cabecera estrecha y fallaron
    tres cosas en cadena:

    1. El barrido de fuentes sacaba del namespace a `def interpolate`: el
       `end BasisDivisor` de una SECCION cerraba el `namespace Lagrange`. Sin
       namespace no habia desempate, y se importaba tambien el `interpolate`
       homonimo de `Topology.MetricSpace.Holder`.
    2. El reintento con el import puesto se tiraba si no bajaba el numero de
       errores; y resolver un nombre deja a Lean seguir y encontrar MAS.
    3. Tirado el reintento, el error seguia siendo «mecanico» y la revision no
       corria: el alumno recibia «lo que falta es ese import» de un import que
       el sistema ya habia puesto.

    Con el import y un argumento bien puesto, la prueba del modelo compila.
    """

    CODIGO = (
        "noncomputable def lagrangeInterp (s : Finset ℝ) (f : ℝ → ℝ) : Polynomial ℝ :=\n"
        "  Lagrange.interpolate s id f\n"
    )
    ERR = "Unknown identifier `Lagrange.interpolate`"

    def test_una_seccion_no_cierra_el_namespace(self):
        mods = LeanClient(project_path=".").find_modules_for_identifiers(
            ["Lagrange.interpolate", "Lagrange.eval_interpolate_at_node"])
        assert mods == {
            "Lagrange.interpolate": "Mathlib.LinearAlgebra.Lagrange",
            "Lagrange.eval_interpolate_at_node": "Mathlib.LinearAlgebra.Lagrange",
        }, mods

    def test_lo_cualificado_lo_resuelve_el_indice_sin_homonimos(self):
        rep = LeanClient(project_path=".").repair_imports(self.CODIGO, [self.ERR])
        assert [l for l in rep.splitlines() if l.startswith("import")] == [
            "import Mathlib.LinearAlgebra.Lagrange"], rep

    def test_no_arrastra_lo_detectado_en_la_consulta_anterior(self):
        c = LeanClient(project_path=".")
        c._renombres_detectados = {"Lagrange.interpolate": "Lagrange.interpolate₀"}
        c._namespaces_detectados = {"Basis": "Module"}
        rep = c.repair_imports(self.CODIGO, [self.ERR])
        assert "interpolate₀" not in rep and "open Module" not in rep
        assert c._renombres_detectados == {} and c._namespaces_detectados == {}

    @staticmethod
    def _nucleo():
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        n._lean = LeanClient(project_path=".")
        return n

    @staticmethod
    def _error(*mensajes):
        from nucleo.lean.client import LeanResult, LeanResultStatus
        return LeanResult(status=LeanResultStatus.ERROR, output="",
                          messages=[{"severity": "error", "data": m} for m in mensajes])

    def test_resolver_el_nombre_es_mejora_aunque_salgan_mas_errores(self):
        antes = self._error(self.ERR)
        despues = self._error("Application type mismatch: The argument hx …",
                              "unsolved goals …")
        motivo = self._nucleo()._mejora_de_la_reparacion(antes, despues)
        assert "resuelve Lagrange.interpolate" in motivo, motivo

    def test_si_no_resuelve_nada_no_es_mejora(self):
        antes = self._error(self.ERR)
        despues = self._error(self.ERR, "type mismatch")
        assert self._nucleo()._mejora_de_la_reparacion(antes, despues) == ""

    def test_resolver_un_nombre_es_mejora_aunque_aparezcan_otros(self):
        """Un import no crea nombres desconocidos: deja ver los de detras. Con
        `relaxedAutoImplicit` apagado Lean se para en el primero de la firma, y
        exigir que no quedaran mas que antes devolvia al alumno ese primer
        error, el unico que el modelo no puede arreglar (teorema del punto
        fijo, 22-10-2026). Este test decia lo contrario con un caso inventado,
        `Foo.bar` y `Foo.baz`, sin consulta real detras."""
        antes = self._error("Unknown identifier `MetricSpace`")
        despues = self._error(
            "Unknown identifier `ContractingWith.fixedPoint_isFixedPt`",
            "Unknown identifier `ContractingWith.fixedPoint_unique`")
        motivo = self._nucleo()._mejora_de_la_reparacion(antes, despues)
        assert "resuelve MetricSpace" in motivo, motivo

    def test_con_el_interruptor_apagado_el_criterio_de_antes(self):
        """El control de scripts/cabecera_de_los_nombres.py."""
        n = self._nucleo()
        n._NOMBRES_NUEVOS_SON_AVANCE = False
        antes = self._error("Unknown identifier `MetricSpace`")
        despues = self._error("Unknown identifier `Foo.bar`",
                              "Unknown identifier `Foo.baz`")
        assert n._mejora_de_la_reparacion(antes, despues) == ""

    def test_menos_errores_sigue_siendo_mejora(self):
        antes = self._error(self.ERR, self.ERR, "x")
        despues = self._error("Application type mismatch")
        assert self._nucleo()._mejora_de_la_reparacion(antes, despues) == (
            "ERROR, pero 3 -> 1 errores")


class TestElTeoremaEspectralConSuNombre:
    """
    «Demuestra el teorema espectral del álgebra lineal» (18-10-2026). El modelo
    dejo `sorry` porque el sistema no le ofrecio `Matrix.IsHermitian.
    spectral_theorem`. Con ese lema, su mismo enunciado no pasaba la
    reparacion de imports por dos huecos, y con ellos cerrados compila en dos
    rondas:

    1. `have hH : A.IsHermitian` y luego `hH.eigenvectorUnitary`: Lean
       despliega la definicion, busca el campo en `Eq` y la reparacion de
       campos solo leia tipos declarados entre parentesis.
    2. «Unknown constant `Matrix.mem_unitaryGroup_iff.mp`»: el nombre entero no
       es una declaracion —`.mp` es la proyeccion del `Iff`— y ademas el
       filtro de nombres cortos lo tiraba por acabar en dos letras.
    """

    ERR_CAMPO = ("Invalid field `eigenvectorUnitary`: The environment does not "
                 "contain `Eq.eigenvectorUnitary`, so it is not possible to "
                 "project the field `eigenvectorUnitary` from an expression\n"
                 "  hH\nof type `Aᴴ = A`")

    def test_el_campo_de_un_have_se_resuelve_por_su_cabeza(self):
        codigo = ("theorem t (A : Matrix (Fin 2) (Fin 2) ℝ) : True := by\n"
                  "  have hH : A.IsHermitian := sorry\n"
                  "  have U := hH.eigenvectorUnitary\n  trivial\n")
        assert LeanClient(project_path=".")._modulos_de_campos(
            codigo, [self.ERR_CAMPO]) == ["Mathlib.Analysis.Matrix.Spectrum"]

    def test_un_campo_con_un_solo_candidato_no_necesita_tipo(self):
        assert LeanClient(project_path=".")._modulos_de_campos(
            "theorem t := hH.eigenvectorUnitary", [self.ERR_CAMPO]) == [
            "Mathlib.Analysis.Matrix.Spectrum"]

    def test_la_proyeccion_de_un_lema_no_esconde_su_modulo(self):
        rep = LeanClient(project_path=".").repair_imports(
            "theorem t : True := by\n  exact Matrix.mem_unitaryGroup_iff.mp U.2\n",
            ["Unknown constant `Matrix.mem_unitaryGroup_iff.mp`"])
        assert "import Mathlib.LinearAlgebra.UnitaryGroup" in (rep or ""), rep

    def test_un_nombre_cualificado_corto_no_se_tira(self):
        rep = LeanClient(project_path=".").repair_imports(
            "theorem t : 0 < Real.pi := Real.pi_pos\n",
            ["Unknown identifier `Real.pi`"])
        assert rep and any(l.startswith("import Mathlib.") for l in rep.splitlines())

    def test_un_nombre_suelto_corto_sigue_sin_buscarse(self):
        assert LeanClient(project_path=".").repair_imports(
            "theorem t : True := trivial\n", ["Unknown identifier `C`"]) is None


class TestLaFirmaDelIndiceNoEsEntera:
    """El indice lee la firma del fuente y no ve los `variable` de la seccion:
    la de `Lagrange.eval_interpolate_at_node` no enseña su primer argumento
    explicito, `r`. La revision se la daba al modelo como «la firma REAL»."""

    def test_nombra_lo_que_viene_de_la_seccion(self):
        from nucleo.lean.nombres import variables_sin_ligar
        assert variables_sin_ligar(
            "(hvs : Set.InjOn v s) (hi : i ∈ s) : eval (v i) (interpolate s v r) = r i"
        ) == ["v", "s", "i", "r"]

    @pytest.mark.parametrize("firma", [
        "(s : Finset ι) (v : ι → F) : (ι → F) →ₗ[F] F[X]",
        ": ∃ s : Set V, Nonempty (Basis s K V)",
        "(R A : Type*) [CommRing R] [Ring A] : { x : A | IsAlgebraic R x }.Infinite",
    ])
    def test_lo_ligado_no_se_marca(self, firma):
        from nucleo.lean.nombres import variables_sin_ligar
        assert variables_sin_ligar(firma) == []
