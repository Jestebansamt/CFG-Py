# Saltos que atraviesan un finally antes de llegar a su destino.


def return_en_try(x):
    try:
        if x > 0:
            return "positivo"
        print("sigue")
    finally:
        print("limpieza")
    return "fin"


def saltos_en_bucle(datos):
    for d in datos:
        try:
            if d == 0:
                break
            if d < 0:
                continue
            print(d)
        finally:
            print("revisado", d)
    print("fin")


def anidados():
    try:
        try:
            return "valor"
        finally:
            print("interno")
    finally:
        print("externo")


print(return_en_try(1))
print(return_en_try(-1))
saltos_en_bucle([5, -2, 0, 9])
print(anidados())
