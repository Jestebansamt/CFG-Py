# Decisiones dentro de expresiones: para el CFG son una sola sentencia.


def rango_valido(x, minimo, maximo):
    if x is not None and x >= minimo and x <= maximo:
        return "dentro"
    return "fuera"


def resumen(datos):
    assert len(datos) > 0
    positivos = [d for d in datos if d > 0]
    etiqueta = "varios" if len(positivos) > 1 else "pocos"
    return etiqueta


print(rango_valido(5, 1, 10), rango_valido(None, 1, 10))
print(resumen([1, -2, 3]))
