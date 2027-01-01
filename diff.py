"""Mapa projektu

Moduly:
1) strom.py - uzly stromu a zjednodušení
2) rozbor.py - tokenizace a parser: text -> strom
3) derivace.py - pravidla derivování
4) zjednoduseni.py - sčítání podobných členů a další úpravy
5) tisk.py - strom -> text (obecně tisk výsledku)
"""

from rozbor import Parser
from derivace import diff
from zjednoduseni import simplify
from tisk import to_text

if __name__ == "__main__":
    try:
        tree = Parser(input("f(x) = ")).parse()
        print("Strom: ", tree)
        simplify(tree) #kontrola vstupu. zjednodušení odhalí dělení nulou uvnitř konstanty
        print("Derivace : ", to_text(simplify(diff(tree))))
    except (ValueError, RecursionError) as error:
        print("Chyba:", error)