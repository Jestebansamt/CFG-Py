# Sentencias que nunca se ejecutan, después de return, break y continue.


def tras_return(x):
    return x + 1
    print("nunca 1")
    print("nunca 2")


def tras_break(datos):
    for d in datos:
        print(d)
        break
        print("nunca")
    return len(datos)


def tras_continue(datos):
    for d in datos:
        continue
        if d > 0:
            print("nunca")
    return len(datos)


def ambas_ramas(x):
    if x > 0:
        return "positivo"
    else:
        return "no positivo"
    print("nunca")


print(tras_return(1))
print(tras_break([1, 2]))
print(tras_continue([1, 2]))
print(ambas_ramas(0))
