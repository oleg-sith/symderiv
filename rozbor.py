#Rozbor vstupu: řetězec -> tokeny -> strom výrazu

from fractions import Fraction

from strom import Num, Var, Func, add, mul, power, neg, div


#Rozdělí vstupní řetězec na tokeny: čísla, jména (x, sin, ....), operátory a závorky.
#Mezery přeskočí, "**" převede na "^", na neznámý znak vyhodí chybu.
#Gramatiku nekontroluje. "2x" rozdělí na ["2", "x"] a chybu najde až parser.
#"2*x^3 + sin(x)" -> ["2", "*", "x", "^", "3", "+", "sin", "(", "x", ")"]
#"x**3.5" -> ["x", "^", "3.5"]
def divide_expression(inp: str) -> list[str]:
    result = []
    nums = "0123456789"
    symbols = "+-*/^()"
    alfavit = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    i = 0
    while i < len(inp):
        sym = inp[i]

        #"**" je mocnina jako "^". Kontrola i != len(inp)-1 hlídá,
        #aby inp[i+1] nesahalo za konec řetězce (vstup "x*").
        if sym == "*" and i != len(inp)-1 and inp[i+1] == "*":
            result.append("^")
            i+=2
        #operátor nebo závorka: token o jednom znaku
        elif sym in symbols:
            result.append(sym)
            i+=1
        # číslo: j jde dopředu, dokud jsou číslice. Vzsledek je pak inp[i:j]
        #(j ukazuje na první znak, který už do čísla nepatří)
        elif sym in nums:
            j = i
            while j < len(inp) and inp[j] in nums:        # celá čast
                j+=1
            if j+1 < len(inp) and inp[j] == "." and inp[j+1] in nums:
                j+=1                                     # přídáváme tečku
                while j < len(inp) and inp[j] in nums:    # desetiná čast
                    j+=1
            result.append(inp[i:j])
            i = j # pokračujeme za číslem
        #celé slovo najednou, takže "sin" je jeden token, ne "s", "i", "n"
        elif sym in alfavit:
            j = i
            while j < len(inp) and inp[j] in alfavit:
                j+=1
            result.append(inp[i:j])
            i = j
        #mezera nic neznámená -> přeskočíme
        elif sym == " ":
            i+=1
        else:
            raise ValueError(f"neznámý znak: {sym}")
    return result


class Parser:
    #Každá úroveň priority má vlastní metodu; metoda pro slabší operaci
    #volá metodu pro silnější, takže silnější operace se "slepí" dřív
    #a skončí hlouběji ve stromu:
    #sum = a + b - c (nejslabší)
    #product = a * b / c
    #unary = -a
    #power = a ^ b (zprava doleva)
    #atom = číslo, x, sin(...), (...)
    #Příklad: v "2 + 3*x" sum přečte 2, pak zavolá product a ten přečte
    #celé 3*x, proto vznikne Add(2, Mul(3, x)).
    #Stromy se stavějí přes add/mul/power/neg/div, rovnou zjednodušují.

    def __init__(self, text: str):
        self.text = divide_expression(text) # seynam tokenu 
        self.pos = 0 #index tokenu, který čteme

    def peek(self):
        #"Token pod ukazatelem pos", nebo "když tokeny došly."
        if self.pos < len(self.text):
            return self.text[self.pos]
        return ""

    def require(self, token: str):
        #Pod ukazatelem musí být přesně token (např. ")" nebo "("): pokud tam je, přeskočí ho; pokud ne, vzorec je chybný.
        if self.peek() != token:
            raise ValueError(f"očekáváno {token!r}, ale zde: {self.peek() or 'konec řádku'}")
        self.pos += 1 #token je správný: "sníst" ho a jít dál

    def parse(self):
        #přečte součet (nejslabší úroveň -> tedy celý výraz)
        #a ověří, že po něm už nezbyly žádné tokeny.
        #Bez této kontroly by "2x" prošlo jako 2: sum přečte "2", narazí
        #na "x", které nepatří k žádné operaci, a skončí. Zbytek by se zahodil.
        tree = self.sum()
        if self.peek() != "":
            raise ValueError(f"nadbytečné ve vzorci: {self.peek()}")
        return tree

    def sum(self):                             # a + b - c
        #Součet a rozdíl: a + b - c  (nejslabší úroveň)
        #Sčítance čte product, takže součiny se slepí dřív: 2 + 3*x = 2 + (3*x).
        #Cyklus while skládá zleva: a - b + c = (a - b) + c.
        #Končí, když další token není "+" ani "-".
        left = self.product()
        while self.peek() in ("+", "-"):
            op = self.peek()
            self.pos += 1
            right = self.product()
            if op == "+":
                left = add(left, right)
            else:
                left = add(left, neg(right))
        return left

    def product(self):
        #Součin a podíl: a * b / c
        #Činitele čte unary, takže minus a mocniny se slepí dřív.
        #Zleva: a / b * c = (a / b) * c.
        left = self.unary()
        while self.peek() in ("*", "/"):
            op = self.peek()
            self.pos += 1
            right = self.unary()
            if op == "*":
                left = mul(left, right)
            else:
                left = div(left, right)
        return left

    def unary(self): # -a
        #Unární minus: -a = (-1)*a
        #Volá sám sebe, takže zvládne i "--x".
        #Je nad power, proto -x^2 = -(x^2), ne (-x)^2.
        if self.peek() == "-":
            self.pos += 1
            return neg(self.unary())
        return self.power()

    def power(self): # a ^ b
        #Mocnina: a ^ b, skládá se ZPRAVA: 2^3^2 = 2^(3^2) = 2^9.
        #Proto exponent čteme rekurzí (unary -> power), ne cyklem.
        #Exponent přes unary, aby fungovalo i x^-2.
        base = self.atom()
        if self.peek() == "^":
            self.pos += 1
            return power(base, self.unary())
        return base

    def atom(self):
        #Nejmenší celek výrazu: (výraz), číslo, funkce(výraz) nebo x.
        #Uvnitř závorek a funkcí může být cokoli, proto znovu sum.
        token = self.peek()
        if token == "(":
            self.pos += 1
            inner = self.sum()
            self.require(")")
            return inner
        if token[:1].isdigit():
            self.pos += 1
            return Num(Fraction(token))
        if token in ("sin", "cos", "exp", "log"):
            self.pos += 1
            self.require("(")
            arg = self.sum()
            self.require(")")
            return Func(token, arg)
        if token == "x":
            self.pos += 1
            return Var("x")
        raise ValueError(f"zde chybí číslo, x nebo závorka: {token or 'konec řádku'}")
