# Casos para la eliminación de código muerto: comentarios, bloques y un else inútil.


def con_comentarios(x):
    # este comentario se conserva
    return x * 2  # este también
    print("muerto")  # este se va con su línea

    # y este, que está entre dos sentencias muertas
    for i in range(3):
        print(i)


def else_inutil(x):
    try:
        return 10 / x
    except ZeroDivisionError:
        print("division por cero")
    else:
        print("nunca: el try siempre retorna")
    return 0


def hasta_negativo(datos):
    for d in datos:
        if d < 0:
            break
            print("muerto")
        print(d)
    print("fin")


print(con_comentarios(4))
print(else_inutil(5), else_inutil(0))
hasta_negativo([1, 2, -1, 3])
