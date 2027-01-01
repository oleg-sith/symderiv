# Derivative – symbolic differentiation of a given function

The program reads the formula of a function of the variable `x` and prints its derivative with respect to `x` as a formula.
Semester project, Programming 1, MFF UK (Faculty of Mathematics and Physics, Charles University), winter semester 2026/27.

Usage (Python 3.9+, no additional libraries): `python3 diff.py`

```
f(x) = 2*x^3 + sin(x)
Tree:  Add(Mul(Num(2), Pow(Var(x), Num(3))), Func(sin, Var(x)))
Derivative:  6*x^2 + cos(x)
```

Detailed description: [docs/dokumentace.md](docs/dokumentace.md)
