# Derivative – semester project documentation

Author: Oleg Mogilin, 1st year, Computer Science, MFF UK (Faculty of Mathematics and Physics, Charles University), study group 26aNPRG030x13\
Course: Programming 1, winter semester 2026/27, lab instructor Tomáš Holan

## 1. Summary

The program reads the formula of a function of one variable, for example `2*x^3 + sin(x)`, and prints its derivative as a formula: `6*x^2 + cos(x)`. It also handles composite functions and performs basic simplification of the result before printing it.

## 2. Exact specification

The topic is "Derivative – printing the derivative of a given function". The program specifies it as follows:

- **Input:** one line of standard input containing an expression in the variable `x`.
- **Output:** the tree of the parsed expression and the simplified derivative with respect to `x`, or an error message. Everything goes to standard output.
- **Operations:** addition, subtraction, multiplication, division, exponentiation, negation, parentheses.
- **Functions:** `sin`, `cos`, `exp`, `log` (natural logarithm).
- **Numbers:** integers or decimals with a decimal point. They are handled exactly, as fractions.

Limitations:

- The only variable is lowercase `x`. The program does not know the constants `e` and `pi`.
- The program does not examine the domain of the function. It only reports division by zero that it encounters while simplifying.
- Simplification may extend the domain: `x^2/x` is reduced to `x`, so the derivative comes out as `1` even for x = 0.
- The length and nesting of the expression are limited by Python's recursion depth.

The result is a mathematically correct formula, not necessarily the shortest one.

## 3. Chosen algorithm

The computation has five steps:

1. **Tokenization.** The string is split into numbers, names, operators and parentheses. The notation `**` is converted to `^`.
2. **Recursive descent parsing.** The tokens are turned into an expression tree. Each precedence level has its own method.
3. **Differentiation.** A recursive function selects a rule according to the node type and builds a new tree.
4. **Simplification.** Like terms are combined and known function values are substituted.
5. **Printing.** The tree is converted to text with parentheses only where they are needed.

### 3.1 Grammar

Curly braces denote repetition, square brackets an optional part.

```
parse   = sum end_of_input
sum     = product { ("+" | "-") product }
product = unary { ("*" | "/") unary }
unary   = "-" unary | power
power   = atom [ "^" unary ]
atom    = number | "x" | function "(" sum ")" | "(" sum ")"
```

Each rule corresponds to a method of the same name in the `Parser` class. The loops in `sum` and `product` associate to the left, the recursion in `power` to the right. The exponent is read by `unary` so that `x^-1` can be written.

### 3.2 How the parser reads an expression

The parser has a list of tokens from the function `divide_expression` and a pointer `pos`, which only moves forward:

```
"2 + 3*x^2"  →  divide_expression  →

 pos:   0     1     2     3     4     5     6
      ┌─────┬─────┬─────┬─────┬─────┬─────┬─────┐
      │  2  │  +  │  3  │  *  │  x  │  ^  │  2  │
      └─────┴─────┴─────┴─────┴─────┴─────┴─────┘
         ▲
        pos
```

- `peek()` returns the token under the pointer without moving the pointer,
- `self.pos += 1` consumes the token, i.e. moves the pointer past it,
- `require(")")` checks that the given token is under the pointer and consumes it; otherwise it reports an error.

The methods are called from the weakest operation to the strongest:

```
parse
  │
  ▼
 sum ──────── reads  a + b - c     (weakest)
  │
  ▼
product ───── reads  a * b / c
  │
  ▼
unary ─────── reads  -a
  │  ▲
  ▼  │
power ─────── reads  a ^ b         (the exponent is again read by unary)
  │
  ▼
atom ──────── reads  2, x, sin(…), (…)
  │
  └──► inside parentheses and functions, sum again
```

The methods `sum`, `product` and `power` work the same way: **they first let the lower level read an operand and then check whether their operator is under the pointer.**

| Method | Waits for | If found | If not found |
|---|---|---|---|
| `sum` | `+` `-` | reads another `product()` and repeats the loop | returns what it has built |
| `product` | `*` `/` | reads another `unary()` and repeats the loop | returns what it has built |
| `unary` | `-` at the beginning | `neg(unary())` | `power()` |
| `power` | `^` | `power(base, unary())` | returns `base` |
| `atom` | a number, `x`, a function or `(` | returns a node; the inside of parentheses is read by `sum()` | error |

**Example `2 + 3*x^2`.** Indentation shows the call depth, square brackets show the token under the pointer.

