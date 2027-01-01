#Strom výrazu: druhy uzlů a funkce add/mul/power/neg/div, které uzly rovnou zjednodušují.

#Čísla ukládáme jako Fraction, ne jako float, protože Fraction je přesný.
#S floatem by totéž číslo získané různými způsoby dávalo různé uzly:
#0.1 + 0.2 = 0.30000000000000004, a ne 0.3.
#V x^(0.1+0.2) - x^0.3 by se pak členy neodečetly
#a zlomky by se vypisovaly jako 0.333... místo 1/3.

from fractions import Fraction


#Každá ze šesti tříd představuje druh uzlu stromu, tedy druh části
#výrazu: číslo, proměnná, součet, součin, mocnina, funkce.
#Podle třídy uzlu funkce diff vybírá, které pravidlo derivování použít.


#Node - společný předek všech uzlů stromu výrazu. Je v něm jednou definováno
#porovnávání uzlů (==) a jejich výpis a všech šest druhů uzlů to od něj dědí.
#Node navíc označuje „libovolný uzel“.
class Node:
    #Porovnání dvou uzlů ==
    def __eq__(self, value):
        if type(self) == type(value):
            if vars(self) == vars(value):
                return True
        return False

    #Když třída přepíše __eq__, Python automaticky vypne __hash__
    #(uzel by pak nešel použít jako klíč slovníku: "unhashable type").
    #stejné uzly -> stejný hash.
    def __hash__(self):
        return hash((type(self), tuple(vars(self).values())))

    def __repr__(self):
        return f"{type(self).__name__}({', '.join(map(str,vars(self).values()))})"

class Num(Node):
    def __init__(self, value: Fraction):
        self.value = value

class Var(Node):
    def __init__(self, name_variable: str):
        self.name = name_variable

class Add(Node):
    def __init__(self, expression_1: Node, expression_2: Node):
        self.expr_1 = expression_1
        self.expr_2 = expression_2

class Mul(Node):
    def __init__(self, expression_1: Node, expression_2: Node):
        self.expr_1 = expression_1
        self.expr_2 = expression_2

class Pow(Node):
    def __init__(self, base: Node, exponent: Node):
        self.base = base
        self.exponent = exponent

class Func(Node):
    def __init__(self, func_name: str, expression: Node):
        self.func_name = func_name
        self.expr = expression

#Zjednodušení. Zmenšení počtu uzlu nebo jejich optimizace

#Sčítání se zjednodušením místo jenom Add(a, b):
def add(a: Node,b: Node):
    if isinstance(a,Num) and isinstance(b,Num): #   2 + 3 = 5
        return Num(a.value + b.value)
    if a == Num(Fraction(0)): # 0 + a = a
        return b
    if b == Num(Fraction(0)): # a + 0 = a
        return a
    if a == b: # a + a = 2*a
        return mul(Num(Fraction(2)),a) 
    return Add(a,b) # jinak obyčejný uzel Add(a, b)

#Násobení se zjednodušením místo jen Mul(a, b):
def mul(a: Node,b: Node):
    if isinstance(a,Num) and isinstance(b,Num): # 2 * 3 = 6
        return Num(a.value * b.value)
    if a == Num(Fraction(0)) or b == Num(Fraction(0)): # 0 * a = a * 0 = 0
        return Num(Fraction(0)) 
    if a == Num(Fraction(1)): # 1 * a = a
        return b
    if b == Num(Fraction(1)): # a * 1 = a
        return a
    if isinstance(b, Num): # a * 2 = 2 * a  (číslo vždy vlevo)
        return mul(b, a)
    if isinstance(a, Num): # 2*(3*x) = 6*x
            if isinstance(b, Mul) and isinstance(b.expr_1, Num):
                return mul(mul(a, b.expr_1), b.expr_2)
            return Mul(a, b)
    if isinstance(b, Mul) and isinstance(b.expr_1, Num): # a*(2*b) = 2*(a*b)
            return mul(b.expr_1, mul(a, b.expr_2))         
    if isinstance(a, Mul) and isinstance(a.expr_1, Num): # (2*a)*b = 2*(a*b)
            return mul(a.expr_1, mul(a.expr_2, b))         
    base_a, exp_a = (a.base, a.exponent) if isinstance(a, Pow) else (a, Num(Fraction(1)))
    base_b, exp_b = (b.base, b.exponent) if isinstance(b, Pow) else (b, Num(Fraction(1)))
    if base_a == base_b:                            # x^2 * x = x^3 (stejné základy: sečíst exponenty)
        return power(base_a, add(exp_a, exp_b))
    return Mul(a, b) # jinak obyčejný uzel Mul(a, b)

def power(a, b):
    #Mocnina se zjednodušením místo jen Pow(a, b):
    if b == Num(Fraction(0)): # a^0 = 1
        return Num(Fraction(1))
    if b == Num(Fraction(1)): # a^1 = a
        return a
    if isinstance(a, Num) and isinstance(b, Num) and b.value.denominator == 1: 
        if a == Num(Fraction(0)) and b.value < 0: # 0^(-1) -> chyba "dělení nulou"
            raise ValueError("dělení nulou") 
        size = max(a.value.numerator.bit_length(), a.value.denominator.bit_length())
        if size * abs(b.value) <= 1000:
            return Num(a.value ** int(b.value)) # obrovské mocniny (např. 2^100000) se nepočítají, zůstanou jako Pow
    return Pow(a, b) # jinak obyčejný uzel Pow(a, b)

def neg(a):
    #Minus jako násobení -1: -a = (-1)*a
    return mul(Num(Fraction(-1)), a)

def div(a, b):
    #Dělení jako násobení zápornou mocninou -1: a/b = a*b^(-1)
    return mul(a, power(b, Num(Fraction(-1))))