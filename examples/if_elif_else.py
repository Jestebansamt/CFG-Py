# Condicionales: if solo, if/else y una cadena de elif.


def solo_if(x):
    if x > 0:
        print("positivo")
    print("fin")


def if_else(x):
    if x % 2 == 0:
        print("par")
    else:
        print("impar")
    print("fin")


def cadena(nota):
    if nota >= 4.5:
        print("excelente")
    elif nota >= 3:
        print("aprueba")
    elif nota >= 2:
        print("habilita")
    else:
        print("reprueba")
    print("fin")


def sin_else(x):
    if x == 1:
        print("uno")
    elif x == 2:
        print("dos")


solo_if(3)
if_else(3)
cadena(2.5)
sin_else(5)