```
sum()            [2]   needs the first summand
  product()      [2]   needs the first factor
    unary()      [2]   no minus here
      power()    [2]   needs a base
        atom()   [2]   a number, consumes it   → Num(2)
      power: "+" is under the pointer, not "^" → Num(2)
    unary                                      → Num(2)
  product: "+" is under the pointer, not "*"   → Num(2)

sum: "+" is under the pointer, consumes it and needs the second summand
  product()      [3]
    unary → power → atom: consumes 3           → Num(3)
  product: "*" is under the pointer, consumes it and needs the second factor
    unary()      [x]
      power()    [x]
        atom()   [x]   consumes x              → Var(x)
      power: "^" is under the pointer, consumes it; the exponent is read by unary
        unary → power → atom: consumes 2       → Num(2)
      power                                    → Pow(x, 2)
    unary                                      → Pow(x, 2)
  product: no tokens left                      → Mul(3, Pow(x, 2))
sum: no tokens left                            → Add(2, Mul(3, Pow(x, 2)))

parse: peek() == "", everything has been read
```

The resulting tree:

```
        Add
       /   \
   Num(2)   Mul
           /   \
       Num(3)   Pow
               /   \
           Var(x)   Num(2)
```

Multiplication ended up lower than addition because `sum` cannot read `3*x^2` by itself. It hands this work over to the method `product` and gets back a finished `Mul` node. The stronger the operation, the sooner it is joined and the deeper it lies in the tree. This is what guarantees precedence.

**Example `sin(x+1)`: returning to the beginning.**

```
sum → product → unary → power
  atom()   [sin]  a function: consumes "sin", require("(")
    sum()  [x]    again from the weakest level, inside the parentheses
      product → … → atom: consumes x           → Var(x)
    sum: "+" is under the pointer, consumes it
      product → … → atom: consumes 1           → Num(1)
    sum: ")" is under the pointer, not "+"     → Add(x, 1)
  atom: require(")") succeeds                  → Func(sin, Add(x, 1))
power, unary, product, sum: no tokens left     → Func(sin, Add(x, 1))
```

The inner `sum` stops at `)` because it is not its operator, and returns its result. Only `atom` checks and consumes the parenthesis. The same methods thus read both the whole formula and any parenthesized part of it.

**Example of an error: `2x`.**

```
tokens: [2] [x]
sum → product → unary → power → atom: consumes 2 → Num(2)
power:   "x" is not "^"          → Num(2)
product: "x" is not "*" or "/"   → Num(2)
sum:     "x" is not "+" or "-"   → Num(2)
parse:   peek() == "x", not ""   → Error: unexpected in the formula: x
```

No level knows what to do with an `x` directly after a number, and each one just returns its result. The error is therefore detected only by `parse`. Without its check, the program would silently read `2x` as `2`.

### 3.3 Differentiation rules

The letter c denotes a constant, u and v arbitrary expressions.

| Expression | Derivative |
|---|---|
| c | 0 |
| x | 1 |
| u + v | u' + v' |
| u · v | u' · v + u · v' |
| u^c | c · u^(c−1) · u' |
| u^v | u^v · (v' · log u + v · u' / u) |
| sin u | cos u · u' |
| cos u | −sin u · u' |
| exp u | exp u · u' |
| log u | u' / u |

The rule for u^v follows from the identity u^v = exp(v · log u). Difference and quotient have no rules of their own, because a − b is stored as a + (−1)·b and a/b as a · b^(−1).

### 3.4 Simplification

Simplification takes place in two places.

**When nodes are created** (`add`, `mul`, `power`), only the two subexpressions being joined are taken into account: numeric operations are evaluated, zeros and ones disappear, the numeric coefficient is moved to the front, and powers of the same base are merged (u^a · u^b = u^(a+b)). Large numeric powers, such as `2^2000`, are left unevaluated so that computing and printing them does not take too long.

**On the whole tree** (`simplify`), proceeding from the leaves to the root, everything is done for which looking at two neighbours is not enough:

- **Sum:** terms from all nested sums are collected into a dictionary {expression without coefficient: coefficient}. Like terms are thus combined regardless of their order. A sum multiplied by a number is expanded in the process.
- **Power:** (u^m)^n is converted to u^(m·n) only if n is an integer. This would not hold for fractions: (x²)^(1/2) is |x|, not x.
- **Functions:** sin 0 = 0, cos 0 = 1, exp 0 = 1, log 1 = 0, log(exp u) = u, exp(log u) = u.

### 3.5 Complexity

