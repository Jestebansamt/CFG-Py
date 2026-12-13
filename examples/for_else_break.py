# El else de un for o un while solo se ejecuta si el bucle termina sin break.


def es_primo(n):
    for d in range(2, n):
        if n % d == 0:
            print("divisible por", d)
            break
    else:
        print("es primo")
    print("fin")


def buscar_divisor(n):
    d = 2
    while d < n:
        if n % d == 0:
            print("divisor", d)
            break
        d = d + 1
    else:
        print("sin divisores")
    print("fin")


es_primo(7)
es_primo(9)
buscar_divisor(7)
buscar_divisor(9)
