# match se modela como una cadena de condiciones; "case _" equivale a un else.


def describir(valor):
    match valor:
        case 0:
            print("cero")
        case [a, b] if a == b:
            print("par de iguales")
        case _:
            print("otro")
    print("fin")


describir(0)
describir([1, 1])
describir("x")