The function `diff` visits each node once. However, the rules for products, powers and composite functions copy the original subexpressions into the result, so for a tree with n nodes and height h the derivative has size O(n·h), at worst O(n²). In addition, whole subtrees are repeatedly compared and hashed during simplification.

For a product of many factors, the length of the result grows quadratically and the time approximately with the cube of their number. For formulas written by hand, the computation is instantaneous.

## 4. Discussion of the choice of algorithm

- **Numerical differentiation** from function values gives an approximate number at a single point. The assignment asks for the derivative to be printed, that is, for a formula.

- **Editing the text directly** using patterns would require searching for matching parentheses and precedences again at every step. In a tree, the order of operations is given by its shape, and it is enough to apply a rule to the root.

- **The shunting-yard algorithm** would build the tree without recursion, and therefore without a limit on the nesting depth of parentheses when reading.

- **The SymPy library** can differentiate, but the program would be reduced to a single call of someone else's function, which would probably not be in keeping with the purpose of a semester project.

## 5. Program structure

| File | Contents |
|---|---|
| `diff.py` | main program: reads the input, calls the other parts, prints the result or an error |
| `strom.py` | (tree) types of tree nodes; functions `add`, `mul`, `power`, `neg`, `div` |
| `rozbor.py` | (parsing) `divide_expression` (tokens) and the class `Parser` (tree) |
| `derivace.py` | (derivative) `diff`: differentiation rules |
| `zjednoduseni.py` | (simplification) `simplify`: simplification of the whole tree |
| `tisk.py` | (printing) `to_text`: conversion of the tree to text |

All the other modules use `strom.py`; they do not call each other. They are connected only by `diff.py`. Only the class `Fraction` is needed from the standard library.

### 5.1 Main data structure

An expression is a tree. All nodes inherit from the class `Node`:

| Class | Meaning | Attributes |
|---|---|---|
| `Num` | number | `value` (of type `Fraction`) |
| `Var` | variable | `name` |
| `Add`, `Mul` | sum, product of two expressions | `expr_1`, `expr_2` |
| `Pow` | power | `base`, `exponent` |
| `Func` | function of one argument | `func_name`, `expr` |

`Node` defines the comparison of whole subtrees and their hash. Both are necessary for an expression to be usable as a dictionary key when combining like terms. Nodes do not change after creation, so the original tree and the derivative can safely share them.

Numbers are of type `Fraction`, not `float`. Thanks to this, 0.1 + 0.2 = 0.3 holds exactly and identical terms are recognized as identical.

### 5.2 Data flow

```
input line
    │  divide_expression
    ▼
list of tokens
    │  Parser.parse
    ▼
function tree ──► output "Tree:"
    │  simplify   (check only, the result is discarded)
    │  diff
    ▼
derivative tree
    │  simplify
    ▼
simplified tree
    │  to_text
    ▼
text ──► output "Derivative:"
```

The checking call of `simplify` on the input detects division by zero inside a constant. The derivative of a constant is 0, so the error would otherwise be lost, for example for `1/log(1)`.

### 5.3 Cooperation of the parts

- The parser, `diff` and `simplify` all create sums, products and powers through `add`, `mul` and `power`, not directly through the classes. The basic simplifications are therefore in one place.
- `to_text` receives in the parameter `need` the lowest precedence allowed by the surrounding context. If a node has a lower precedence, it is enclosed in parentheses. Powers with a negative numeric exponent are printed as division.
- Errors are raised as a `ValueError` exception at the point where they are detected. `diff.py` catches them together with `RecursionError` and prints a line starting with `Error:`.

**Adding another function**, for example `tan`, requires two changes: its name in the method `Parser.atom` and a branch with its derivative in the function `diff`. Known values can be added to `simplify`.

## 6. Alternative program designs

- **Differentiating directly in the text, without a tree.** A function would find the weakest operation outside parentheses in the string, split the string into two parts at it, and recursively differentiate each part separately. No tokens, parser or node classes would be needed. However, the same text would be scanned repeatedly and simplification would be very difficult, because like terms are hard to find in a string.

- **All simplification only in `simplify`.** Simplifications would not be in two places, but differentiation would produce unnecessarily large trees full of terms such as `0*u` and `1*u`.

- **Object-oriented design.** Each node class would have its own methods for differentiation, simplification and printing. A new node type would be entirely in one place, but the differentiation rules would be spread across six classes.

## 7. Running the program and writing the input

### 7.1 Running

