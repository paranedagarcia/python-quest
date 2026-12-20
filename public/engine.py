import ast
import asyncio
import collections
import contextlib
import copy
import dataclasses
from decimal import Decimal, ROUND_HALF_UP
import functools
import html
import io
import itertools
import json
import math
import re
import sys
import traceback

try:
    from pyodide.ffi import create_proxy
    from pyscript import window

    _IN_PYSCRIPT = True
except ImportError:
    create_proxy = None
    window = None
    _IN_PYSCRIPT = False

LEVEL_GOAL = 1000
GAME_MAX_SCORE = float(LEVEL_GOAL * 3)
MAX_TOTAL_SCORE = 3000.0
GRADE_EXIGENCIA = 0.65
ERROR_PENALTY = 25
HINT_PENALTY = 35
LEVEL_NAMES = {1: "Principiante", 2: "Intermedio", 3: "Avanzado"}

_PROXIES = []
_SESSION_RUNTIME = {}


# ---------- Entornos auxiliares para retos ----------
class Empleado:
    """Clase base provista para el reto de herencia y super()."""

    def __init__(self, nombre, salario):
        self.nombre = nombre
        self.salario = salario

    def salario_total(self):
        return self.salario


def _env_divmod():
    return {"minutos": 135}


def _env_strip_title():
    return {"nombre": "  ana MARÍA  "}


def _env_reverse_str():
    return {"palabra": "Python"}


def _env_split_count():
    return {"frase": "aprender python paso a paso"}


def _env_join_list():
    return {"etiquetas": ["python", "web", "datos"]}


def _env_slice_neg():
    return {"colores": ["rojo", "verde", "azul", "amarillo", "violeta"]}


def _env_notas():
    return {"notas": [8, 9, 7, 10, 6]}


def _env_temps():
    return {"temperaturas": [14, 22, 18, 9, 25]}


def _env_precios():
    return {"precios": [45, 12, 89, 23, 5]}


def _env_numeros():
    return {"numeros": [1, 2, 3, 4, 5, 6, 7, 8]}


def _env_votos():
    return {"votos": ["A", "B", "A", "C", "A", "B"]}


def _env_stock():
    return {"stock": {"laptop": 5, "mouse": 12}}


def _env_palabras_upper():
    return {"palabras": ["sol", "python", "luz", "codigo", "ia"]}


def _env_zip_dict():
    return {"claves": ["a", "b", "c"], "valores": [10, 20, 30]}


def _env_tareas():
    return {"tareas": ["Leer", "Programar", "Probar"]}


def _env_grupos():
    return {
        "grupo_a": ["Ana", "Luis", "Sofía", "Eva"],
        "grupo_b": ["Luis", "Mateo", "Eva", "Leo"],
    }


def _env_alumnos():
    return {
        "alumnos": [
            {"nombre": "Eva", "nota": 7},
            {"nombre": "Luis", "nota": 9},
            {"nombre": "Ana", "nota": 8},
        ]
    }


def _env_matriz():
    return {"matriz": [[1, 2], [3, 4, 5], [6]]}


def _env_merge_dicts():
    return {
        "defaults": {"tema": "claro", "idioma": "es", "fuente": 14},
        "usuario": {"tema": "oscuro", "fuente": 16},
    }


def _env_letras_banana():
    return {"letras": "banana"}


def _env_codigos():
    return {"codigos": {"CL": "Chile", "PE": "Perú", "CO": "Colombia"}}


def _env_agrupar():
    return {"palabras": ["gato", "gorila", "perro", "pato", "oso"]}


def _env_regex():
    return {"texto": "Pedido #42: 3 cajas a 150 pesos"}


def _env_empleado():
    return {"Empleado": Empleado}


def _env_reduce():
    return {"factores": [2, 3, 4, 5]}


def _env_combinations():
    return {"letras": ["A", "B", "C", "D"]}


