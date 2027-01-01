#Výpis stromu výrazu jako čitelného vzorce.

from fractions import Fraction

from strom import Node, Num, Var, Add, Mul, Pow, Func, power


#Vypisujeme strom -> text
#Každý druh výrazu má úroveň priority (čím vyšší, tím pevněji drží pohromadě):
#1 - součet, 2 - součin a dělení, 3 mocnina, 4 atom (x, 5, sin(x)).
#Podle úrovní to_text rozhoduje, kam dát závorky.

def is_division(e: Node) -> bool:
    # a/b ukládáme jako a * b^(-1). Při výpisu chceme zpátky vidět zlomek, ne zápornou mocninu:
    # x^(-2) -> 1/x^2
    # Platí jen pro 4isl. záporný exponent; x^(-x) zůstane mocninou
    # použivají funkci level() a to_text()
    return isinstance(e, Pow) and isinstance(e.exponent, Num) and e.exponent.value < 0

#1 = součet   a+b,-2
#2 = součin   a*b,a/b,1/2
#3 = mocnina  a^b
#4 = atom
def level(e: Node) -> int:
    if isinstance(e, Num):
        if e.value < 0:
            return 1
        if e.value.denominator != 1:
            return 2
        return 4
    if isinstance(e, Add):
        return 1
    if isinstance(e, Mul) or is_division(e):
        return 2 # x^(-2) se vypíše jako 1/x^2, tedy jako dělení
    if isinstance(e, Pow):
        return 3
    return 4  # Var, Func


def to_text(e: Node, need: int = 0) -> str:
    #každý uzel vypíše své děti a spojí je
    #need = minimální úroveň, kterou vyžaduje místo, kam se výsledek vloží
    #(rodič ji předá podle toho, kde dítě stojí). Pokud level(e) < need,
    #výsledek se obalí závorkami (poslední řádek funkce).
    #need = 0: závorky nikdy (celý vzorec, argument funkce, sčítanec).
    if isinstance(e, Num):
        s = str(e.value)
    elif isinstance(e, Var):
        s = e.name
    elif isinstance(e, Func):
        s = f"{e.func_name}({to_text(e.expr)})"
    elif isinstance(e, Add):
        right = to_text(e.expr_2)
        if right.startswith("-"):                    # x + -1 -> x - 1
            s = f"{to_text(e.expr_1)} - {right[1:]}"
        else:
            s = f"{to_text(e.expr_1)} + {right}"
    elif isinstance(e, Mul) and e.expr_1 == Num(Fraction(-1)):
        s = "-" + to_text(e.expr_2, 2)               # -1*sin(x) -> -sin(x)
    elif isinstance(e, Mul):
        left_need = 0 if isinstance(e.expr_1, Num) else 2   #levý činitel need 2: (x + 1)*y.
        left = to_text(e.expr_1, left_need)
        b = e.expr_2
        if is_division(b):                           # a * x^(-2)  ->  a/x^2
            denom = power(b.base, Num(-b.exponent.value))
            s = f"{left}/{to_text(denom, 3)}"
        else:
            s = f"{left}*{to_text(b, 2)}"
    elif is_division(e):                             # x^(-2)  ->  1/x^2
        denom = power(e.base, Num(-e.exponent.value))
        s = f"1/{to_text(denom, 3)}"
    elif isinstance(e, Pow):
        s = f"{to_text(e.base, 4)}^{to_text(e.exponent, 4)}"
    else:
        raise TypeError(e) # neznámý druh uzlu
    return f"({s})" if level(e) < need else s