1. Install Python 3.9 or newer. Nothing else is needed.
2. Save all six files with the `.py` extension in one folder.
3. Open a command prompt (on Windows) or a terminal (on macOS and Linux) in this folder.
4. Type `python3 diff.py` and press Enter. On Windows, `python` is usually typed instead of `python3`.
5. `f(x) = ` appears. Type a function and press Enter.

The program prints the result and exits. Run it again for another function.

### 7.2 How to write a function

The whole function is written on one line. Spaces are allowed, tabs are not.

| What you want | How to write it | Example |
|---|---|---|
| add, subtract | `+` `-` | `x + 1`, `x - 1` |
| multiply | `*` | `2*x` |
| divide | `/` | `x/2` |
| raise to a power | `^` or `**` | `x^2`, `x**2` |
| negation | `-` before the expression | `-x`, `x^-1` |
| parentheses | `(` `)` | `(x + 1)^2` |
| sine, cosine | `sin(…)`, `cos(…)` | `sin(x^2)` |
| e raised to something | `exp(…)` | `exp(2*x)` |
| natural logarithm | `log(…)` | `log(x)` |
| root | a power with a fraction | `x^(1/2)` |
| decimal number | with a decimal point | `0.5` |

### 7.3 What is evaluated first

From the strongest operation to the weakest:

| Order | Operation | Example |
|---|---|---|
| 1 | power, multiple powers from the right | `2^3^x` is `2^(3^x)` |
| 2 | minus before an expression | `-x^2` is `-(x^2)` |
| 3 | multiplication and division from the left | `x/2/3` is `(x/2)/3` |
| 4 | addition and subtraction from the left | `1-x-x` is `(1-x)-x` |

Put an exponent that is not a single number or `x` in parentheses. The notation `x^1/2` means one half of x; the square root is `x^(1/2)`.

### 7.4 Error messages

If the program does not understand the input, it prints a line starting with `Error:` instead of the derivative. Run it again and correct the input.

| Input | Message | What to do |
|---|---|---|
| `x$2` | `unknown character: $` | remove the character |
| `0,5*x` | `unknown character: ,` | use a decimal point |
| `tan(x)` | `expected a number, x or a parenthesis, but found: tan` | the program does not know this function; you can write `sin(x)/cos(x)` |
| `x +` | `expected a number, x or a parenthesis, but found: end of line` | complete the expression |
| empty line | `expected a number, x or a parenthesis, but found: end of line` | enter a function |
| `sin x` | `expected '(', but found: x` | write `sin(x)` |
| `(x` | `expected ')', but found: end of line` | add the parenthesis |
| `2x` | `unexpected in the formula: x` | write `2*x` |
| `x+1)*x` | `unexpected in the formula: )` | remove the parenthesis or add the left one |
| `1/(x-x)` | `division by zero` | the function is not defined anywhere |
| `log(0)` | `division by zero` | the logarithm of zero does not exist |
| 200+ nested parentheses | `maximum recursion depth exceeded` | the expression is too complex, shorten it |

## 8. Output and how to read it

```
f(x) = 2*x^3 + sin(x)
Tree:  Add(Mul(Num(2), Pow(Var(x), Num(3))), Func(sin, Var(x)))
Derivative:  6*x^2 + cos(x)
```

- **Derivative** is the desired result. It is written in the same way as the input, so it can be entered into the program again to obtain the second (and further) derivative.
- **Tree** shows how the program understood the input. It is useful if you suspect that parentheses are missing; otherwise it can be skipped. `Num` is a number, `Var` a variable, `Add` a sum, `Mul` a product, `Pow` a power, `Func` a function.

When reading the derivative, it helps to know that:

- Multiplication and division are read from left to right. `1/2/x^(1/2)` is one half divided by the square root of x, and `a*1/b*c` means (a/b)·c.
- Decimal numbers are printed as fractions: the derivative of `3.5*x` is `7/2`.
- The formula may look different from the one in a textbook and still be correct. For `x/(x+1)` the program prints `1/(x + 1) - x/(x + 1)^2`, which equals 1/(x+1)².
- If `log(0)` appears in the result, the function is not defined and the result is meaningless.

## 9. Course of the work

1) In what order were the parts created? The individual parts were created in an order that corresponds to the logical structure of the program: first the tree nodes (strom.py), then input parsing (rozbor.py), differentiation (derivace.py), simplification (zjednoduseni.py), printing of the result (tisk.py) and finally the main file diff.py, which connects all the parts.

2) What took the most time? Simplifying expressions took the most time. On closer study of the freely available SymPy library (a Python library for symbolic mathematics), I found that even there the differentiation rules themselves take up only a small part of the code. Much more is devoted to manipulating expressions, for example simplifying and grouping terms. Simplification is thus demanding even in large projects worked on by experienced programmers.

