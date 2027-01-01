#Zjednodušení výsledné derivace

from fractions import Fraction

from strom import Node, Num, Add, Mul, Pow, Func, add, mul, power

def split_term(e: Node):
    # Rozdělí sčítanec na (koeficient, klíč)
    # Stačí kontrolovat levého činitele. mul dává číslo vždy doleva
    # Podobné členy = stejný klíč; simplify pak sečte jejich koeficienty
    if isinstance(e, Num):
        return e.value, Num(Fraction(1))
    if isinstance(e, Mul) and isinstance(e.expr_1, Num):
        return e.expr_1.value, e.expr_2
    return 1, e


def simplify(e: Node) -> Node:
    # Zjednoduší strom (hlavně výsledek derivace) rekurzivně odspodu:
    #nejdřív děti, pak samotný uzel. Každý druh uzlu má svou větev.


    if isinstance(e, Add):
        d = {}

        def walk(node, k): # k = číslo, kterým je node vynásoben zvenku (na začátku 1)
            if isinstance(node, Add):
                walk(node.expr_1, k)
                walk(node.expr_2, k)
                return
            c, key = split_term(simplify(node))  # nejdřív zjednodušit sčítanec
            if isinstance(key, Add):
                walk(key, k * c)
            else:
                d[key] = d.get(key, 0) + k * c

        walk(e, 1)
        result = Num(Fraction(0))
        for key, c in d.items():
            if c != 0:
                result = add(result, mul(Num(Fraction(c)), key))
        return result

    #Nasobeni. zjednodušit činitele a spojit přes mul
    if isinstance(e, Mul):
        return mul(simplify(e.expr_1), simplify(e.expr_2))

    # Mocnina. zjednodušit základ i exponent. (a^m)^n = a^(m*n)
    if isinstance(e, Pow):
        a, b = simplify(e.base), simplify(e.exponent)
        if isinstance(a, Pow) and isinstance(b, Num) and b.value.denominator == 1:
            return power(a.base, simplify(mul(a.exponent, b)))
        return power(a, b)

    #Funkce. zjednodušit argument, pak známé hodnoty a inverzní dvojice
    if isinstance(e, Func):
        name, u = e.func_name, simplify(e.expr)
        if name == "sin" and u == Num(Fraction(0)):
            return Num(Fraction(0))
        if name in ("cos", "exp") and u == Num(Fraction(0)):
            return Num(Fraction(1))
        if name == "log" and u == Num(Fraction(1)):
            return Num(Fraction(0))
        if name == "exp" and isinstance(u, Func) and u.func_name == "log":
            return u.expr # exp(log(v)) = v
        if name == "log" and isinstance(u, Func) and u.func_name == "exp":
            return u.expr # log(exp(v)) = v
        return Func(name, u)

    return e  # Num, Var
