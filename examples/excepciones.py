# try con except, else y finally; raise dentro y fuera de un try; with.
import io


def completo(a, b):
    try:
        r = a / b
        print("dividio")
    except ZeroDivisionError:
        print("division por cero")
    except TypeError as e:
        print("tipos", type(e).__name__)
    else:
        print("sin errores", r)
    finally:
        print("limpieza")
    print("fin")


def raise_capturado(x):
    try:
        if x < 0:
            raise ValueError("negativo")
        print("valido")
    except ValueError:
        print("capturado")


def raise_sin_capturar(x):
    if x < 0:
        raise ValueError("negativo")
    return x


def leer(texto):
    with io.StringIO(texto) as archivo:
        contenido = archivo.read()
    print(contenido)


completo(6, 3)
completo(1, 0)
completo("a", 1)
raise_capturado(-1)
raise_capturado(1)
print(raise_sin_capturar(4))
leer("hola")