3) What aids and sources were used? In my work I relied on a standard table of derivatives and on the rules for differentiating a sum, a product, a power and a composite function. For comparison, I studied the source code of the SymPy library (https://github.com/sympy/sympy), especially the way it simplifies expressions. The program itself does not use it; the only library it needs is the fractions module from the Python standard library.

## 10. What was not completed

**An undefined function is not always recognized:**

- `log(x-x)` and `log(-1)` are not defined for any x, yet the program prints the derivative `0`. Only a logarithm written directly with zero is checked.
- For `0^x` the program reports division by zero, while for the same function written as `(x-x)^x` it prints `0^x*log(0)`. This is because the function `diff` receives an unsimplified tree, in which the base is not yet zero.

**The result is not always as short as possible:**

- A product is simplified only partially. The function `mul` compares only the two expressions it is currently multiplying and does not search the whole product. It therefore merges powers of the same base only when they are next to each other: `x*x*sin(x)` is simplified to `x^2*sin(x)`, but `x*sin(x)*x` remains unchanged. For the same reason, the derivative of `sin(x)/cos(x)` comes out as `1 + sin(x)*1/cos(x)^2*sin(x)`, and not as the shorter `1 + sin(x)^2/cos(x)^2`.

- Terms are not sorted by powers: the derivative of `x + x^2` is `1 + 2*x`.

- The program does not know identities such as sin²x + cos²x = 1.

## 11. Conclusion

1) What went well? The program correctly finds the derivative of a function composed of addition, subtraction, multiplication, division, powers and the functions sin, cos, exp and log, with arbitrary nesting. It also performs basic simplification of the result, for example combining like terms, and prints it as a readable formula.

2) Was the topic appropriately difficult? Yes, the topic was appropriately difficult, although I underestimated it at first. I thought it would be enough to create a dictionary of derivatives and apply it to the user's input. It soon turned out that this was a naive idea.

3) What new things did the work teach me? I tried out how to build such a tree from plain text while taking operator precedence into account.

## 12. Test examples

The "Output" column contains the exact output of the program after the word `Derivative:`, or after the word `Error:`.

| Input | Output | What is tested |
|---|---|---|
| `5` | `0` | constant |
| `x` | `1` | variable |
| `2*x^3 + 3*x` | `6*x^2 + 3` | sum, power, coefficient |
| `x**3` | `3*x^2` | alternative power notation |
| `sin(x)*cos(x)` | `cos(x)^2 - sin(x)^2` | product |
| `x/(x+1)` | `1/(x + 1) - x/(x + 1)^2` | quotient |
| `sin(x^2)` | `2*cos(x^2)*x` | composite function |
| `sin(sin(x))` | `cos(sin(x))*cos(x)` | nested functions |
| `log(x)` | `1/x` | logarithm |
| `exp(-x^2)` | `-2*exp(-x^2)*x` | exponential, minus before a power |
| `2^x` | `2^x*log(2)` | constant base |
| `x^x` | `x^x*(log(x) + 1)` | variable base and exponent |
| `x^(1/2)` | `1/2/x^(1/2)` | fractional exponent |
| `1/x` | `-1/x^2` | a negative power is printed as division |
| `3.5*x` | `7/2` | decimal number |
| `-x^2` | `-2*x` | power binds more strongly than minus |
| `x^2^3` | `8*x^7` | powers associate to the right |
| `x/2/3` | `1/6` | division associates to the left |
| `1-x-x` | `-2` | subtraction associates to the left |
| `(x+1)^2` | `2*(x + 1)` | parentheses in the output |
| `x^3 - x^3` | `0` | subtraction of identical terms |
| `x+2*x+x` | `4` | combining like terms |
| `(x^2)^3` | `6*x^5` | power of a power with an integer exponent |
| `(x^2)^(1/2)` | `1/(x^2)^(1/2)*x` | with a fraction, the powers must not be merged |
| `log(exp(x))` | `1` | inverse function |
| `x/(cos(0)+exp(0))` | `1/2` | known function values |
| `1/0` | `division by zero` | division by zero directly in the input |
| `1/(x-x)` | `division by zero` | division by zero only after simplification |
| `1/log(1)` | `division by zero` | division by zero inside a constant |
| `tan(x)` | `expected a number, x or a parenthesis, but found: tan` | unknown function |
| `(x` | `expected ')', but found: end of line` | unclosed parenthesis |
| `2x` | `unexpected in the formula: x` | extra text after the expression |
