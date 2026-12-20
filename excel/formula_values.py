"""Write the result next to every formula, so the workbook shows its numbers even where nothing calculates.

openpyxl saves a formula without its result. Excel works the results out when it opens the file, but a mail
preview, Quick Look or a phone would show empty cells. This file opens the saved workbook, works out each formula
with a very small calculator (it knows only the functions the planner uses) and puts the result into the file.
"""
import datetime as dt
import math
import operator as op
import re
import zipfile

import numpy as np
from openpyxl import load_workbook
from openpyxl.utils.datetime import to_excel

PIECE = re.compile(r"""\s*(?: (?P<number>\d+(?:\.\d+)?) | "(?P<text>[^"]*)" | (?P<function>[A-Z]+)(?=\()
                       | (?:'?(?P<sheet>[A-Za-z][A-Za-z ]*)'?!)? (?P<cells>\$?[A-Z]+\$?\d+(?::\$?[A-Z]+\$?\d+)?)
                       | (?P<sign><>|<=|>=|[-+*/(),<>=]) )""", re.X)
COMPARE = {"=": op.eq, "<>": op.ne, "<": op.lt, "<=": op.le, ">": op.gt, ">=": op.ge}
ADD = {"+": op.add, "-": op.sub}
TIMES = {"*": op.mul, "/": op.truediv}
FUNCTIONS = {
    "SUM": lambda *a: sum(np.sum(x) for x in a),
    "MAX": lambda *a: max(np.max(x) for x in a),
    "MIN": lambda *a: min(np.min(x) for x in a),
    "AND": lambda *a: all(a),
    "INT": math.floor,
    "ROUNDUP": lambda x, digits: math.ceil(x * 10 ** digits) / 10 ** digits,
    "MATCH": lambda value, cells, exact: int(np.flatnonzero(cells.ravel() == value)[0]) + 1,
    "INDEX": lambda cells, row, column=1: cells[row - 1, column - 1],
}


class Calculator:
    def __init__(self, path):
        self.book, self.known = load_workbook(path), {}

    def cell(self, sheet, name):
        """The value of one cell. Dates and times become the numbers Excel uses for them."""
        if (sheet, name) not in self.known:
            v = self.book[sheet][name].value
            if isinstance(v, str) and v.startswith("="):
                v = self.formula(v[1:], sheet)
            elif isinstance(v, (dt.date, dt.time)):
                v = to_excel(v)
            self.known[sheet, name] = v.item() if hasattr(v, "item") else v
        return self.known[sheet, name]

    def cells(self, sheet, name):
        """One cell, or a block of cells as a table."""
        name = name.replace("$", "")
        if ":" not in name:
            return self.cell(sheet, name)
        return np.array([[self.cell(sheet, c.coordinate) for c in row] for row in self.book[sheet][name]])

    def formula(self, text, sheet):
        """Work out a formula: first what is in brackets, then * and /, then + and -, then comparisons."""
        pieces, at = [(m.lastgroup, m[m.lastgroup], m["sheet"] or sheet) for m in PIECE.finditer(text)], 0

        def sign():
            return pieces[at][1] if at < len(pieces) and pieces[at][0] == "sign" else None

        def step():
            nonlocal at
            at += 1
            return pieces[at - 1]

        def chain(signs, part):
            def read():
                left = part()
                while sign() in signs:
                    left = (lambda f, a, b: lambda: f(a(), b()))(signs[step()[1]], left, part())
                return left
            return read

        def value():                            # every reader returns a small function that gives the value when asked,
            kind, word, where = step()          # so IF only works out the side it needs
            if kind == "number":
                return lambda: float(word) if "." in word else int(word)
            if kind == "text":
                return lambda: word
            if kind == "cells":
                return lambda: self.cells(where, word)
            if word == "-":
                minus = value()
                return lambda: -minus()
            inside = []
            if kind == "function":
                step()                          # the opening bracket
            inside.append(whole())
            while step()[1] == ",":             # stops at the closing bracket
                inside.append(whole())
            if kind != "function":
                return inside[0]
            if word == "IF":
                return lambda: inside[1]() if inside[0]() else inside[2]()
            return lambda: FUNCTIONS[word](*(x() for x in inside))

        whole = chain(COMPARE, chain(ADD, chain(TIMES, value)))
        result = whole()
        assert at == len(pieces) and "".join(m[0] for m in PIECE.finditer(text)) == text, f"cannot read ={text}"
        return result()


def fill(path):
    """Put the result of every formula, and the points of every chart, into the saved workbook."""
    calc, filled = Calculator(path), 0
    with zipfile.ZipFile(path) as z:
        files = [(name, z.read(name)) for name in z.namelist()]
    sheets = {f"xl/worksheets/sheet{n}.xml": ws.title for n, ws in enumerate(calc.book.worksheets, 1)}

    def cell(m):
        nonlocal filled
        filled += 1
        v = calc.cell(sheet, m["name"])
        return f'<c r="{m["name"]}"{m["style"]}{" t=" + chr(34) + "str" + chr(34) if isinstance(v, str) else ""}><f>{m["f"]}</f><v>{v}</v></c>'

    def points(m):
        where, name = m["f"].replace("'", "").split("!")
        v = np.ravel(calc.cells(where, name)).tolist()
        kind = "str" if isinstance(v[0], str) else "num"
        shown = calc.book[where][name.replace("$", "").split(":")[0]].number_format
        code = f"<formatCode>{shown}</formatCode>" if kind == "num" else ""
        pts = "".join(f'<pt idx="{i}"><v>{x}</v></pt>' for i, x in enumerate(v))
        return f'<{kind}Ref><f>{m["f"]}</f><{kind}Cache>{code}<ptCount val="{len(v)}"/>{pts}</{kind}Cache></{kind}Ref>'

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            if name in sheets:
                sheet = sheets[name]
                data = re.sub(r'<c r="(?P<name>[A-Z]+\d+)"(?P<style>[^>]*)><f>(?P<f>[^<]*)</f><v ?(?:/>|></v>)</c>', cell, data.decode()).encode()
            elif name.startswith("xl/charts/chart"):
                data = re.sub(r"<(?:num|str)Ref><f>(?P<f>[^<]*)</f></(?:num|str)Ref>", points, data.decode()).encode()
            z.writestr(name, data)
    return filled
