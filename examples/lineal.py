# Flujo lineal: función, método de una clase y función anidada.
import math


def area(radio):
    cuadrado = radio ** 2
    resultado = math.pi * cuadrado
    print(round(resultado, 2))


class Cuenta:
    saldo = 0

    def depositar(self, valor):
        self.saldo = self.saldo + valor
        print("saldo", self.saldo)


def externa():
    def interna():
        print("interna")

    print("externa")
    interna()


area(2)
Cuenta().depositar(50)
externa()
