#Derivace stromu výrazu podle x.

from fractions import Fraction

from strom import Node, Num, Var, Add, Mul, Pow, Func, add, mul, power, neg, div


#Pravidla derivování zapsana pomoci vytvořených tříd, metod atd. (všechno odpovídá klasické tabulce derivaci, proto není moc komentařu)

def diff(expression: Node):
    if isinstance(expression, Num):
        return Num(Fraction(0))
    elif isinstance(expression, Var):
        return Num(Fraction(1))
    elif isinstance(expression, Add):
        return add(diff(expression.expr_1), diff(expression.expr_2))
    elif isinstance(expression, Mul):
        return add(mul(diff(expression.expr_1), expression.expr_2), mul(expression.expr_1, diff(expression.expr_2)))
    #(f^n)' = n * f^(n-1) * f' - exponent je číslo
    elif isinstance(expression, Pow) and isinstance(expression.exponent, Num):
        f, n = expression.base, expression.exponent
        return mul(mul(n, power(f, add(n, Num(Fraction(-1))))), diff(f))
    # (f^g)' = f^g * (g'*log f + g*f'/f) — obecný případ
    elif isinstance(expression, Pow):
        f, g = expression.base, expression.exponent
        return mul(expression, add(mul(diff(g), Func("log", f)),mul(g, div(diff(f), f))))
    # f(u)' = f'(u) * u' — řetězové pravidlo
    elif isinstance(expression, Func):
        name, u = expression.func_name, expression.expr
        if name == "sin":
            outer = Func("cos", u)
        elif name == "cos":
            outer = neg(Func("sin", u))
        elif name == "exp":
            outer = Func("exp", u)
        elif name == "log":
            outer = power(u, Num(Fraction(-1)))
        #tady se dají přídavat další derivace funkci jako arctg, sinh apod.
        return mul(outer, diff(u))
    raise TypeError(expression)
