# Bucles while y for, anidados y con cláusula else.


def cuenta_regresiva(n):
    while n > 0:
        print(n)
        n = n - 1
    print("despegue")


def recorrer(letras):
    for letra in letras:
        if letra == "b":
            print("encontre la b")
    print("fin")


def con_else(n):
    while n > 0:
        n = n - 1
    else:
        print("termino normal")
    print("fin")


def tabla(n):
    for i in range(n):
        for j in range(n):
            print(i * j)


cuenta_regresiva(2)
recorrer("abc")
con_else(2)
tabla(2)
