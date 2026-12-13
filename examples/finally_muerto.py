# El try siempre retorna, así que nada de lo que sigue al finally se ejecuta.


def f():
    try:
        return 1
    finally:
        print("limpieza")
    print("muerto")


print(f())