# ---------- Pruebas unitarias para retos tipo "tests" ----------
def _test_clasificar_edad(ns):
    fn = ns.get("clasificar_edad")
    if not callable(fn):
        raise ValueError("Debes definir la función `clasificar_edad(edad)`.")
    cases = [
        ("clasificar_edad(10)", (10,), "menor"),
        ("clasificar_edad(18)", (18,), "adulto"),
        ("clasificar_edad(35)", (35,), "adulto"),
        ("clasificar_edad(65)", (65,), "mayor"),
        ("clasificar_edad(80)", (80,), "mayor"),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        ok = isinstance(got, str) and got == exp
        rows.append((label, repr(exp), repr(got), ok))
    return rows


def _test_promedio_args(ns):
    fn = ns.get("promedio_args")
    if not callable(fn):
        raise ValueError("Debes definir la función `promedio_args(*nums)`.")
    cases = [
        ("promedio_args(10, 20, 30)", (10, 20, 30), 20.0),
        ("promedio_args(5)", (5,), 5.0),
        ("promedio_args()", (), 0.0),
        ("promedio_args(2, 3)", (2, 3), 2.5),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        ok = isinstance(got, (int, float)) and not isinstance(got, bool) and math.isclose(float(got), float(exp), rel_tol=1e-4, abs_tol=1e-6)
        rows.append((label, repr(exp), repr(got), ok))
    return rows


def _test_es_palindromo(ns):
    fn = ns.get("es_palindromo")
    if not callable(fn):
        raise ValueError("Debes definir la función `es_palindromo(texto)`.")
    cases = [
        ('es_palindromo("Anita lava la tina")', ("Anita lava la tina",), True),
        ('es_palindromo("Oso")', ("Oso",), True),
        ('es_palindromo("Python")', ("Python",), False),
        ('es_palindromo("No subas abuson")', ("No subas abuson",), True),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        ok = isinstance(got, bool) and got is exp
        rows.append((label, repr(exp), repr(got), ok))
    return rows


def _test_division_segura(ns):
    fn = ns.get("division_segura")
    if not callable(fn):
        raise ValueError("Debes definir la función `division_segura(a, b)`.")
    cases = [
        ("division_segura(10, 2)", (10, 2), 5.0),
        ("division_segura(7, 0)", (7, 0), None),
        ("division_segura(9, 4)", (9, 4), 2.25),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        if exp is None:
            ok = got is None
        else:
            ok = isinstance(got, (int, float)) and not isinstance(got, bool) and math.isclose(float(got), float(exp), rel_tol=1e-4, abs_tol=1e-6)
        rows.append((label, repr(exp), repr(got), ok))
    return rows


def _test_pares_hasta(ns):
    fn = ns.get("pares_hasta")
    if not callable(fn):
        raise ValueError("Debes definir la función generadora `pares_hasta(n)`.")
    rows = []

    g1 = fn(6)
    is_iter = hasattr(g1, "__next__")
    rows.append(("hasattr(pares_hasta(6), '__next__')", "True", repr(is_iter), bool(is_iter)))
    list1 = list(g1) if hasattr(g1, "__iter__") else g1
    rows.append(("list(pares_hasta(6))", "[0, 2, 4, 6]", repr(list1), list1 == [0, 2, 4, 6]))

    g2 = fn(5)
    list2 = list(g2) if hasattr(g2, "__iter__") else g2
    rows.append(("list(pares_hasta(5))", "[0, 2, 4]", repr(list2), list2 == [0, 2, 4]))

    g3 = fn(0)
    list3 = list(g3) if hasattr(g3, "__iter__") else g3
    rows.append(("list(pares_hasta(0))", "[0]", repr(list3), list3 == [0]))
    return rows


def _test_crear_multiplicador(ns):
    fn = ns.get("crear_multiplicador")
    if not callable(fn):
        raise ValueError("Debes definir la función `crear_multiplicador(factor)`.")
    por3 = fn(3)
    por5 = fn(5)
    c1 = callable(por3)
    rows = [("callable(crear_multiplicador(3))", "True", repr(c1), bool(c1))]
    v1 = por3(7) if c1 else None
    v2 = por5(4) if callable(por5) else None
    v3 = por3(0) if c1 else None
    rows.append(("crear_multiplicador(3)(7)", "21", repr(v1), v1 == 21))
    rows.append(("crear_multiplicador(5)(4)", "20", repr(v2), v2 == 20))
    rows.append(("crear_multiplicador(3)(0)", "0", repr(v3), v3 == 0))
    return rows


def _test_duplicar_resultado(ns):
    dec = ns.get("duplicar_resultado")
    if not callable(dec):
        raise ValueError("Debes definir el decorador `duplicar_resultado(fn)`.")

    @dec
    def sumar(a, b=0):
        return a + b

    @dec
    def eco(texto):
        return texto

    r1 = sumar(3, 4)
    r2 = sumar(5, b=2)
    r3 = eco("Py")
    return [
        ("@duplicar_resultado sumar(3, 4)", "14", repr(r1), r1 == 14),
        ("@duplicar_resultado sumar(5, b=2)", "14", repr(r2), r2 == 14),
        ('@duplicar_resultado eco("Py")', "'PyPy'", repr(r3), r3 == "PyPy"),
    ]


def _test_cuenta_bancaria(ns):
    cls = ns.get("CuentaBancaria")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la clase `CuentaBancaria`.")
    rows = []
    c = cls(100)
    rows.append(("CuentaBancaria(100).saldo", "100", repr(c.saldo), c.saldo == 100))
    c.depositar(50)
    rows.append(("después de depositar(50)", "150", repr(c.saldo), c.saldo == 150))
    c.retirar(40)
    rows.append(("después de retirar(40)", "110", repr(c.saldo), c.saldo == 110))

    raised = False
    try:
        c.retirar(500)
    except ValueError:
        raised = True
    rows.append(("retirar(500) lanza ValueError", "ValueError", "ValueError" if raised else "Sin excepción", raised))

    c_def = cls()
    rows.append(("CuentaBancaria().saldo", "0", repr(c_def.saldo), c_def.saldo == 0))
    return rows


def _test_rectangulo(ns):
    cls = ns.get("Rectangulo")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la clase `Rectangulo(ancho, alto)`.")
    r = cls(4, 5)
    area1 = r.area
    per1 = r.perimetro
    is_prop_area = isinstance(getattr(cls, "area", None), property)
    is_prop_per = isinstance(getattr(cls, "perimetro", None), property)
    r.ancho = 10
    area2 = r.area
    return [
        ("isinstance(Rectangulo.area, property)", "True", repr(is_prop_area), is_prop_area),
        ("isinstance(Rectangulo.perimetro, property)", "True", repr(is_prop_per), is_prop_per),
        ("Rectangulo(4, 5).area", "20", repr(area1), area1 == 20),
        ("Rectangulo(4, 5).perimetro", "18", repr(per1), per1 == 18),
        ("tras r.ancho = 10 -> r.area", "50", repr(area2), area2 == 50),
    ]


def _test_vector2d(ns):
    cls = ns.get("Vector2D")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la clase `Vector2D(x, y)`.")
    v1 = cls(1, 2)
    v2 = cls(3, 4)
    suma = v1 + v2
    eq_ok = suma == cls(4, 6)
    neq_ok = (v1 == cls(9, 9)) is False
    coords_ok = getattr(suma, "x", None) == 4 and getattr(suma, "y", None) == 6
    return [
        ("(Vector2D(1, 2) + Vector2D(3, 4)) == Vector2D(4, 6)", "True", repr(eq_ok), bool(eq_ok)),
        ("suma.x == 4 y suma.y == 6", "True", repr(coords_ok), bool(coords_ok)),
        ("Vector2D(1, 2) == Vector2D(9, 9)", "False", repr(not neq_ok), bool(neq_ok)),
    ]


def _test_gerente(ns):
    cls = ns.get("Gerente")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la clase `Gerente(Empleado)`.")
    is_sub = issubclass(cls, Empleado)
    g = cls("Laura", 3000, 800)
    tot = g.salario_total()
    return [
        ("issubclass(Gerente, Empleado)", "True", repr(is_sub), is_sub),
        ("g = Gerente('Laura', 3000, 800) -> g.nombre", "'Laura'", repr(g.nombre), g.nombre == "Laura"),
        ("g.salario", "3000", repr(g.salario), g.salario == 3000),
        ("g.bono", "800", repr(g.bono), g.bono == 800),
        ("g.salario_total()", "3800", repr(tot), tot == 3800),
    ]


def _test_producto_dataclass(ns):
    cls = ns.get("Producto")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la dataclass `Producto`.")
    is_dc = dataclasses.is_dataclass(cls)
    p1 = cls("Libro", 25.0, 3)
    p2 = cls("Lápiz", 2.5)
    sub1 = p1.subtotal()
    sub2 = p2.subtotal()
    frozen_ok = False
    try:
        p1.precio = 10.0
    except Exception:
        frozen_ok = True
    return [
        ("dataclasses.is_dataclass(Producto)", "True", repr(is_dc), is_dc),
        ("Producto('Libro', 25.0, 3).subtotal()", "75.0", repr(sub1), math.isclose(float(sub1), 75.0)),
        ("Producto('Lápiz', 2.5).subtotal()", "2.5", repr(sub2), math.isclose(float(sub2), 2.5)),
        ("Inmutable (p1.precio = 10.0 lanza error)", "Error (FrozenInstanceError)", "Error" if frozen_ok else "Mutable", frozen_ok),
    ]


def _test_gestor_seguro(ns):
    cls = ns.get("GestorSeguro")
    if not isinstance(cls, type):
        raise ValueError("Debes definir la clase `GestorSeguro`.")

    rows = []
    # Caso 1: bloque normal con ZeroDivisionError suprimido
    g1 = cls()
    with g1 as ref:
        rows.append(("__enter__ retorna self", "True", repr(ref is g1), ref is g1))
        _ = 1 / 0
    rows.append(("ZeroDivisionError suprimido -> eventos", "['inicio', 'fin']", repr(g1.eventos), g1.eventos == ["inicio", "fin"]))

    # Caso 2: otra excepción NO se suprime pero registra 'fin'
    g2 = cls()
    val_err = False
    try:
        with g2:
            raise ValueError("boom")
    except ValueError:
        val_err = True
    rows.append(("ValueError NO se suprime", "ValueError", "ValueError" if val_err else "Suprimida", val_err))
    rows.append(("eventos tras ValueError", "['inicio', 'fin']", repr(g2.eventos), g2.eventos == ["inicio", "fin"]))
    return rows


def _test_fibonacci(ns):
    fn = ns.get("fibonacci")
    if not callable(fn):
        raise ValueError("Debes definir la función `fibonacci(n)`.")
    cases = [
        ("fibonacci(0)", (0,), 0),
        ("fibonacci(1)", (1,), 1),
        ("fibonacci(10)", (10,), 55),
        ("fibonacci(35)", (35,), 9227465),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        rows.append((label, repr(exp), repr(got), isinstance(got, int) and not isinstance(got, bool) and got == exp))
    return rows


def _test_dividir_bloques(ns):
    fn = ns.get("dividir_en_bloques")
    if not callable(fn):
        raise ValueError("Debes definir la función `dividir_en_bloques(lista, tamano)`.")
    cases = [
        ("dividir_en_bloques([1, 2, 3, 4, 5], 2)", ([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]),
        ("dividir_en_bloques(['a', 'b', 'c', 'd'], 2)", (["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]]),
        ("dividir_en_bloques([], 3)", ([], 3), []),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        rows.append((label, repr(exp), repr(got), got == exp))
    return rows


def _test_parentesis_balanceados(ns):
    fn = ns.get("parentesis_balanceados")
    if not callable(fn):
        raise ValueError("Debes definir la función `parentesis_balanceados(cadena)`.")
    cases = [
        ('parentesis_balanceados("({[]})")', ("({[]})",), True),
        ('parentesis_balanceados("([)]")', ("([)]",), False),
        ('parentesis_balanceados("")', ("",), True),
        ('parentesis_balanceados("((a+b)*[c])")', ("((a+b)*[c])",), True),
        ('parentesis_balanceados("(((")', ("(((",), False),
        ('parentesis_balanceados(")]")', (")]",), False),
    ]
    rows = []
    for label, args, exp in cases:
        got = fn(*args)
        rows.append((label, repr(exp), repr(got), isinstance(got, bool) and got is exp))
    return rows


# ---------- Banco de 60 retos (20 por nivel, Python 3) ----------
CHALLENGES = [
    # ===== NIVEL 1: PRINCIPIANTE (6 MCQ + 14 Código) =====
    {
        "id": "n1_01",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "División real en Python 3",
        "prompt": "¿Qué tipo de dato devuelve la expresión <code>type(10 / 2)</code> en Python 3?",
        "options": [
            "<code>&lt;class 'int'&gt;</code>",
            "<code>&lt;class 'float'&gt;</code>",
            "<code>&lt;class 'decimal'&gt;</code>",
            "<code>&lt;class 'bool'&gt;</code>",
        ],
        "answer_index": 1,
        "hint": "Recuerda que Python 3 separa el operador de división estándar del operador de división entera; analiza si el tipo resultante cambia cuando la división es exacta.",
        "explanation": "<code>10 / 2</code> evalúa a <code>5.0</code>, cuyo tipo es <code>float</code>. Para división entera se usa <code>//</code>.",
    },
    {
        "id": "n1_02",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "División entera y módulo",
        "prompt": "A partir de la variable <code>minutos</code> (135), devuelve una <strong>tupla</strong> <code>(horas, resto_minutos)</code> usando <code>//</code> y <code>%</code>.",
        "env_fn": _env_divmod,
        "solution": "(minutos // 60, minutos % 60)",
        "starter": "(minutos ___ 60, minutos ___ 60)",
        "hint": "Piensa en cuántos minutos tiene una hora y cómo combinar el cociente entero con el residuo dentro de una tupla de dos posiciones.",
        "explanation": "<code>135 // 60</code> es <code>2</code> y <code>135 % 60</code> es <code>15</code>, formando la tupla <code>(2, 15)</code>.",
    },
    {
        "id": "n1_03",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Limpieza y formato de texto",
        "prompt": "Elimina los espacios exteriores de <code>nombre</code> y convierte cada palabra a formato Título (primera letra en mayúscula).",
        "env_fn": _env_strip_title,
        "solution": "nombre.strip().title()",
        "starter": "nombre.___().___()",
        "hint": "Revisa los métodos de cadena orientados a eliminar espacios en los extremos y a capitalizar la inicial de cada palabra; puedes encadenarlos en una misma expresión.",
        "explanation": "<code>strip()</code> elimina espacios en ambos extremos y <code>title()</code> capitaliza cada palabra.",
    },
    {
        "id": "n1_04",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "Formato con f-strings",
        "prompt": "¿Qué cadena produce la expresión <code>f\"{3.14159:.2f}\"</code>?",
        "options": [
            "<code>'3.14159'</code>",
            "<code>'3.15'</code>",
            "<code>'3.14'</code>",
            "<code>'03.14'</code>",
        ],
        "answer_index": 2,
        "hint": "En un f-string, lo que sigue a los dos puntos define el formato de presentación: analiza cuántos dígitos decimales conserva y si aplica redondeo o truncado.",
        "explanation": "<code>f\"{3.14159:.2f}\"</code> produce exactamente <code>'3.14'</code>.",
    },
    {
        "id": "n1_05",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Invertir una cadena con slicing",
        "prompt": "Devuelve la cadena <code>palabra</code> invertida usando slicing.",
        "env_fn": _env_reverse_str,
        "solution": "palabra[::-1]",
        "starter": "palabra[___]",
        "hint": "Recuerda que la sintaxis de slicing admite un tercer parámetro de paso que controla la dirección del recorrido de una secuencia.",
        "explanation": "<code>palabra[::-1]</code> invierte cualquier secuencia en Python de forma concisa.",
    },
    {
        "id": "n1_06",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Contar palabras con split()",
        "prompt": "Calcula cuántas palabras contiene la variable <code>frase</code> (devuelve un entero).",
        "env_fn": _env_split_count,
        "solution": "len(frase.split())",
        "starter": "len(frase.___())",
        "hint": "Divide el problema en dos pasos: primero separa la cadena en una colección de palabras y luego cuenta cuántos elementos obtuviste.",
        "explanation": "<code>len(frase.split())</code> cuenta las palabras separadas por espacios en blanco.",
    },
    {
        "id": "n1_07",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Unir elementos con join()",
        "prompt": "Une los textos de la lista <code>etiquetas</code> en un solo string separados por <code>\" - \"</code>.",
        "env_fn": _env_join_list,
        "solution": '" - ".join(etiquetas)',
        "starter": '" - ".___(etiquetas)',
        "hint": "En Python, la operación para unir una secuencia de cadenas es un método del texto separador, no de la lista.",
        "explanation": "<code>separador.join(iterable)</code> concatena cadenas insertando el separador entre ellas.",
    },
    {
        "id": "n1_08",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "Valores verdaderos y falsos (Truthiness)",
        "prompt": "¿Qué devuelve la tupla <code>(bool([]), bool(\"0\"))</code> en Python?",
        "options": [
            "<code>(False, True)</code>",
            "<code>(False, False)</code>",
            "<code>(True, False)</code>",
            "<code>(True, True)</code>",
        ],
        "answer_index": 0,
        "hint": "Piensa en la diferencia entre una colección vacía y una cadena que sí contiene caracteres, aunque su contenido parezca numérico.",
        "explanation": "<code>[]</code> está vacía (<code>False</code>), mientras que <code>\"0\"</code> tiene longitud 1 y es truthy (<code>True</code>).",
    },
    {
        "id": "n1_09",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Últimos 3 elementos de una lista",
        "prompt": "Obtén una sublista con los <strong>últimos 3 colores</strong> de <code>colores</code> usando slicing con índice negativo.",
        "env_fn": _env_slice_neg,
        "solution": "colores[-3:]",
        "starter": "colores[___:]",
        "hint": "Recuerda que los índices negativos permiten contar posiciones desde el final de la lista hacia atrás, y omitir el límite final toma hasta el último elemento.",
        "explanation": "Los índices negativos cuentan desde el final: <code>-3:</code> devuelve los últimos 3 elementos.",
    },
    {
        "id": "n1_10",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Promedio de una lista",
        "prompt": "Calcula el promedio aritmético de la lista <code>notas</code> usando funciones integradas (<code>sum</code> y <code>len</code>).",
        "env_fn": _env_notas,
        "solution": "sum(notas) / len(notas)",
        "starter": "sum(notas) / ___(notas)",
        "hint": "El promedio aritmético se obtiene dividiendo el acumulado total de los elementos entre la cantidad de elementos de la colección.",
        "explanation": "<code>sum(notas) / len(notas)</code> devuelve <code>8.0</code>.",
    },
    {
        "id": "n1_11",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Rango con max() y min()",
        "prompt": "Calcula la diferencia entre la temperatura máxima y la mínima en la lista <code>temperaturas</code>.",
        "env_fn": _env_temps,
        "solution": "max(temperaturas) - min(temperaturas)",
        "starter": "max(temperaturas) - ___(temperaturas)",
        "hint": "Python ofrece funciones integradas directas para obtener el extremo superior y el extremo inferior de una secuencia numérica; solo resta compararlos.",
        "explanation": "<code>max()</code> y <code>min()</code> encuentran los extremos en una sola pasada lineal.",
    },
    {
        "id": "n1_12",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "Listas vs Tuplas",
        "prompt": "¿Cuál es la diferencia fundamental entre una <code>list</code> y una <code>tuple</code> en Python?",
        "options": [
            "Las tuplas solo pueden guardar números y las listas cualquier objeto.",
            "Las listas permiten indexación y las tuplas no.",
            "Las listas son mutables (se pueden modificar tras crearse) y las tuplas son inmutables.",
            "Las tuplas no pueden contener elementos repetidos.",
        ],
        "answer_index": 2,
        "hint": "Piensa si es posible reemplazar, agregar o eliminar un elemento en una tupla una vez que ya fue creada.",
        "explanation": "Las listas son mutables y permiten agregar, quitar o reemplazar elementos; las tuplas son inmutables.",
    },
    {
        "id": "n1_13",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Ordenar de mayor a menor",
        "prompt": "Devuelve una nueva lista con los elementos de <code>precios</code> ordenados de <strong>mayor a menor</strong> usando <code>sorted()</code>.",
        "env_fn": _env_precios,
        "solution": "sorted(precios, reverse=True)",
        "starter": "sorted(precios, reverse=___)",
        "hint": "La función integrada para ordenar sin modificar la lista original acepta un argumento booleano opcional que invierte el sentido del orden.",
        "explanation": "<code>sorted(precios, reverse=True)</code> devuelve una nueva lista ordenada descendentemente sin mutar la original.",
    },
    {
        "id": "n1_14",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Filtrar números pares",
        "prompt": "Crea una lista que contenga solo los números pares de <code>numeros</code> (conservando su orden).",
        "env_fn": _env_numeros,
        "solution": "[n for n in numeros if n % 2 == 0]",
        "starter": "[n for n in numeros if ___]",
        "hint": "Recorre la colección quedándote solo con los elementos cuyo residuo al dividir por dos indique divisibilidad exacta; una comprensión con condición resulta muy limpia.",
        "explanation": "La comprensión <code>[n for n in numeros if n % 2 == 0]</code> filtra los pares de manera idiomática.",
    },
    {
        "id": "n1_15",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Contar apariciones en una lista",
        "prompt": "Cuenta cuántas veces aparece el valor <code>\"A\"</code> dentro de la lista <code>votos</code>.",
        "env_fn": _env_votos,
        "solution": 'votos.count("A")',
        "starter": 'votos.___("A")',
        "hint": "Las listas disponen de un método integrado específico para averiguar cuántas veces aparece un elemento determinado sin escribir un bucle manual.",
        "explanation": "<code>votos.count(\"A\")</code> devuelve <code>3</code>.",
    },
    {
        "id": "n1_16",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "Secuencias con range()",
        "prompt": "¿Qué lista genera la expresión <code>list(range(2, 10, 3))</code>?",
        "options": [
            "<code>[2, 5, 8]</code>",
            "<code>[2, 5, 8, 10]</code>",
            "<code>[2, 3, 10]</code>",
            "<code>[3, 6, 9]</code>",
        ],
        "answer_index": 0,
        "hint": "Recuerda el significado de los tres argumentos de <code>range</code> (inicio, límite exclusivo y salto) y traza manualmente cada valor antes de alcanzar el tope.",
        "explanation": "<code>range(2, 10, 3)</code> genera 2, 5 y 8 (el siguiente sería 11, fuera del límite exclusivo 10).",
    },
    {
        "id": "n1_17",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Suma de múltiplos con range()",
        "prompt": "Calcula la suma de todos los múltiplos de 3 desde <code>3</code> hasta <code>30</code> (inclusive).",
        "solution": "sum(range(3, 31, 3))",
        "starter": "sum(range(3, ___, 3))",
        "hint": "Ten en cuenta que el límite superior en una secuencia generada con <code>range</code> es exclusivo, por lo que deberás ajustarlo si quieres incluir el último valor.",
        "explanation": "<code>sum(range(3, 31, 3))</code> suma 3 + 6 + ... + 30 = <code>165</code>.",
    },
    {
        "id": "n1_18",
        "level": 1,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Lectura segura en diccionarios",
        "prompt": "Obtén el stock de <code>\"teclado\"</code> del diccionario <code>stock</code> devolviendo <code>0</code> por defecto si no existe (sin usar <code>if</code>).",
        "env_fn": _env_stock,
        "solution": 'stock.get("teclado", 0)',
        "starter": 'stock.___("teclado", 0)',
        "hint": "Los diccionarios ofrecen un método de lectura segura que evita lanzar <code>KeyError</code> y acepta un valor de respaldo cuando la clave no está presente.",
        "explanation": "<code>stock.get(\"teclado\", 0)</code> evita un <code>KeyError</code> y devuelve <code>0</code>.",
    },
    {
        "id": "n1_19",
        "level": 1,
        "kind": "mcq",
        "points": 50,
        "title": "Unicidad en conjuntos (set)",
        "prompt": "¿Cuál es el resultado de <code>len({1, 2, 2, 3, 3, 3})</code>?",
        "options": [
            "<code>6</code>",
            "<code>4</code>",
            "<code>2</code>",
            "<code>3</code>",
        ],
        "answer_index": 3,
        "hint": "Recuerda la propiedad fundamental de los conjuntos en matemáticas y en Python respecto a los elementos repetidos.",
        "explanation": "El conjunto resultante es <code>{1, 2, 3}</code>, cuya longitud es <code>3</code>.",
    },
    {
        "id": "n1_20",
        "level": 1,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Función con condicionales if/elif/else",
        "prompt": "Define una función <code>clasificar_edad(edad)</code> que devuelva <code>\"menor\"</code> si <code>edad &lt; 18</code>, <code>\"adulto\"</code> si está entre <code>18</code> y <code>64</code> (inclusive), o <code>\"mayor\"</code> si es <code>&gt;= 65</code>.",
        "solution": (
            "def clasificar_edad(edad):\n"
            "    if edad < 18:\n"
            "        return 'menor'\n"
            "    elif edad < 65:\n"
            "        return 'adulto'\n"
            "    return 'mayor'"
        ),
        "starter": "def clasificar_edad(edad):\n    if edad < 18:\n        return 'menor'\n    # Completa el resto\n",
        "test_fn": _test_clasificar_edad,
        "hint": "Evalúa las franjas de edad en orden creciente encadenando ramas condicionales para que cada intervalo capture solo su rango correspondiente.",
        "explanation": "Los bloques <code>if / elif / else</code> evalúan condiciones excluyentes en orden descendente de prioridad.",
    },

    # ===== NIVEL 2: INTERMEDIO (6 MCQ + 14 Código) =====
    {
        "id": "n2_01",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Valor mutable por defecto",
        "prompt": "Si defines <code>def agregar(x, lista=[]): lista.append(x); return lista</code> y llamas dos veces seguidas <code>agregar(1)</code> y luego <code>agregar(2)</code>, ¿qué devuelve la segunda llamada?",
        "options": [
            "<code>[2]</code>",
            "<code>[1, 2]</code>",
            "Lanza <code>TypeError</code>",
            "<code>[[1], 2]</code>",
        ],
        "answer_index": 1,
        "hint": "Analiza en qué momento evalúa Python los valores por defecto de los parámetros: al definir la función o cada vez que se invoca.",
        "explanation": "La lista por defecto se comparte entre llamadas. Para evitar este antipatrón se usa <code>lista=None</code>.",
    },
    {
        "id": "n2_02",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "List comprehension con filtro",
        "prompt": "A partir de <code>palabras</code>, obtén en mayúsculas solo las palabras que tengan <strong>4 o más letras</strong>.",
        "env_fn": _env_palabras_upper,
        "solution": "[p.upper() for p in palabras if len(p) >= 4]",
        "starter": "[p.___() for p in palabras if len(p) >= ___]",
        "hint": "Una comprensión de lista puede combinar en una sola pasada un filtro por longitud y una transformación de texto a mayúsculas.",
        "explanation": "Las comprensiones permiten transformar y filtrar una colección en una sola expresión legible.",
    },
    {
        "id": "n2_03",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Dict comprehension con zip()",
        "prompt": "Combina las listas <code>claves</code> y <code>valores</code> en un diccionario donde cada valor quede <strong>multiplicado por 2</strong>.",
        "env_fn": _env_zip_dict,
        "solution": "{k: v * 2 for k, v in zip(claves, valores)}",
        "starter": "{k: ___ for k, v in zip(claves, valores)}",
        "hint": "Piensa en emparejar ambas listas posición por posición con una función integrada de iteración y construir el diccionario aplicando la operación sobre cada valor.",
        "explanation": "<code>zip()</code> empareja elementos por posición y la comprensión construye el diccionario resultante.",
    },
    {
        "id": "n2_04",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Numerar elementos con enumerate()",
        "prompt": "Convierte la lista <code>tareas</code> en una lista numerada desde 1 con formato <code>\"1. Leer\"</code>, <code>\"2. Programar\"</code>, etc.",
        "env_fn": _env_tareas,
        "solution": '[f"{i}. {t}" for i, t in enumerate(tareas, start=1)]',
        "starter": '[f"{i}. {t}" for i, t in enumerate(tareas, ___)]',
        "hint": "Recuerda que la función integrada para iterar con índice acepta un parámetro opcional para elegir desde qué número comenzar a contar.",
        "explanation": "<code>enumerate(..., start=1)</code> entrega pares <code>(indice, elemento)</code> empezando en 1.",
    },
    {
        "id": "n2_05",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Diferencia de conjuntos",
        "prompt": "Dados <code>a = {1, 2, 3}</code> y <code>b = {2, 3, 4}</code>, ¿qué devuelve <code>a - b</code>?",
        "options": [
            "<code>{1, 4}</code>",
            "<code>{2, 3}</code>",
            "<code>{1}</code>",
            "<code>{4}</code>",
        ],
        "answer_index": 2,
        "hint": "Relaciona el operador de resta entre conjuntos con la operación matemática de diferencia: qué elementos permanecen del primer conjunto al descartar los compartidos.",
        "explanation": "La diferencia de conjuntos <code>a - b</code> deja únicamente <code>{1}</code>.",
    },
    {
        "id": "n2_06",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Intersección ordenada de listas",
        "prompt": "Obtén una lista <strong>ordenada alfabéticamente</strong> con los nombres que aparecen tanto en <code>grupo_a</code> como en <code>grupo_b</code>.",
        "env_fn": _env_grupos,
        "solution": "sorted(set(grupo_a) & set(grupo_b))",
        "starter": "sorted(set(grupo_a) ___ set(grupo_b))",
        "hint": "Convierte las listas en conjuntos para encontrar elementos en común de forma directa y luego aplica ordenamiento para obtener una lista ordenada.",
        "explanation": "<code>sorted(set(grupo_a) &amp; set(grupo_b))</code> devuelve <code>['Eva', 'Luis']</code>.",
    },
    {
        "id": "n2_07",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Ordenar diccionarios con key=lambda",
        "prompt": "A partir de <code>alumnos</code>, devuelve una lista con los <strong>nombres</strong> ordenados de mayor a menor según su <code>'nota'</code>.",
        "env_fn": _env_alumnos,
        "solution": "[a['nombre'] for a in sorted(alumnos, key=lambda x: x['nota'], reverse=True)]",
        "starter": "[a['nombre'] for a in sorted(alumnos, key=lambda x: ___, reverse=True)]",
        "hint": "Piensa en dos pasos: primero ordena la colección usando una función clave personalizada en sentido descendente y después proyecta solo el campo solicitado.",
        "explanation": "El parámetro <code>key</code> de <code>sorted()</code> permite ordenar registros complejos por cualquier campo.",
    },
    {
        "id": "n2_08",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Aplanar una matriz anidada",
        "prompt": "Convierte la lista de listas <code>matriz</code> en una sola lista plana con todos los números en orden.",
        "env_fn": _env_matriz,
        "solution": "[x for fila in matriz for x in fila]",
        "starter": "[x for fila in matriz ___]",
        "hint": "Necesitas recorrer primero cada sublista y luego cada elemento interno; una comprensión anidada o una acumulación secuencial permite aplanar la estructura.",
        "explanation": "El orden de los <code>for</code> en una comprensión anidada sigue el mismo orden que los bucles tradicionales.",
    },
    {
        "id": "n2_09",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Desempaquetado extendido (*)",
        "prompt": "Tras ejecutar <code>primero, *medio, ultimo = [10, 20, 30, 40, 50]</code>, ¿qué vale <code>medio</code>?",
        "options": [
            "<code>(20, 30, 40)</code>",
            "<code>[20, 30, 40]</code>",
            "<code>20</code>",
            "Lanza <code>ValueError</code>",
        ],
        "answer_index": 1,
        "hint": "Analiza cómo agrupa el operador asterisco los elementos intermedios sobrantes al desempaquetar una secuencia y qué tipo de colección produce.",
        "explanation": "<code>primero</code> recibe <code>10</code>, <code>ultimo</code> recibe <code>50</code> y <code>medio</code> recibe <code>[20, 30, 40]</code>.",
    },
    {
        "id": "n2_10",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Fusión de diccionarios (|)",
        "prompt": "Combina <code>defaults</code> y <code>usuario</code> en un nuevo diccionario donde los valores de <code>usuario</code> sobrescriban a los de <code>defaults</code>.",
        "env_fn": _env_merge_dicts,
        "solution": "defaults | usuario",
        "starter": "defaults ___ usuario",
        "hint": "Python 3.9 introdujo un operador binario para combinar diccionarios en uno nuevo; ten presente cuál de los dos operandos tiene prioridad cuando hay claves repetidas.",
        "explanation": "<code>defaults | usuario</code> crea un diccionario nuevo priorizando las claves de la derecha.",
    },
    {
        "id": "n2_11",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Frecuencia de caracteres",
        "prompt": "Calcula un diccionario con la cantidad de apariciones de cada letra en la cadena <code>letras</code>.",
        "env_fn": _env_letras_banana,
        "solution": "dict(collections.Counter(letras))",
        "starter": "{c: letras.count(c) for c in set(letras)}",
        "hint": "Explora el módulo <code>collections</code> de la biblioteca estándar para contar frecuencias automáticamente, o acumula apariciones en un diccionario recorriendo cada carácter.",
        "explanation": "<code>Counter</code> (subclase de <code>dict</code>) o una comprensión calculan frecuencias de forma directa.",
    },
    {
        "id": "n2_12",
        "level": 2,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Argumentos variables (*args)",
        "prompt": "Define una función <code>promedio_args(*nums)</code> que reciba cualquier cantidad de números y devuelva su promedio (o <code>0.0</code> si no recibe argumentos).",
        "solution": (
            "def promedio_args(*nums):\n"
            "    if not nums:\n"
            "        return 0.0\n"
            "    return sum(nums) / len(nums)"
        ),
        "starter": "def promedio_args(*nums):\n    # Si no hay números devuelve 0.0\n",
        "test_fn": _test_promedio_args,
        "hint": "Maneja primero el caso borde cuando no se reciben argumentos para evitar una división por cero; luego calcula el promedio sobre la tupla de valores recibidos.",
        "explanation": "<code>*nums</code> empaqueta los argumentos posicionales en una tupla.",
    },
    {
        "id": "n2_13",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Cuantificadores all() y any()",
        "prompt": "Dada <code>vals = [2, 5, 0, 8]</code>, ¿qué devuelve <code>(all(vals), any(vals))</code>?",
        "options": [
            "<code>(False, True)</code>",
            "<code>(True, True)</code>",
            "<code>(False, False)</code>",
            "<code>(True, False)</code>",
        ],
        "answer_index": 0,
        "hint": "Evalúa la veracidad (<em>truthiness</em>) de cada número de la lista y contrasta qué exige un cuantificador universal frente a uno existencial.",
        "explanation": "<code>all(vals)</code> es <code>False</code> por el <code>0</code>, y <code>any(vals)</code> es <code>True</code> porque hay elementos no nulos.",
    },
    {
        "id": "n2_14",
        "level": 2,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Detector de palíndromos",
        "prompt": "Define <code>es_palindromo(texto)</code> que devuelva <code>True</code> si el texto se lee igual al derecho y al revés ignorando espacios y mayúsculas/minúsculas.",
        "solution": (
            "def es_palindromo(texto):\n"
            "    limpio = texto.replace(' ', '').lower()\n"
            "    return limpio == limpio[::-1]"
        ),
        "starter": "def es_palindromo(texto):\n    limpio = texto.replace(' ', '').lower()\n    return ___\n",
        "test_fn": _test_es_palindromo,
        "hint": "Antes de comparar el texto con su versión invertida, normaliza el formato eliminando espacios y unificando mayúsculas y minúsculas.",
        "explanation": "Limpiar espacios y unificar mayúsculas permite validar palíndromos de frases completas.",
    },
    {
        "id": "n2_15",
        "level": 2,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Manejo de excepciones (try/except)",
        "prompt": "Define <code>division_segura(a, b)</code> que devuelva <code>a / b</code>, o <code>None</code> cuando ocurra <code>ZeroDivisionError</code>.",
        "solution": (
            "def division_segura(a, b):\n"
            "    try:\n"
            "        return a / b\n"
            "    except ZeroDivisionError:\n"
            "        return None"
        ),
        "starter": "def division_segura(a, b):\n    try:\n        return ___\n    except ZeroDivisionError:\n        return None\n",
        "test_fn": _test_division_segura,
        "hint": "Usa un bloque de manejo de excepciones alrededor de la operación aritmética para capturar específicamente el error de división por cero y devolver el valor alternativo.",
        "explanation": "Capturar excepciones específicas evita ocultar errores inesperados.",
    },
    {
        "id": "n2_16",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Invertir clave y valor en un dict",
        "prompt": "Crea un diccionario nuevo invirtiendo las claves y valores de <code>codigos</code> (el país como clave y el código como valor).",
        "env_fn": _env_codigos,
        "solution": "{v: k for k, v in codigos.items()}",
        "starter": "{___: ___ for k, v in codigos.items()}",
        "hint": "Itera sobre los pares clave-valor del diccionario original e intercambia sus roles al construir el nuevo diccionario.",
        "explanation": "<code>{v: k for k, v in codigos.items()}</code> invierte pares clave-valor en una línea.",
    },
    {
        "id": "n2_17",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Copia superficial vs profunda",
        "prompt": "Si <code>a = [[1, 2], [3, 4]]</code> y haces <code>b = a.copy(); b[0].append(99)</code>, ¿qué contiene <code>a[0]</code>?",
        "options": [
            "<code>[1, 2]</code>",
            "<code>[1, 2, 99]</code>",
            "<code>[99]</code>",
            "Lanza <code>RuntimeError</code>",
        ],
        "answer_index": 1,
        "hint": "Piensa en la diferencia entre copiar solo la referencia externa de una lista y duplicar también las listas anidadas que viven dentro de ella.",
        "explanation": "Ambas listas apuntan a la misma sublista interna; para clonar niveles anidados se necesita <code>copy.deepcopy()</code>.",
    },
    {
        "id": "n2_18",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Agrupar palabras por inicial",
        "prompt": "Agrupa las cadenas de <code>palabras</code> en un diccionario cuya clave sea su primera letra y el valor una lista con esas palabras.",
        "env_fn": _env_agrupar,
        "solution": (
            "grupos = {}\n"
            "for p in palabras:\n"
            "    grupos.setdefault(p[0], []).append(p)\n"
            "resultado = grupos"
        ),
        "starter": (
            "grupos = {}\n"
            "for p in palabras:\n"
            "    grupos.setdefault(___, []).append(p)\n"
            "resultado = grupos\n"
        ),
        "hint": "Recorre cada palabra usando su primer carácter como clave y asegúrate de inicializar una lista vacía la primera vez que aparezca esa clave antes de agregar el elemento.",
        "explanation": "<code>setdefault()</code> inicializa la lista solo la primera vez que aparece cada inicial.",
    },
    {
        "id": "n2_19",
        "level": 2,
        "kind": "mcq",
        "points": 50,
        "title": "Ámbito de variables (LEGB)",
        "prompt": "Dentro de una función anidada, ¿qué palabra clave permite reasignar una variable definida en la función exterior (ámbito <em>Enclosing</em>)?",
        "options": [
            "<code>global</code>",
            "<code>outer</code>",
            "<code>nonlocal</code>",
            "<code>enclosing</code>",
        ],
        "answer_index": 2,
        "hint": "Recuerda que <code>global</code> apunta al ámbito de módulo, mientras que Python 3 incorporó una palabra clave distinta para modificar variables de un ámbito de función envolvente.",
        "explanation": "<code>nonlocal</code> vincula un nombre al ámbito de la función envolvente más cercana.",
    },
    {
        "id": "n2_20",
        "level": 2,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Extraer números con expresiones regulares",
        "prompt": "Usa el módulo <code>re</code> para extraer todos los números de <code>texto</code> como una lista de <strong>enteros</strong> (<code>[42, 3, 150]</code>).",
        "env_fn": _env_regex,
        "solution": '[int(x) for x in re.findall(r"\\d+", texto)]',
        "starter": '[int(x) for x in re.findall(r"___", texto)]',
        "hint": "Busca en el módulo <code>re</code> una función que encuentre todas las coincidencias de secuencias de dígitos y recuerda convertir los textos obtenidos al tipo numérico pedido.",
        "explanation": "<code>re.findall</code> encuentra todas las coincidencias sin solapamiento del patrón <code>\\d+</code>.",
    },

    # ===== NIVEL 3: AVANZADO (6 MCQ + 14 Código) =====
    {
        "id": "n3_01",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Expresiones generadoras vs listas",
        "prompt": "¿Cuál es la ventaja principal de <code>(x * x for x in range(10**7))</code> frente a <code>[x * x for x in range(10**7)]</code>?",
        "options": [
            "Se evalúa de forma perezosa (<em>lazy</em>) consumiendo memoria O(1) en lugar de almacenar millones de elementos.",
            "Permite indexar posiciones arbitrarias como <code>gen[500]</code>.",
            "Se ejecuta automáticamente en múltiples hilos de CPU.",
            "Puede recorrerse infinitas veces sin agotarse.",
        ],
        "answer_index": 0,
        "hint": "Compara cuánta memoria se reserva al materializar toda una secuencia de golpe frente a producir cada elemento solo cuando se solicita.",
        "explanation": "Las expresiones generadoras mantienen estado mínimo y calculan cada elemento solo cuando se solicita.",
    },
    {
        "id": "n3_02",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Generador con yield",
        "prompt": "Define una función generadora <code>pares_hasta(n)</code> que produzca con <code>yield</code> los números pares desde <code>0</code> hasta <code>n</code> (inclusive).",
        "solution": (
            "def pares_hasta(n):\n"
            "    for i in range(0, n + 1, 2):\n"
            "        yield i"
        ),
        "starter": "def pares_hasta(n):\n    for i in range(0, n + 1, 2):\n        ___\n",
        "test_fn": _test_pares_hasta,
        "hint": "En lugar de devolver una lista completa con <code>return</code>, usa la palabra clave propia de los generadores dentro de un recorrido con paso de dos en dos, cuidando incluir el límite superior.",
        "explanation": "La presencia de <code>yield</code> transforma la función en una fábrica de generadores.",
    },
    {
        "id": "n3_03",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Closures (funciones fábrica)",
        "prompt": "Define <code>crear_multiplicador(factor)</code> que retorne una nueva función capaz de multiplicar su argumento por <code>factor</code>.",
        "solution": (
            "def crear_multiplicador(factor):\n"
            "    def multiplicar(x):\n"
            "        return x * factor\n"
            "    return multiplicar"
        ),
        "starter": "def crear_multiplicador(factor):\n    # Retorna una función interna o lambda\n",
        "test_fn": _test_crear_multiplicador,
        "hint": "Una función puede definir y devolver otra función interna que recuerde las variables del ámbito exterior donde fue creada.",
        "explanation": "El closure recuerda el valor de <code>factor</code> incluso después de que <code>crear_multiplicador</code> haya retornado.",
    },
    {
        "id": "n3_04",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Decorador personalizado",
        "prompt": "Escribe un decorador <code>duplicar_resultado(fn)</code> que envuelva cualquier función (aceptando <code>*args, **kwargs</code>) y devuelva su resultado multiplicado por <code>2</code>.",
        "solution": (
            "def duplicar_resultado(fn):\n"
            "    @functools.wraps(fn)\n"
            "    def wrapper(*args, **kwargs):\n"
            "        return fn(*args, **kwargs) * 2\n"
            "    return wrapper"
        ),
        "starter": (
            "def duplicar_resultado(fn):\n"
            "    def wrapper(*args, **kwargs):\n"
            "        return ___\n"
            "    return wrapper\n"
        ),
        "test_fn": _test_duplicar_resultado,
        "hint": "Un decorador recibe una función y retorna una función envolvente que reenvía los argumentos posicionales y nombrados a la original para transformar su resultado.",
        "explanation": "Los decoradores reciben una función y retornan un wrapper que extiende su comportamiento.",
    },
    {
        "id": "n3_05",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Uso de @functools.wraps",
        "prompt": "¿Para qué se aplica <code>@functools.wraps(fn)</code> sobre la función <code>wrapper</code> dentro de un decorador?",
        "options": [
            "Para acelerar la ejecución de <code>fn</code> compilándola a C.",
            "Para preservar metadatos originales de <code>fn</code> como <code>__name__</code> y <code>__doc__</code>.",
            "Para convertir automáticamente <code>fn</code> en un generador.",
            "Para evitar que <code>fn</code> reciba argumentos por palabra clave.",
        ],
        "answer_index": 1,
        "hint": "Piensa qué ocurre con el nombre y la documentación de una función cuando queda reemplazada por un <code>wrapper</code> interno si no se copian sus atributos.",
        "explanation": "<code>@functools.wraps(fn)</code> copia los atributos de introspección de la función original al envoltorio.",
    },
    {
        "id": "n3_06",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Clase y encapsulación de estado",
        "prompt": "Define la clase <code>CuentaBancaria(saldo_inicial=0)</code> con atributo <code>self.saldo</code>, método <code>depositar(monto)</code> y método <code>retirar(monto)</code> (que lance <code>ValueError</code> si <code>monto &gt; self.saldo</code>).",
        "solution": (
            "class CuentaBancaria:\n"
            "    def __init__(self, saldo_inicial=0):\n"
            "        self.saldo = saldo_inicial\n\n"
            "    def depositar(self, monto):\n"
            "        self.saldo += monto\n\n"
            "    def retirar(self, monto):\n"
            "        if monto > self.saldo:\n"
            "            raise ValueError('Saldo insuficiente')\n"
            "        self.saldo -= monto"
        ),
        "starter": (
            "class CuentaBancaria:\n"
            "    def __init__(self, saldo_inicial=0):\n"
            "        self.saldo = saldo_inicial\n\n"
            "    def depositar(self, monto):\n"
            "        ...\n\n"
            "    def retirar(self, monto):\n"
            "        ...\n"
        ),
        "test_fn": _test_cuenta_bancaria,
        "hint": "Antes de descontar el monto en el retiro, valida que haya fondos suficientes y lanza la excepción pedida si no se cumple la condición.",
        "explanation": "Las clases agrupan estado (<code>self.saldo</code>) y reglas de negocio invariantes en métodos.",
    },
    {
        "id": "n3_07",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Propiedades calculadas con @property",
        "prompt": "Crea la clase <code>Rectangulo(ancho, alto)</code> con atributos <code>self.ancho</code> y <code>self.alto</code>, y dos <code>@property</code> llamadas <code>area</code> y <code>perimetro</code>.",
        "solution": (
            "class Rectangulo:\n"
            "    def __init__(self, ancho, alto):\n"
            "        self.ancho = ancho\n"
            "        self.alto = alto\n\n"
            "    @property\n"
            "    def area(self):\n"
            "        return self.ancho * self.alto\n\n"
            "    @property\n"
            "    def perimetro(self):\n"
            "        return 2 * (self.ancho + self.alto)"
        ),
        "starter": (
            "class Rectangulo:\n"
            "    def __init__(self, ancho, alto):\n"
            "        self.ancho = ancho\n"
            "        self.alto = alto\n\n"
            "    @property\n"
            "    def area(self):\n"
            "        ...\n"
        ),
        "test_fn": _test_rectangulo,
        "hint": "El decorador de propiedades permite definir métodos que se calculan dinámicamente al leerse como si fueran atributos simples, sin paréntesis.",
        "explanation": "<code>@property</code> expone atributos calculados dinámicamente sin romper la interfaz de acceso.",
    },
    {
        "id": "n3_08",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Sobrecarga de operadores (dunder methods)",
        "prompt": "Define la clase <code>Vector2D(x, y)</code> implementando <code>__add__</code> (suma vectorial devolviendo un nuevo <code>Vector2D</code>) y <code>__eq__</code> (igualdad por coordenadas).",
        "solution": (
            "class Vector2D:\n"
            "    def __init__(self, x, y):\n"
            "        self.x = x\n"
            "        self.y = y\n\n"
            "    def __add__(self, other):\n"
            "        return Vector2D(self.x + other.x, self.y + other.y)\n\n"
            "    def __eq__(self, other):\n"
            "        return isinstance(other, Vector2D) and self.x == other.x and self.y == other.y"
        ),
        "starter": (
            "class Vector2D:\n"
            "    def __init__(self, x, y):\n"
            "        self.x = x\n"
            "        self.y = y\n\n"
            "    def __add__(self, other):\n"
            "        ...\n\n"
            "    def __eq__(self, other):\n"
            "        ...\n"
        ),
        "test_fn": _test_vector2d,
        "hint": "Los métodos especiales aritméticos deben construir y retornar una nueva instancia con los componentes combinados, mientras que la igualdad compara ambos atributos entre objetos compatibles.",
        "explanation": "Los métodos especiales (<em>dunder</em>) integran objetos propios con operadores nativos como <code>+</code> y <code>==</code>.",
    },
    {
        "id": "n3_09",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Orden de resolución de métodos (MRO)",
        "prompt": "En herencia múltiple en Python 3, ¿qué algoritmo determina el orden de búsqueda de métodos (<code>Clase.mro()</code>)?",
        "options": [
            "Búsqueda en anchura simple sin orden topológico.",
            "Linealización C3.",
            "Orden alfabético de las clases base.",
            "Solo busca en la primera clase padre e ignora las demás.",
        ],
        "answer_index": 1,
        "hint": "Piensa en el nombre del algoritmo de linealización introducido en Python para resolver jerarquías de herencia múltiple preservando el orden local y la monotonicidad.",
        "explanation": "Python 3 utiliza linealización C3 para garantizar monotonicidad y orden consistente en jerarquías diamante.",
    },
    {
        "id": "n3_10",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Herencia y super()",
        "prompt": "Se proporciona la clase base <code>Empleado(nombre, salario)</code>. Define la subclase <code>Gerente(Empleado)</code> cuyo <code>__init__(self, nombre, salario, bono)</code> llame a <code>super().__init__(nombre, salario)</code>, guarde <code>self.bono</code> y sobrescriba <code>salario_total()</code> para devolver <code>self.salario + self.bono</code>.",
        "env_fn": _env_empleado,
        "solution": (
            "class Gerente(Empleado):\n"
            "    def __init__(self, nombre, salario, bono):\n"
            "        super().__init__(nombre, salario)\n"
            "        self.bono = bono\n\n"
            "    def salario_total(self):\n"
            "        return self.salario + self.bono"
        ),
        "starter": (
            "class Gerente(Empleado):\n"
            "    def __init__(self, nombre, salario, bono):\n"
            "        super().__init__(___, ___)\n"
            "        self.bono = bono\n\n"
            "    def salario_total(self):\n"
            "        ...\n"
        ),
        "test_fn": _test_gerente,
        "hint": "Reutiliza la inicialización de la clase padre mediante <code>super()</code> antes de asignar el atributo propio de la subclase, y suma ambos componentes al calcular el total.",
        "explanation": "<code>super()</code> delega la inicialización a la clase base siguiendo el MRO.",
    },
    {
        "id": "n3_11",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Dataclass inmutable (@dataclass)",
        "prompt": "Define una dataclass <strong>inmutable</strong> (<code>@dataclass(frozen=True)</code>) llamada <code>Producto</code> con campos <code>nombre: str</code>, <code>precio: float</code> y <code>cantidad: int = 1</code>, y un método <code>subtotal(self)</code> que retorne <code>self.precio * self.cantidad</code>.",
        "solution": (
            "@dataclasses.dataclass(frozen=True)\n"
            "class Producto:\n"
            "    nombre: str\n"
            "    precio: float\n"
            "    cantidad: int = 1\n\n"
            "    def subtotal(self):\n"
            "        return self.precio * self.cantidad"
        ),
        "starter": (
            "from dataclasses import dataclass\n\n"
            "@dataclass(frozen=True)\n"
            "class Producto:\n"
            "    nombre: str\n"
            "    precio: float\n"
            "    cantidad: int = 1\n\n"
            "    def subtotal(self):\n"
            "        ...\n"
        ),
        "test_fn": _test_producto_dataclass,
        "hint": "Revisa las opciones del decorador de dataclasses para impedir mutaciones tras la creación y recuerda que los campos con valor por defecto van después de los obligatorios.",
        "explanation": "<code>@dataclass(frozen=True)</code> genera <code>__init__</code>, <code>__repr__</code>, <code>__eq__</code> y bloquea mutaciones.",
    },
    {
        "id": "n3_12",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Protocolo de Context Manager",
        "prompt": "¿Qué par de métodos debe implementar una clase para utilizarse en una sentencia <code>with obj:</code>?",
        "options": [
            "<code>__open__</code> y <code>__close__</code>",
            "<code>__start__</code> y <code>__stop__</code>",
            "<code>__enter__</code> y <code>__exit__</code>",
            "<code>__init__</code> y <code>__del__</code>",
        ],
        "answer_index": 2,
        "hint": "Un gestor de contexto define un par de métodos especiales: uno para preparar el recurso al ingresar al bloque y otro para limpiar al salir.",
        "explanation": "El protocolo de gestor de contexto se compone de <code>__enter__</code> y <code>__exit__</code>.",
    },
    {
        "id": "n3_13",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Context manager personalizado",
        "prompt": "Define la clase <code>GestorSeguro</code> que inicialice <code>self.eventos = []</code> en <code>__init__</code>; en <code>__enter__</code> agregue <code>\"inicio\"</code> y retorne <code>self</code>; en <code>__exit__(self, exc_type, exc_val, exc_tb)</code> agregue <code>\"fin\"</code> y retorne <code>True</code> solo si <code>exc_type is ZeroDivisionError</code>.",
        "solution": (
            "class GestorSeguro:\n"
            "    def __init__(self):\n"
            "        self.eventos = []\n\n"
            "    def __enter__(self):\n"
            "        self.eventos.append('inicio')\n"
            "        return self\n\n"
            "    def __exit__(self, exc_type, exc_val, exc_tb):\n"
            "        self.eventos.append('fin')\n"
            "        return exc_type is ZeroDivisionError"
        ),
        "starter": (
            "class GestorSeguro:\n"
            "    def __init__(self):\n"
            "        self.eventos = []\n\n"
            "    def __enter__(self):\n"
            "        ...\n\n"
            "    def __exit__(self, exc_type, exc_val, exc_tb):\n"
            "        ...\n"
        ),
        "test_fn": _test_gestor_seguro,
        "hint": "Registra cada etapa en la lista interna al entrar y al salir del contexto, y recuerda qué valor booleano debe retornar el método de salida para suprimir una excepción.",
        "explanation": "<code>__exit__</code> siempre se ejecuta y controla selectivamente qué excepciones se suprimen.",
    },
    {
        "id": "n3_14",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Memoización con @lru_cache",
        "prompt": "Define una función eficiente <code>fibonacci(n)</code> (p. ej. recursiva con <code>@functools.lru_cache</code> o iterativa) tal que <code>fibonacci(0) == 0</code>, <code>fibonacci(1) == 1</code> y responda al instante para <code>fibonacci(35)</code>.",
        "solution": (
            "from functools import lru_cache\n\n"
            "@lru_cache(maxsize=None)\n"
            "def fibonacci(n):\n"
            "    if n < 2:\n"
            "        return n\n"
            "    return fibonacci(n - 1) + fibonacci(n - 2)"
        ),
        "starter": (
            "from functools import lru_cache\n\n"
            "@lru_cache(maxsize=None)\n"
            "def fibonacci(n):\n"
            "    ...\n"
        ),
        "test_fn": _test_fibonacci,
        "hint": "Para evitar recalcular repetidamente los mismos subproblemas en recursión, combina los casos base con memoización (caché) o implementa un enfoque iterativo acumulando los dos valores previos.",
        "explanation": "La memoización reduce la complejidad exponencial O(2^n) a tiempo lineal O(n).",
    },
    {
        "id": "n3_15",
        "level": 3,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Reducción con functools.reduce",
        "prompt": "Calcula el producto acumulado de todos los números en <code>factores</code> usando <code>functools.reduce</code> (o <code>math.prod</code>).",
        "env_fn": _env_reduce,
        "solution": "functools.reduce(lambda a, b: a * b, factores)",
        "starter": "functools.reduce(lambda a, b: ___, factores)",
        "hint": "Piensa en cómo aplicar una operación binaria de multiplicación de forma acumulativa sobre toda la secuencia, pasando una función de dos argumentos al reductor.",
        "explanation": "<code>reduce</code> aplica una función binaria de forma acumulativa de izquierda a derecha.",
    },
    {
        "id": "n3_16",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Fin de un iterador",
        "prompt": "¿Qué excepción lanza internamente la función <code>next(iterador)</code> cuando ya no quedan más elementos?",
        "options": [
            "<code>IndexError</code>",
            "<code>EOFError</code>",
            "<code>GeneratorExit</code>",
            "<code>StopIteration</code>",
        ],
        "answer_index": 3,
        "hint": "El bucle <code>for</code> se detiene automáticamente al capturar una excepción específica que los iteradores lanzan cuando se agotan sus elementos.",
        "explanation": "Todo iterador señala su finalización lanzando <code>StopIteration</code>.",
    },
    {
        "id": "n3_17",
        "level": 3,
        "kind": "code",
        "eval_mode": "expr",
        "points": 100,
        "title": "Combinatoria con itertools",
        "prompt": "Genera una lista con todas las combinaciones de <strong>2 elementos</strong> (sin repetición ni orden) de la lista <code>letras</code> usando <code>itertools.combinations</code>.",
        "env_fn": _env_combinations,
        "solution": "list(itertools.combinations(letras, 2))",
        "starter": "list(itertools.combinations(letras, ___))",
        "hint": "El módulo <code>itertools</code> ofrece generadores combinatorios perezosos; recuerda convertir el iterador resultante al tipo de colección solicitado.",
        "explanation": "<code>itertools.combinations</code> produce tuplas únicas en orden lexicográfico sin repetir elementos.",
    },
    {
        "id": "n3_18",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Particionar listas en bloques",
        "prompt": "Define <code>dividir_en_bloques(lista, tamano)</code> que divida <code>lista</code> en sublistas de longitud máxima <code>tamano</code>.",
        "solution": (
            "def dividir_en_bloques(lista, tamano):\n"
            "    return [lista[i:i + tamano] for i in range(0, len(lista), tamano)]"
        ),
        "starter": "def dividir_en_bloques(lista, tamano):\n    return [lista[i:i + tamano] for i in range(0, ___, ___)]\n",
        "test_fn": _test_dividir_bloques,
        "hint": "Avanza los índices dando saltos iguales al tamaño del bloque y extrae en cada iteración una porción (slice) de esa longitud.",
        "explanation": "El slicing de listas maneja automáticamente el último bloque cuando su longitud es menor que <code>tamano</code>.",
    },
    {
        "id": "n3_19",
        "level": 3,
        "kind": "mcq",
        "points": 50,
        "title": "Complejidad de búsqueda (in)",
        "prompt": "¿Cuál es la complejidad temporal promedio de comprobar <code>x in coleccion</code> en un <code>set</code> o <code>dict</code> frente a una <code>list</code>?",
        "options": [
            "O(n) en set/dict y O(1) en list.",
            "O(1) en set/dict (tabla hash) y O(n) en list.",
            "O(log n) en ambos casos.",
            "O(n²) en dict y O(n) en set.",
        ],
        "answer_index": 1,
        "hint": "Compara cómo busca un elemento una estructura basada en tabla hash frente a una secuencia que requiere recorrido lineal.",
        "explanation": "La búsqueda por hash es O(1) en promedio, mientras que en una lista requiere recorrido lineal O(n).",
    },
    {
        "id": "n3_20",
        "level": 3,
        "kind": "code",
        "eval_mode": "tests",
        "points": 100,
        "title": "Paréntesis balanceados con pila",
        "prompt": "Define <code>parentesis_balanceados(cadena)</code> que devuelva <code>True</code> si todos los signos <code>()</code>, <code>[]</code> y <code>{}</code> de <code>cadena</code> están correctamente balanceados y anidados (ignorando otros caracteres).",
        "solution": (
            "def parentesis_balanceados(cadena):\n"
            "    pares = {')': '(', ']': '[', '}': '{'}\n"
            "    aperturas = set(pares.values())\n"
            "    pila = []\n"
            "    for ch in cadena:\n"
            "        if ch in aperturas:\n"
            "            pila.append(ch)\n"
            "        elif ch in pares:\n"
            "            if not pila or pila.pop() != pares[ch]:\n"
            "                return False\n"
            "    return len(pila) == 0"
        ),
        "starter": (
            "def parentesis_balanceados(cadena):\n"
            "    pares = {')': '(', ']': '[', '}': '{'}\n"
            "    pila = []\n"
            "    # Recorre cada carácter de cadena\n"
        ),
        "test_fn": _test_parentesis_balanceados,
        "hint": "Usa una estructura LIFO (pila): guarda cada símbolo de apertura y, al encontrar uno de cierre, comprueba que corresponda con el último abierto y que la pila quede vacía al final.",
        "explanation": "Una pila LIFO (<code>list.append</code> / <code>list.pop</code>) resuelve validación de anidamiento en O(n).",
    },
]

CHALLENGE_BY_ID = {c["id"]: c for c in CHALLENGES}
LEVEL_CHALLENGES = {
    1: [c for c in CHALLENGES if c["level"] == 1],
    2: [c for c in CHALLENGES if c["level"] == 2],
    3: [c for c in CHALLENGES if c["level"] == 3],
}


# ---------- Evaluador AST seguro de código Python ----------
_FORBIDDEN_IMPORTS = {
    "os",
    "sys",
    "subprocess",
    "pathlib",
    "sqlite3",
    "shutil",
    "socket",
    "http",
    "urllib",
    "importlib",
    "builtins",
    "ctypes",
    "pickle",
    "gc",
    "inspect",
    "io",
}
_FORBIDDEN_CALLS = {
    "open",
    "__import__",
    "eval",
    "exec",
    "compile",
    "input",
    "breakpoint",
    "globals",
    "locals",
    "vars",
    "getattr",
    "setattr",
    "delattr",
}
_FORBIDDEN_ATTRS = {
    "__subclasses__",
    "__globals__",
    "__builtins__",
    "__code__",
    "__import__",
    "__loader__",
    "__spec__",
    "__mro__",
    "__bases__",
    "__dict__",
    "__class__",
}


def _validate_ast(code_str):
    tree = ast.parse(code_str, mode="exec")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name.split(".")[0]
                if mod in _FORBIDDEN_IMPORTS:
                    raise ValueError(f"Importación no permitida en el reto: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mod = node.module.split(".")[0]
                if mod in _FORBIDDEN_IMPORTS:
                    raise ValueError(f"Importación no permitida en el reto: {node.module}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _FORBIDDEN_CALLS:
                raise ValueError(f"Llamada no permitida en el reto: {node.func.id}()")
        elif isinstance(node, ast.Attribute):
            if node.attr in _FORBIDDEN_ATTRS:
                raise ValueError(f"Acceso a atributo restringido en el reto: {node.attr}")
    return tree


def _build_namespace(env_vars):
    ns = {
        "re": re,
        "math": math,
        "functools": functools,
        "itertools": itertools,
        "collections": collections,
        "dataclasses": dataclasses,
        "copy": copy,
    }
    for k, v in env_vars.items():
        if isinstance(v, type):
            ns[k] = v
        else:
            ns[k] = copy.deepcopy(v)
    return ns


def _eval_python_expr(code_str, env_vars):
    code_clean = code_str.strip()
    if not code_clean:
        raise ValueError("El código está vacío.")

    tree = _validate_ast(code_clean)
    ns = _build_namespace(env_vars)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
            expr_ast = ast.Expression(body=tree.body[0].value)
            ast.fix_missing_locations(expr_ast)
            return eval(compile(expr_ast, "<reto>", "eval"), ns), buf.getvalue()

        if tree.body and isinstance(tree.body[-1], ast.Expr):
            prefix = ast.Module(body=tree.body[:-1], type_ignores=[])
            last_expr = ast.Expression(body=tree.body[-1].value)
            ast.fix_missing_locations(prefix)
            ast.fix_missing_locations(last_expr)
            exec(compile(prefix, "<reto>", "exec"), ns)
            return eval(compile(last_expr, "<reto>", "eval"), ns), buf.getvalue()

        exec(compile(tree, "<reto>", "exec"), ns)
        if "resultado" in ns:
            return ns["resultado"], buf.getvalue()
        if "result" in ns:
            return ns["result"], buf.getvalue()

    raise ValueError("Escribe una expresión Python o asigna el resultado a la variable `resultado`.")


def _eval_python_tests(code_str, env_vars, test_fn):
    code_clean = code_str.strip()
    if not code_clean:
        raise ValueError("El código está vacío.")

    tree = _validate_ast(code_clean)
    ns = _build_namespace(env_vars)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(tree, "<reto>", "exec"), ns)
        rows = test_fn(ns)
    return rows, buf.getvalue()


def _compare_python_values(actual, expected):
    if isinstance(expected, bool):
        if not isinstance(actual, bool):
            return False, f"Se esperaba un bool ({expected!r}), pero obtuviste {type(actual).__name__} ({actual!r})."
        if actual is expected:
            return True, ""
        return False, f"Se esperaba {expected!r}, pero obtuviste {actual!r}."

    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            return False, f"Se esperaba un valor numérico, pero obtuviste {type(actual).__name__}."
        if isinstance(expected, int) and isinstance(actual, int):
            if actual == expected:
                return True, ""
            return False, f"Valor esperado: {expected!r}, pero tu código devolvió {actual!r}."
        if math.isclose(float(actual), float(expected), rel_tol=1e-4, abs_tol=1e-6):
            return True, ""
        return False, f"Valor esperado: {expected!r}, pero tu código devolvió {actual!r}."

    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False, f"Se esperaba un dict, pero obtuviste {type(actual).__name__}."
        if set(actual.keys()) != set(expected.keys()):
            return False, f"Claves esperadas: {list(expected.keys())!r}, obtenidas: {list(actual.keys())!r}."
        for k in expected:
            ok, msg = _compare_python_values(actual[k], expected[k])
            if not ok:
                return False, f"En la clave {k!r}: {msg}"
        return True, ""

    if isinstance(expected, (list, tuple)):
        if type(actual) is not type(expected):
            return False, f"Se esperaba {type(expected).__name__}, pero obtuviste {type(actual).__name__}."
        if len(actual) != len(expected):
            return False, f"Se esperaban {len(expected)} elementos, pero obtuviste {len(actual)}."
        for idx, (a_item, e_item) in enumerate(zip(actual, expected)):
            ok, msg = _compare_python_values(a_item, e_item)
            if not ok:
                return False, f"En índice {idx}: {msg}"
        return True, ""

    if isinstance(expected, set):
        if not isinstance(actual, set):
            return False, f"Se esperaba un set, pero obtuviste {type(actual).__name__}."
        if actual == expected:
            return True, ""
        return False, f"Conjunto esperado: {expected!r}, obtenido: {actual!r}."

    if type(actual) is not type(expected):
        return False, f"Se esperaba {type(expected).__name__}, pero obtuviste {type(actual).__name__}."

    if actual == expected:
        return True, ""
    return False, f"Se esperaba {expected!r}, pero obtuviste {actual!r}."


def _format_var_preview(name, val):
    if isinstance(val, type):
        return {
            "name": name,
            "type_name": "class",
            "repr_text": f"class {val.__name__}(nombre, salario) -> salario_total()",
        }
    return {
        "name": name,
        "type_name": type(val).__name__,
        "repr_text": repr(val),
    }


def _render_tests_table_html(rows, include_actual=False):
    headers = ["Caso de prueba", "Esperado"]
    if include_actual:
        headers.extend(["Obtenido", "Estado"])
    thead = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in headers)
    body_rows = []
    for label, exp_str, got_str, ok in rows:
        cells = f"<td><code>{html.escape(label)}</code></td><td><code>{html.escape(exp_str)}</code></td>"
        if include_actual:
            status_cls = "test-ok" if ok else "test-err"
            status_txt = "OK" if ok else "Fallo"
            cells += f"<td><code>{html.escape(got_str)}</code></td><td><span class='{status_cls}'>{status_txt}</span></td>"
        body_rows.append(f"<tr>{cells}</tr>")
    caption = "Resultados de evaluación" if include_actual else "Casos de prueba que debe superar tu solución"
    return (
        f'<table class="df-table"><caption>{caption}</caption>'
        f"<thead><tr>{thead}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table>"
    )


def _serialize_challenge(ch, index_in_level, total_in_level, is_recovery=False):
    payload = {
        "id": ch["id"],
        "level": ch["level"],
        "level_name": LEVEL_NAMES[ch["level"]],
        "kind": ch["kind"],
        "points": ch["points"],
        "title": ch["title"],
        "prompt_html": ch["prompt"],
        "index_in_level": index_in_level,
        "total_in_level": total_in_level,
        "is_recovery": is_recovery,
    }
    if ch["kind"] == "mcq":
        payload["options"] = ch["options"]
    else:
        ds = ch["env_fn"]() if "env_fn" in ch else {}
        payload["starter"] = ch.get("starter", "")
        payload["eval_mode"] = ch.get("eval_mode", "expr")
        payload["input_vars"] = [_format_var_preview(k, v) for k, v in ds.items()]

        if payload["eval_mode"] == "expr":
            expected, _ = _eval_python_expr(ch["solution"], ds)
            payload["expected_type"] = type(expected).__name__
            payload["expected_preview_html"] = f"<code>{html.escape(repr(expected))}</code>"
        else:
            rows, _ = _eval_python_tests(ch["solution"], ds, ch["test_fn"])
            payload["expected_preview_html"] = _render_tests_table_html(rows, include_actual=False)
    return payload


def _find_next_unseen_challenge(seen_ids, start_level):
    seen_set = set(seen_ids or ())
    from_lvl = max(1, min(3, int(start_level)))
    for lvl in range(from_lvl, 4):
        pool = LEVEL_CHALLENGES[lvl]
        for idx, ch in enumerate(pool):
            if ch["id"] not in seen_set:
                return lvl, idx, ch
    return None


def _pick_challenge_for_session(session_id, preserve_state=False):
    rt = _SESSION_RUNTIME.get(session_id)
    if not rt:
        return None
    if not preserve_state:
        rt["hint_used_current"] = False
        rt["solved_current"] = False
    session = rt["session"]
    lvl = int(session["nivel_actual"])
    seen_ids = rt.setdefault("seen_ids", [])

    if preserve_state:
        active_id = rt.get("active_challenge_id")
        if rt.get("exhausted") or active_id == "":
            return None
        if active_id and active_id in CHALLENGE_BY_ID:
            ch = CHALLENGE_BY_ID[active_id]
            ch_lvl = int(ch["level"])
            pool = LEVEL_CHALLENGES[ch_lvl]
            pos = next((i for i, item in enumerate(pool) if item["id"] == active_id), 0)
            if ch["id"] not in seen_ids:
                seen_ids.append(ch["id"])
            rt["cursors"][ch_lvl] = pos
            return _serialize_challenge(ch, pos + 1, len(pool), is_recovery=False)

    nxt = _find_next_unseen_challenge(seen_ids, lvl)
    if nxt is None:
        session["estado"] = "finalizado"
        rt["active_challenge_id"] = ""
        rt["exhausted"] = True
        return None

    next_lvl, next_idx, ch = nxt
    session["nivel_actual"] = next_lvl
    rt["cursors"][next_lvl] = next_idx
    rt["active_challenge_id"] = ch["id"]
    rt["exhausted"] = False
    if ch["id"] not in seen_ids:
        seen_ids.append(ch["id"])
    return _serialize_challenge(ch, next_idx + 1, len(LEVEL_CHALLENGES[next_lvl]), is_recovery=False)


# ---------- API expuesta a JavaScript ----------
def py_sync_session(session_json):
    session = json.loads(str(session_json))
    sid = session["id_sesion"]
    raw_rt = session.get("runtime_state") or {}
    if isinstance(raw_rt, str):
        try:
            raw_rt = json.loads(raw_rt)
        except Exception:
            raw_rt = {}
    raw_cursors = raw_rt.get("cursors") or {}
    raw_recovery = raw_rt.get("recovery") or {}
    cursors = {
        1: int(raw_cursors.get("1", raw_cursors.get(1, 0))),
        2: int(raw_cursors.get("2", raw_cursors.get(2, 0))),
        3: int(raw_cursors.get("3", raw_cursors.get(3, 0))),
    }
    recovery = {
        1: bool(raw_recovery.get("1", raw_recovery.get(1, False))),
        2: bool(raw_recovery.get("2", raw_recovery.get(2, False))),
        3: bool(raw_recovery.get("3", raw_recovery.get(3, False))),
    }
    clean_session = {k: v for k, v in session.items() if k not in ("runtime_state", "session_token")}
    lvl = int(clean_session.get("nivel_actual", 1))

    raw_seen = raw_rt.get("seen_ids")
    seen_ids = []
    seen_set = set()

    def _add_seen(cid):
        if isinstance(cid, str) and cid in CHALLENGE_BY_ID and cid not in seen_set:
            seen_set.add(cid)
            seen_ids.append(cid)

    if isinstance(raw_seen, list):
        for cid in raw_seen:
            _add_seen(cid)
    else:
        for l in (1, 2, 3):
            pool_l = LEVEL_CHALLENGES[l]
            if recovery[l]:
                for item in pool_l:
                    _add_seen(item["id"])
            elif l < lvl or cursors[l] > 0:
                limit = min(len(pool_l), cursors[l] + 1)
                for item in pool_l[:limit]:
                    _add_seen(item["id"])

    exhausted = bool(raw_rt.get("exhausted", False))
    raw_active = raw_rt.get("active_challenge_id")
    if exhausted and raw_active == "":
        active_id = ""
    elif isinstance(raw_active, str) and raw_active in CHALLENGE_BY_ID:
        active_id = raw_active
        _add_seen(active_id)
    else:
        nxt = _find_next_unseen_challenge(seen_ids, lvl)
        if nxt:
            active_id = nxt[2]["id"]
            _add_seen(active_id)
        else:
            active_id = ""

    solved_current = bool(raw_rt.get("solved_current", False))
    hint_used_current = bool(raw_rt.get("hint_used_current", False))
    streak_no_hint = int(raw_rt.get("streak_no_hint", 0))
    event_seq = int(clean_session.get("event_seq", 0))

    _SESSION_RUNTIME[sid] = {
        "session": clean_session,
        "cursors": cursors,
        "recovery": {1: False, 2: False, 3: False},
        "seen_ids": seen_ids,
        "active_challenge_id": active_id,
        "solved_current": solved_current,
        "hint_used_current": hint_used_current,
        "streak_no_hint": streak_no_hint,
        "exhausted": exhausted,
        "event_seq": event_seq,
    }
    challenge = None
    if clean_session.get("estado") not in ("completado", "tiempo_agotado", "finalizado"):
        challenge = _pick_challenge_for_session(sid, preserve_state=True)
    hint_html = ""
    if hint_used_current and challenge and challenge["id"] in CHALLENGE_BY_ID:
        hint_html = CHALLENGE_BY_ID[challenge["id"]]["hint"]
    return json.dumps(
        {
            "ok": True,
            "session": clean_session,
            "challenge": challenge,
            "solved_current": solved_current,
            "hint_used_current": hint_used_current,
            "hint_html": hint_html,
            "streak_no_hint": streak_no_hint,
            "event_seq": event_seq,
        }
    )


def py_start_session(session_json):
    return py_sync_session(session_json)


def py_use_hint(session_id, challenge_id):
    rt = _SESSION_RUNTIME.get(session_id)
    ch = CHALLENGE_BY_ID.get(challenge_id)
    if not rt or not ch:
        return json.dumps({"ok": False, "ignored": True, "hint_html": "Reto no encontrado."})

    session = rt["session"]
    if session.get("estado") in ("completado", "tiempo_agotado", "finalizado") or rt.get("solved_current") or rt.get("hint_used_current"):
        return json.dumps(
            {"ok": False, "ignored": True, "hint_html": "La pista ya fue solicitada o la sesión finalizó."}
        )
    if rt.get("active_challenge_id") and challenge_id != rt["active_challenge_id"]:
        return json.dumps({"ok": False, "ignored": True, "hint_html": "El reto no coincide con el reto activo."})

    prev_seq = int(rt.get("event_seq", 0))
    lvl = int(session["nivel_actual"])
    col = f"puntaje_n{lvl}"
    session[col] = max(0, int(session[col]) - HINT_PENALTY)
    session["puntaje"] = int(session["puntaje_n1"]) + int(session["puntaje_n2"]) + int(session["puntaje_n3"])
    session["pistas_usadas"] = int(session.get("pistas_usadas", 0)) + 1

    rt["hint_used_current"] = True
    rt["streak_no_hint"] = 0
    rt["event_seq"] = prev_seq + 1
    session["event_seq"] = rt["event_seq"]

    return json.dumps(
        {
            "ok": True,
            "hint_html": ch["hint"],
            "action": {
                "type": "hint",
                "challenge_id": ch["id"],
                "expected_seq": prev_seq,
            },
            "session": session,
        }
    )


def py_submit_answer(payload_json):
    data = json.loads(str(payload_json))
    session_id = data["session_id"]
    challenge_id = data["challenge_id"]
    answer = data["answer"]

    rt = _SESSION_RUNTIME.get(session_id)
    ch = CHALLENGE_BY_ID.get(challenge_id)
    if not rt or not ch:
        return json.dumps({"ok": False, "ignored": True, "correct": False, "feedback_html": "Sesión o reto inválido."})

    session = rt["session"]
    lvl = int(session["nivel_actual"])
    if session.get("estado") in ("completado", "tiempo_agotado", "finalizado"):
        return json.dumps({"ok": False, "ignored": True, "correct": False, "feedback_html": "La sesión ya finalizó."})
    if rt.get("solved_current"):
        return json.dumps(
            {
                "ok": False,
                "ignored": True,
                "correct": False,
                "feedback_html": "Este reto ya fue completado. Avanza al siguiente reto.",
            }
        )
    if rt.get("active_challenge_id") and challenge_id != rt["active_challenge_id"]:
        return json.dumps(
            {
                "ok": False,
                "ignored": True,
                "correct": False,
                "feedback_html": "El reto enviado no coincide con el reto activo.",
            }
        )
    if int(ch["level"]) != lvl:
        return json.dumps(
            {
                "ok": False,
                "ignored": True,
                "correct": False,
                "feedback_html": "El reto no corresponde al nivel actual.",
            }
        )

    col = f"puntaje_n{lvl}"
    current_lvl_pts = int(session[col])

    correct = False
    feedback_html = ""

    if ch["kind"] == "mcq":
        try:
            chosen = int(answer)
        except Exception:
            chosen = -1
        if chosen == ch["answer_index"]:
            correct = True
            feedback_html = (
                f"<strong>¡Correcto! (+{ch['points']} pts)</strong>"
                f"<p style='margin:0.35rem 0 0;'>{ch['explanation']}</p>"
            )
        else:
            correct = False
            feedback_html = (
                f"<strong>Respuesta incorrecta (−{ERROR_PENALTY} pts).</strong>"
                f"<p style='margin:0.35rem 0 0;'>Revisa las opciones o pide una pista.</p>"
            )
    else:
        ds = ch["env_fn"]() if "env_fn" in ch else {}
        eval_mode = ch.get("eval_mode", "expr")
        try:
            if eval_mode == "expr":
                expected, _ = _eval_python_expr(ch["solution"], ds)
                actual, stdout_txt = _eval_python_expr(str(answer), ds)
                is_ok, diff_msg = _compare_python_values(actual, expected)
                stdout_block = (
                    f"<pre>Salida impresa:\n{html.escape(stdout_txt.strip())}</pre>"
                    if stdout_txt.strip()
                    else ""
                )
                if is_ok:
                    correct = True
                    feedback_html = (
                        f"<strong>¡Excelente! Tu código Python pasó la validación (+{ch['points']} pts).</strong>"
                        f"<p style='margin:0.35rem 0 0;'>{ch['explanation']}</p>"
                        f"<pre>Resultado ({html.escape(type(actual).__name__)}): {html.escape(repr(actual))}</pre>"
                        f"{stdout_block}"
                    )
                else:
                    correct = False
                    feedback_html = (
                        f"<strong>Resultado incorrecto (−{ERROR_PENALTY} pts).</strong>"
                        f"<p style='margin:0.35rem 0 0;'>{html.escape(diff_msg)}</p>"
                        f"<pre>Tu resultado ({html.escape(type(actual).__name__)}): {html.escape(repr(actual))}</pre>"
                        f"{stdout_block}"
                    )
            else:
                rows, stdout_txt = _eval_python_tests(str(answer), ds, ch["test_fn"])
                all_ok = all(ok for _, _, _, ok in rows)
                table_html = _render_tests_table_html(rows, include_actual=True)
                stdout_block = (
                    f"<pre>Salida impresa:\n{html.escape(stdout_txt.strip())}</pre>"
                    if stdout_txt.strip()
                    else ""
                )
                if all_ok:
                    correct = True
                    feedback_html = (
                        f"<strong>¡Excelente! Todos los casos de prueba pasaron (+{ch['points']} pts).</strong>"
                        f"<p style='margin:0.35rem 0 0;'>{ch['explanation']}</p>"
                        f"<div class='table-wrapper' style='margin-block-start:0.65rem;'>{table_html}</div>"
                        f"{stdout_block}"
                    )
                else:
                    correct = False
                    feedback_html = (
                        f"<strong>Algunos casos de prueba fallaron (−{ERROR_PENALTY} pts).</strong>"
                        f"<div class='table-wrapper' style='margin-block-start:0.65rem;'>{table_html}</div>"
                        f"{stdout_block}"
                    )
        except Exception:
            correct = False
            tb_line = traceback.format_exc().splitlines()[-1]
            feedback_html = (
                f"<strong>Error al ejecutar tu código (−{ERROR_PENALTY} pts).</strong>"
                f"<pre>{html.escape(tb_line)}</pre>"
            )

    if correct:
        session[col] = min(LEVEL_GOAL, current_lvl_pts + int(ch["points"]))
        session["aciertos"] = int(session["aciertos"]) + 1
    else:
        session[col] = max(0, current_lvl_pts - ERROR_PENALTY)
        session["errores"] = int(session["errores"]) + 1

    session["puntaje"] = int(session["puntaje_n1"]) + int(session["puntaje_n2"]) + int(session["puntaje_n3"])

    level_up = False
    game_completed = False
    if correct and session[col] >= LEVEL_GOAL:
        if lvl < 3:
            session["nivel_actual"] = lvl + 1
            level_up = True
        else:
            session["estado"] = "completado"
            game_completed = True

    seen_ids = rt.setdefault("seen_ids", [])
    if ch["id"] not in seen_ids:
        seen_ids.append(ch["id"])

    prev_seq = int(rt.get("event_seq", 0))
    if correct:
        rt["solved_current"] = True
    rt["event_seq"] = prev_seq + 1
    session["event_seq"] = rt["event_seq"]

    return json.dumps(
        {
            "ok": True,
            "correct": correct,
            "feedback_html": feedback_html,
            "level_up": level_up,
            "game_completed": game_completed,
            "action": {
                "type": "answer_correct" if correct else "answer_wrong",
                "challenge_id": ch["id"],
                "expected_seq": prev_seq,
            },
            "session": session,
        }
    )


def py_next_challenge(session_id):
    rt = _SESSION_RUNTIME.get(session_id)
    if not rt:
        return json.dumps({"ok": False, "ignored": True, "challenge": None})
    session = rt["session"]
    if session.get("estado") in ("completado", "tiempo_agotado", "finalizado"):
        return json.dumps({"ok": False, "ignored": True, "challenge": None})
    seen_ids = rt.setdefault("seen_ids", [])
    active_id = rt.get("active_challenge_id")
    if active_id and active_id in CHALLENGE_BY_ID and active_id not in seen_ids:
        seen_ids.append(active_id)
    if not rt.get("solved_current"):
        rt["streak_no_hint"] = 0
    rt["solved_current"] = False
    rt["hint_used_current"] = False
    ch = _pick_challenge_for_session(session_id, preserve_state=False)
    return json.dumps(
        {
            "ok": True,
            "exhausted": ch is None,
            "streak_no_hint": int(rt.get("streak_no_hint", 0)),
            "challenge": ch,
            "session": session,
        }
    )


def py_reset_runtime():
    _SESSION_RUNTIME.clear()
    return json.dumps({"ok": True})


def py_run_self_test():
    """Verifica los 60 retos con sus soluciones de referencia en el intérprete Python real."""
    results = []
    for ch in CHALLENGES:
        if ch["kind"] == "mcq":
            ok = 0 <= ch["answer_index"] < len(ch["options"]) and len(ch["options"]) == 4
            results.append({"id": ch["id"], "ok": ok, "msg": "" if ok else "Índice MCQ inválido"})
        else:
            try:
                ds = ch["env_fn"]() if "env_fn" in ch else {}
                mode = ch.get("eval_mode", "expr")
                if mode == "expr":
                    res, _ = _eval_python_expr(ch["solution"], ds)
                    ok, msg = _compare_python_values(res, res)
                    results.append({"id": ch["id"], "ok": ok, "msg": msg})
                else:
                    rows, _ = _eval_python_tests(ch["solution"], ds, ch["test_fn"])
                    ok = len(rows) > 0 and all(r[3] for r in rows)
                    msg = "" if ok else f"Fallo en test: {rows}"
                    results.append({"id": ch["id"], "ok": ok, "msg": msg})
            except Exception as exc:
                results.append({"id": ch["id"], "ok": False, "msg": str(exc)})
    passed = sum(1 for r in results if r["ok"])
    return json.dumps({"total": len(results), "passed": passed, "details": results})


def calcular_nota_chile(
    puntaje: float, puntaje_max: float = MAX_TOTAL_SCORE, exigencia: float = GRADE_EXIGENCIA
) -> float:
    """Calcula la nota en escala chilena (1.0 a 7.0) con redondeo estándar (ROUND_HALF_UP)."""
    if not (0 <= puntaje <= puntaje_max):
        raise ValueError(f"El puntaje debe estar entre 0 y {puntaje_max}")

    puntaje_corte = puntaje_max * exigencia

    if puntaje < puntaje_corte:
        nota = 1.0 + 3.0 * (puntaje / puntaje_corte)
    else:
        nota = 4.0 + 3.0 * ((puntaje - puntaje_corte) / (puntaje_max - puntaje_corte))

    return float(Decimal(str(nota)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def py_calcular_nota_chile(puntaje, puntaje_max=None, exigencia=None):
    max_ref = float(puntaje_max) if puntaje_max is not None else MAX_TOTAL_SCORE
    exig = float(exigencia) if exigencia is not None else GRADE_EXIGENCIA
    val = float(puntaje)
    clamped = max(0.0, min(max_ref, val))
    return f"{calcular_nota_chile(clamped, max_ref, exig):.1f}"


async def _bootstrap():
    for _name, _fn in [
        ("__pyStartSession", py_start_session),
        ("__pySyncSession", py_sync_session),
        ("__pyUseHint", py_use_hint),
        ("__pySubmitAnswer", py_submit_answer),
        ("__pyNextChallenge", py_next_challenge),
        ("__pyResetRuntime", py_reset_runtime),
        ("__pyRunSelfTest", py_run_self_test),
        ("__pyCalcularNotaChile", py_calcular_nota_chile),
    ]:
        _proxy = create_proxy(_fn)
        _PROXIES.append(_proxy)
        setattr(window, _name, _proxy)

    selftest = json.loads(py_run_self_test())
    window.__onPyReady(
        json.dumps(
            {
                "python": sys.version.split()[0],
                "hint_penalty": HINT_PENALTY,
                "error_penalty": ERROR_PENALTY,
                "selftest": {
                    "total": selftest["total"],
                    "passed": selftest["passed"],
                    "failed": [d for d in selftest["details"] if not d["ok"]],
                },
            }
        )
    )


if _IN_PYSCRIPT:
    asyncio.ensure_future(_bootstrap())


def _run_cli_verification():
    """Suite de verificación local en CPython para comprobar los 60 retos, reglas y seguridad."""
    assert len(CHALLENGES) == 60, f"Se esperaban 60 retos, hay {len(CHALLENGES)}"
    for lvl in (1, 2, 3):
        pool = LEVEL_CHALLENGES[lvl]
        assert len(pool) == 20, f"Nivel {lvl} tiene {len(pool)} retos en vez de 20"
        mcqs = [c for c in pool if c["kind"] == "mcq"]
        codes = [c for c in pool if c["kind"] == "code"]
        assert len(mcqs) == 6, f"Nivel {lvl} tiene {len(mcqs)} MCQ"
        assert len(codes) == 14, f"Nivel {lvl} tiene {len(codes)} retos de código"
        assert all(c["points"] == 50 for c in mcqs)
        assert all(c["points"] == 100 for c in codes)

    selftest = json.loads(py_run_self_test())
    failed = [d for d in selftest["details"] if not d["ok"]]
    assert selftest["passed"] == 60 and not failed, f"Fallaron retos: {failed}"

    # Verificar que todos los retos se serializan correctamente
    for lvl in (1, 2, 3):
        for i, ch in enumerate(LEVEL_CHALLENGES[lvl], start=1):
            ser = _serialize_challenge(ch, i, 20)
            assert ser["id"] == ch["id"]

    # Verificar reglas de puntuación y flujo completo de sesión
    sess = {
        "id_sesion": "test-session",
        "jugador": "Tester",
        "nivel_actual": 1,
        "puntaje": 0,
        "puntaje_n1": 0,
        "puntaje_n2": 0,
        "puntaje_n3": 0,
        "aciertos": 0,
        "errores": 0,
        "pistas_usadas": 0,
        "estado": "en_progreso",
    }
    start = json.loads(py_start_session(json.dumps(sess)))
    assert start["challenge"]["id"] == "n1_01"

    # Error en 0 pts no baja de 0
    r_err = json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_01", "answer": "0"})))
    assert not r_err["correct"] and r_err["session"]["puntaje_n1"] == 0

    # Acierto MCQ +50
    r_ok = json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_01", "answer": "1"})))
    assert r_ok["correct"] and r_ok["session"]["puntaje_n1"] == 50

    # Doble envío del mismo reto resuelto y envío de otro reto deben rechazarse
    r_dup = json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_01", "answer": "1"})))
    assert r_dup["ok"] is False and r_dup.get("ignored") is True
    assert _SESSION_RUNTIME["test-session"]["session"]["puntaje_n1"] == 50
    assert _SESSION_RUNTIME["test-session"]["session"]["aciertos"] == 1
    assert json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_02", "answer": "0"}))).get("ignored") is True

    py_next_challenge("test-session")

    # Pista (-HINT_PENALTY) y bloqueo de doble pista en el mismo reto
    expected_after_hint = max(0, 50 - HINT_PENALTY)
    r_hint = json.loads(py_use_hint("test-session", "n1_02"))
    assert r_hint["session"]["puntaje_n1"] == expected_after_hint
    r_hint2 = json.loads(py_use_hint("test-session", "n1_02"))
    assert r_hint2["ok"] is False and r_hint2.get("ignored") is True
    assert _SESSION_RUNTIME["test-session"]["session"]["puntaje_n1"] == expected_after_hint

    # Error (-ERROR_PENALTY)
    expected_after_err2 = max(0, expected_after_hint - ERROR_PENALTY)
    r_err2 = json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_02", "answer": "123"})))
    assert not r_err2["correct"] and r_err2["session"]["puntaje_n1"] == expected_after_err2

    # py_sync_session restaura exactamente reto, hint_used_current y puntaje tras recarga
    synced = json.loads(py_sync_session(json.dumps({
        **r_err2["session"],
        "runtime_state": {
            "cursors": {1: 1, 2: 0, 3: 0},
            "recovery": {1: False, 2: False, 3: False},
            "active_challenge_id": "n1_02",
            "solved_current": False,
            "hint_used_current": True,
            "streak_no_hint": 0,
        }
    })))
    assert synced["challenge"]["id"] == "n1_02" and synced["hint_used_current"] is True
    assert synced["session"]["puntaje_n1"] == expected_after_err2
    assert json.loads(py_use_hint("test-session", "n1_02")).get("ignored") is True

    # Subida de nivel al llegar a 1000 sin repetir retos ya vistos
    rt = _SESSION_RUNTIME["test-session"]
    rt["session"]["puntaje_n1"] = 950
    r_up = json.loads(py_submit_answer(json.dumps({"session_id": "test-session", "challenge_id": "n1_02", "answer": "(minutos // 60, minutos % 60)"})))
    assert r_up["level_up"] is True and r_up["session"]["puntaje_n1"] == 1000 and r_up["session"]["nivel_actual"] == 2
    n2_after_up = json.loads(py_next_challenge("test-session"))
    assert n2_after_up["challenge"]["id"] == "n2_01"

    # Avance sin responder y bloqueo de retroceso a retos ya vistos
    skip_sess = {
        "id_sesion": "skip-session",
        "jugador": "SkipTester",
        "nivel_actual": 1,
        "puntaje": 0,
        "puntaje_n1": 0,
        "puntaje_n2": 0,
        "puntaje_n3": 0,
        "aciertos": 0,
        "errores": 0,
        "pistas_usadas": 0,
        "estado": "en_progreso",
    }
    skip_start = json.loads(py_start_session(json.dumps(skip_sess)))
    assert skip_start["challenge"]["id"] == "n1_01"
    skip_n2 = json.loads(py_next_challenge("skip-session"))
    assert skip_n2["ok"] is True and skip_n2["challenge"]["id"] == "n1_02"
    # No se puede responder ni pedir pista por un reto ya visto (n1_01)
    assert json.loads(py_submit_answer(json.dumps({"session_id": "skip-session", "challenge_id": "n1_01", "answer": "1"}))).get("ignored") is True
    assert json.loads(py_use_hint("skip-session", "n1_01")).get("ignored") is True
    # Agotar los 20 retos del nivel 1 sin completar 1000 pts pasa a nivel 2 (n2_01) y nunca vuelve a n1_01
    seen_ids = _SESSION_RUNTIME["skip-session"]["seen_ids"]
    for _ in range(18):
        step = json.loads(py_next_challenge("skip-session"))
    assert step["challenge"]["id"] == "n1_20"
    lvl2_first = json.loads(py_next_challenge("skip-session"))
    assert lvl2_first["challenge"]["id"] == "n2_01" and lvl2_first["session"]["nivel_actual"] == 2
    assert len(seen_ids) == 21 and len(set(seen_ids)) == 21
    # Agotar todos los retos hasta n3_20 finaliza la sesión sin repetir ninguno
    for _ in range(39):
        last_step = json.loads(py_next_challenge("skip-session"))
    assert last_step["challenge"]["id"] == "n3_20"
    end_step = json.loads(py_next_challenge("skip-session"))
    assert end_step["exhausted"] is True and end_step["challenge"] is None and end_step["session"]["estado"] == "finalizado"

    # Seguridad AST
    for bad in ("import os", "from sys import exit", "open('x')", "__import__('os')", "().__class__.__bases__"):
        try:
            _validate_ast(bad)
            raise AssertionError(f"Debió bloquear: {bad}")
        except ValueError:
            pass

    py_reset_runtime()

    # Validar cálculo de nota chilena (escala configurable según MAX_TOTAL_SCORE y GRADE_EXIGENCIA)
    assert calcular_nota_chile(0) == 1.0
    assert calcular_nota_chile(MAX_TOTAL_SCORE * GRADE_EXIGENCIA) == 4.0
    assert calcular_nota_chile(MAX_TOTAL_SCORE) == 7.0
    assert py_calcular_nota_chile(GAME_MAX_SCORE) == "7.0"
    assert calcular_nota_chile(100, puntaje_max=2000.0, exigencia=0.60) == 1.3
    assert calcular_nota_chile(1200, puntaje_max=2000.0, exigencia=0.60) == 4.0
    assert calcular_nota_chile(1500, puntaje_max=2500.0, exigencia=0.60) == 4.0
    assert py_calcular_nota_chile(1800, 3000.0, 0.60) == "4.0"

    print(f"OK: {selftest['passed']}/{selftest['total']} retos verificados + reglas + AST OK")


if __name__ == "__main__" and not _IN_PYSCRIPT:
    _run_cli_verification()
