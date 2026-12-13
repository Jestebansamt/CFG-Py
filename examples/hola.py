# Primer ejemplo: reúne las estructuras de control que reconoce el parser.


def clasificar(numeros):
    total = 0
    for n in numeros:
        if n < 0:
            break
        elif n == 0:
            total = total + 1
        else:
            total = total + n

    while total > 100:
        total = total - 10

    try:
        promedio = total / len(numeros)
    except ZeroDivisionError:
        promedio = 0

    return promedio


print(clasificar([4, 0, 250, -1, 8]))
print(clasificar([]))
