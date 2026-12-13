# Ejemplo estrella: reúne todo lo que analiza CFG-Py.


def procesar_lotes(lotes, limite):
    total = 0
    for lote in lotes:
        for valor in lote:
            if valor < 0:
                continue
            if total + valor > limite:
                print("limite alcanzado")
                break
            total = total + valor
        print("subtotal", total)
    return total


def dividir_seguro(a, b):
    try:
        resultado = a / b
        if resultado > 100:
            return 100
        print("division correcta")
    except ZeroDivisionError:
        print("division por cero")
        resultado = 0
    finally:
        print("operacion registrada")
    return resultado


def buscar(datos, objetivo):
    for indice, dato in enumerate(datos):
        if dato == objetivo:
            return indice
            print("esto nunca se imprime")
    print("no encontrado")
    return -1
    datos.clear()


def clasificar(nota):
    if nota >= 4:
        return "alto"
    elif nota >= 3:
        return "medio"
    print("nota baja, sin clasificar")


print(procesar_lotes([[10, -5, 20], [50, 30], [5]], 60))
print(dividir_seguro(10, 4))
print(dividir_seguro(1000, 2))
print(dividir_seguro(1, 0))
print(buscar([3, 7, 9], 7))
print(buscar([3, 7, 9], 8))
print(clasificar(4.5))
print(clasificar(1))
