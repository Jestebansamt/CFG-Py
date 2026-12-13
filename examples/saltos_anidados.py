# break y continue en bucles anidados: solo afectan al bucle más interno.


def buscar(filas):
    for fila in filas:
        for dato in fila:
            if dato < 0:
                continue
            if dato == 0:
                break
            print(dato)
        print("fin de fila")
    print("fin")


def externo_e_interno(n):
    while n > 0:
        n = n - 1
        if n == 3:
            continue
        for i in range(n):
            if i == 1:
                break
        if n == 1:
            break
    print("listo", n)


buscar([[1, -1, 2], [3, 0, 4]])
externo_e_interno(5)
