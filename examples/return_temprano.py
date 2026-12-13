# return a mitad de función, dentro de un if.


def dividir(a, b):
    if b == 0:
        print("no se puede")
        return None
    cociente = a / b
    return cociente


print(dividir(6, 3))
print(dividir(1, 0))
