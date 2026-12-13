"""Pruebas del builder: bucles while y for."""

from ayudas import aristas, cfg_de_ejemplo


def test_while():
    assert aristas(cfg_de_ejemplo("bucles", "cuenta_regresiva")) == sorted([
        ("ENTRY", "while n > 0"),
        ("while n > 0", "print(n)", "True"),
        ("print(n)", "n = n - 1"),
        ("n = n - 1", "while n > 0"),
        ("while n > 0", 'print("despegue")', "False"),
        ('print("despegue")', "EXIT"),
    ])


def test_for_con_if_dentro():
    """El if sin else es la última sentencia del cuerpo: ambas ramas vuelven al for."""
    assert aristas(cfg_de_ejemplo("bucles", "recorrer")) == sorted([
        ("ENTRY", "for letra in letras"),
        ("for letra in letras", 'if letra == "b"', "True"),
        ('if letra == "b"', 'print("encontre la b")', "True"),
        ('print("encontre la b")', "for letra in letras"),
        ('if letra == "b"', "for letra in letras", "False"),
        ("for letra in letras", 'print("fin")', "False"),
        ('print("fin")', "EXIT"),
    ])


def test_while_con_else():
    assert aristas(cfg_de_ejemplo("bucles", "con_else")) == sorted([
        ("ENTRY", "while n > 0"),
        ("while n > 0", "n = n - 1", "True"),
        ("n = n - 1", "while n > 0"),
        ("while n > 0", 'print("termino normal")', "False"),
        ('print("termino normal")', 'print("fin")'),
        ('print("fin")', "EXIT"),
    ])


def test_for_anidados():
    """Al agotarse el bucle interno se regresa a la cabecera del externo."""
    assert aristas(cfg_de_ejemplo("bucles", "tabla")) == sorted([
        ("ENTRY", "for i in range(n)"),
        ("for i in range(n)", "for j in range(n)", "True"),
        ("for j in range(n)", "print(i * j)", "True"),
        ("print(i * j)", "for j in range(n)"),
        ("for j in range(n)", "for i in range(n)", "False"),
        ("for i in range(n)", "EXIT", "False"),
    ])
