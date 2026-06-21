"""
Discrete Mathematics Boolean Logic Engine
Handles parsing, evaluation, simplification, and canonical forms.
"""

import re
import itertools
from typing import List, Dict, Tuple, Optional, Any


# ─── Tokenizer & Parser ────────────────────────────────────────────────────────

OPERATOR_ALIASES = {
    '&&': 'AND', '&': 'AND', '∧': 'AND', '*': 'AND',
    '||': 'OR',  '|': 'OR',  '∨': 'OR',  '+': 'OR',
    '!': 'NOT',  '~': 'NOT', '¬': 'NOT',
    '^': 'XOR',  '⊕': 'XOR',
    '->': 'IMP', '→': 'IMP', '=>': 'IMP',
    '<->': 'BICON', '↔': 'BICON', '<=>': 'BICON',
    'NAND': 'NAND', '⊼': 'NAND',
    'NOR':  'NOR',  '⊽': 'NOR',
}

KEYWORDS = {'AND', 'OR', 'NOT', 'XOR', 'NAND', 'NOR', 'IMP', 'BICON',
            'T', 'F', 'TRUE', 'FALSE', '0', '1'}

PRECEDENCE = {
    'NOT': 6, 'NAND': 5, 'NOR': 5,
    'AND': 4, 'XOR': 3, 'OR': 2,
    'IMP': 1, 'BICON': 0,
}

OP_SYMBOLS = {
    'AND': '∧', 'OR': '∨', 'NOT': '¬',
    'XOR': '⊕', 'NAND': '⊼', 'NOR': '⊽',
    'IMP': '→', 'BICON': '↔',
}


def normalize_expression(expr: str) -> str:
    """Replace Unicode / shorthand operators with canonical tokens."""
    # longest aliases first
    for alias, op in sorted(OPERATOR_ALIASES.items(), key=lambda x: -len(x[0])):
        expr = expr.replace(alias, f' {op} ')
    return expr


def tokenize(expr: str) -> List[str]:
    expr = normalize_expression(expr)
    # split on whitespace and parentheses (keep parens as tokens)
    tokens = re.findall(r'[A-Za-z_][A-Za-z0-9_]*|[()01]|[^ \t\n]', expr)
    result = []
    for tok in tokens:
        upper = tok.upper()
        if upper in KEYWORDS or upper in {'AND', 'OR', 'NOT', 'XOR', 'NAND', 'NOR', 'IMP', 'BICON'}:
            result.append(upper)
        else:
            result.append(tok)
    return result


def extract_variables(tokens: List[str]) -> List[str]:
    """Return sorted unique variable names."""
    reserved = KEYWORDS | set(OPERATOR_ALIASES.values()) | {'(', ')'}
    seen, order = set(), []
    for t in tokens:
        if t not in reserved and re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', t) and t not in seen:
            seen.add(t)
            order.append(t)
    return sorted(order)


# ─── Recursive-descent parser → AST ───────────────────────────────────────────

class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected=None):
        tok = self.tokens[self.pos]
        if expected and tok != expected:
            raise ParseError(f"Expected '{expected}', got '{tok}'")
        self.pos += 1
        return tok

    def parse(self):
        node = self.parse_bicon()
        if self.peek() is not None:
            raise ParseError(f"Unexpected token '{self.peek()}'")
        return node

    def parse_bicon(self):
        left = self.parse_imp()
        while self.peek() == 'BICON':
            self.consume()
            right = self.parse_imp()
            left = ('BICON', left, right)
        return left

    def parse_imp(self):
        left = self.parse_or()
        while self.peek() == 'IMP':
            self.consume()
            right = self.parse_or()
            left = ('IMP', left, right)
        return left

    def parse_or(self):
        left = self.parse_xor()
        while self.peek() == 'OR':
            self.consume()
            right = self.parse_xor()
            left = ('OR', left, right)
        return left

    def parse_xor(self):
        left = self.parse_and()
        while self.peek() == 'XOR':
            self.consume()
            right = self.parse_and()
            left = ('XOR', left, right)
        return left

    def parse_and(self):
        left = self.parse_nand_nor()
        while self.peek() == 'AND':
            self.consume()
            right = self.parse_nand_nor()
            left = ('AND', left, right)
        return left

    def parse_nand_nor(self):
        left = self.parse_not()
        while self.peek() in ('NAND', 'NOR'):
            op = self.consume()
            right = self.parse_not()
            left = (op, left, right)
        return left

    def parse_not(self):
        if self.peek() == 'NOT':
            self.consume()
            operand = self.parse_not()
            return ('NOT', operand)
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()
        if tok is None:
            raise ParseError("Unexpected end of expression")
        if tok == '(':
            self.consume('(')
            node = self.parse_bicon()
            self.consume(')')
            return node
        if tok in ('1', 'T', 'TRUE'):
            self.consume()
            return ('CONST', True)
        if tok in ('0', 'F', 'FALSE'):
            self.consume()
            return ('CONST', False)
        if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', tok) and tok not in KEYWORDS:
            self.consume()
            return ('VAR', tok)
        raise ParseError(f"Unexpected token '{tok}'")


def parse_expression(expr: str):
    """Parse expression string → AST, return (ast, variables)."""
    tokens = tokenize(expr)
    if not tokens:
        raise ParseError("Empty expression")
    variables = extract_variables(tokens)
    ast = Parser(tokens).parse()
    return ast, variables


# ─── AST Evaluator ────────────────────────────────────────────────────────────

def evaluate(ast, env: Dict[str, bool]) -> bool:
    op = ast[0]
    if op == 'CONST':
        return ast[1]
    if op == 'VAR':
        return env[ast[1]]
    if op == 'NOT':
        return not evaluate(ast[1], env)
    a = evaluate(ast[1], env)
    b = evaluate(ast[2], env)
    if op == 'AND':   return a and b
    if op == 'OR':    return a or b
    if op == 'XOR':   return a ^ b
    if op == 'NAND':  return not (a and b)
    if op == 'NOR':   return not (a or b)
    if op == 'IMP':   return (not a) or b
    if op == 'BICON': return a == b
    raise ValueError(f"Unknown op: {op}")


# ─── Step-by-step evaluator ───────────────────────────────────────────────────

def ast_to_string(ast) -> str:
    op = ast[0]
    if op == 'CONST': return '1' if ast[1] else '0'
    if op == 'VAR':   return ast[1]
    sym = OP_SYMBOLS.get(op, op)
    if op == 'NOT':
        inner = ast_to_string(ast[1])
        return f"¬{inner}" if re.match(r'^[A-Za-z01_]$', inner) else f"¬({inner})"
    left  = ast_to_string(ast[1])
    right = ast_to_string(ast[2])
    return f"({left} {sym} {right})"


def evaluate_steps(ast, env: Dict[str, bool]) -> List[Dict]:
    """Return ordered list of sub-expression evaluations."""
    steps = []

    def _eval(node):
        op = node[0]
        if op == 'CONST':
            return node[1]
        if op == 'VAR':
            return env[node[1]]
        if op == 'NOT':
            val = _eval(node[1])
            result = not val
            steps.append({
                'expression': ast_to_string(node),
                'result': int(result),
                'rule': f"NOT {int(val)} = {int(result)}"
            })
            return result
        a = _eval(node[1])
        b = _eval(node[2])
        rules = {
            'AND':   f"{int(a)} ∧ {int(b)} = {int(a and b)}",
            'OR':    f"{int(a)} ∨ {int(b)} = {int(a or b)}",
            'XOR':   f"{int(a)} ⊕ {int(b)} = {int(a ^ b)}",
            'NAND':  f"¬({int(a)} ∧ {int(b)}) = {int(not(a and b))}",
            'NOR':   f"¬({int(a)} ∨ {int(b)}) = {int(not(a or b))}",
            'IMP':   f"{int(a)} → {int(b)} = {int((not a) or b)}",
            'BICON': f"{int(a)} ↔ {int(b)} = {int(a == b)}",
        }
        result_map = {
            'AND': a and b, 'OR': a or b, 'XOR': a ^ b,
            'NAND': not (a and b), 'NOR': not (a or b),
            'IMP': (not a) or b, 'BICON': a == b,
        }
        result = result_map[op]
        steps.append({
            'expression': ast_to_string(node),
            'result': int(result),
            'rule': rules[op]
        })
        return result

    final = _eval(ast)
    return steps, final


# ─── Truth Table ──────────────────────────────────────────────────────────────

def generate_truth_table(expr: str) -> Dict:
    ast, variables = parse_expression(expr)
    n = len(variables)
    rows = []
    for combo in itertools.product([False, True], repeat=n):
        env = dict(zip(variables, combo))
        result = evaluate(ast, env)
        rows.append({
            'inputs': {v: int(combo[i]) for i, v in enumerate(variables)},
            'output': int(result)
        })
    return {'variables': variables, 'rows': rows, 'expression': expr}


# ─── Minterms / Maxterms ──────────────────────────────────────────────────────

def get_minterms_maxterms(rows: List[Dict], variables: List[str]) -> Dict:
    minterms, maxterms = [], []
    for idx, row in enumerate(rows):
        if row['output'] == 1:
            minterms.append(idx)
        else:
            maxterms.append(idx)
    return {
        'minterms': minterms,
        'maxterms': maxterms,
        'sop_notation': f"Σm({', '.join(map(str, minterms))})",
        'pos_notation': f"ΠM({', '.join(map(str, maxterms))})",
    }


# ─── SOP / POS canonical forms ────────────────────────────────────────────────

def _minterm_expr(idx: int, variables: List[str]) -> str:
    n = len(variables)
    bits = format(idx, f'0{n}b')
    terms = []
    for var, bit in zip(variables, bits):
        terms.append(var if bit == '1' else f"¬{var}")
    return '(' + ' ∧ '.join(terms) + ')'


def _maxterm_expr(idx: int, variables: List[str]) -> str:
    n = len(variables)
    bits = format(idx, f'0{n}b')
    terms = []
    for var, bit in zip(variables, bits):
        terms.append(f"¬{var}" if bit == '1' else var)
    return '(' + ' ∨ '.join(terms) + ')'


def canonical_forms(rows: List[Dict], variables: List[str]) -> Dict:
    mm = get_minterms_maxterms(rows, variables)
    sop_terms = [_minterm_expr(i, variables) for i in mm['minterms']]
    pos_terms = [_maxterm_expr(i, variables) for i in mm['maxterms']]
    sop = ' ∨ '.join(sop_terms) if sop_terms else '0'
    pos = ' ∧ '.join(pos_terms) if pos_terms else '1'
    return {
        'sop': sop or '0',
        'pos': pos or '1',
        **mm
    }


# ─── Boolean Simplification (basic algebraic laws) ────────────────────────────

LAWS = [
    ("Identity Law",      "A ∧ 1 = A  |  A ∨ 0 = A"),
    ("Null Law",          "A ∧ 0 = 0  |  A ∨ 1 = 1"),
    ("Idempotent Law",    "A ∧ A = A  |  A ∨ A = A"),
    ("Complement Law",    "A ∧ ¬A = 0  |  A ∨ ¬A = 1"),
    ("Double Negation",   "¬¬A = A"),
    ("De Morgan's Law",   "¬(A ∧ B) = ¬A ∨ ¬B  |  ¬(A ∨ B) = ¬A ∧ ¬B"),
    ("Absorption Law",    "A ∧ (A ∨ B) = A  |  A ∨ (A ∧ B) = A"),
    ("Commutative Law",   "A ∧ B = B ∧ A  |  A ∨ B = B ∨ A"),
    ("Associative Law",   "(A ∧ B) ∧ C = A ∧ (B ∧ C)"),
    ("Distributive Law",  "A ∧ (B ∨ C) = (A ∧ B) ∨ (A ∧ C)"),
]


def simplify_ast(ast):
    """Apply basic simplification rules recursively."""
    op = ast[0]
    if op in ('CONST', 'VAR'):
        return ast

    if op == 'NOT':
        inner = simplify_ast(ast[1])
        if inner[0] == 'NOT':               return inner[1]           # ¬¬A = A
        if inner[0] == 'CONST':             return ('CONST', not inner[1])
        return ('NOT', inner)

    left  = simplify_ast(ast[1])
    right = simplify_ast(ast[2])

    if op == 'AND':
        if left  == ('CONST', False) or right == ('CONST', False): return ('CONST', False)
        if left  == ('CONST', True):  return right
        if right == ('CONST', True):  return left
        if left  == right:            return left                     # A∧A=A
        if right == ('NOT', left) or left == ('NOT', right): return ('CONST', False)  # A∧¬A=0

    if op == 'OR':
        if left  == ('CONST', True)  or right == ('CONST', True):  return ('CONST', True)
        if left  == ('CONST', False): return right
        if right == ('CONST', False): return left
        if left  == right:            return left                     # A∨A=A
        if right == ('NOT', left) or left == ('NOT', right): return ('CONST', True)   # A∨¬A=1

    if op == 'IMP':
        if left == ('CONST', False): return ('CONST', True)
        if left == ('CONST', True):  return right
        if right == ('CONST', True): return ('CONST', True)

    if op == 'BICON':
        if left == right: return ('CONST', True)

    return (op, left, right)


def get_simplification_steps(expr: str) -> Dict:
    ast, variables = parse_expression(expr)
    original = ast_to_string(ast)
    simplified = simplify_ast(ast)
    simplified_str = ast_to_string(simplified)
    laws_applied = []
    # heuristic – check which laws could have been involved
    for name, desc in LAWS:
        if name in ('Double Negation', 'Idempotent Law', 'Complement Law',
                    'Null Law', 'Identity Law'):
            laws_applied.append({'law': name, 'description': desc})
    return {
        'original': original,
        'simplified': simplified_str,
        'changed': original != simplified_str,
        'laws_applied': laws_applied,
        'variables': variables,
    }


# ─── Quine-McCluskey / K-Map ──────────────────────────────────────────────────

def _count_ones(n: int) -> int:
    return bin(n).count('1')


def _combine(a: str, b: str) -> Optional[str]:
    """Try to combine two implicants; return combined or None."""
    diff = [i for i in range(len(a)) if a[i] != b[i] and '-' not in (a[i], b[i])]
    if len(diff) == 1:
        return a[:diff[0]] + '-' + a[diff[0]+1:]
    return None


def quine_mccluskey(minterms: List[int], num_vars: int) -> List[str]:
    """Return list of prime implicants as dash-strings."""
    if not minterms:
        return []
    n = num_vars
    implicants = {format(m, f'0{n}b'): {m} for m in minterms}
    prime_implicants = []

    while implicants:
        new_implicants: Dict[str, set] = {}
        used = set()
        items = list(implicants.items())
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                combined = _combine(items[i][0], items[j][0])
                if combined is not None:
                    merged_minterms = items[i][1] | items[j][1]
                    if combined in new_implicants:
                        new_implicants[combined] |= merged_minterms
                    else:
                        new_implicants[combined] = merged_minterms
                    used.add(items[i][0])
                    used.add(items[j][0])
        for k, v in implicants.items():
            if k not in used:
                prime_implicants.append(k)
        implicants = new_implicants

    return prime_implicants


def prime_implicant_to_expr(pi: str, variables: List[str]) -> str:
    terms = []
    for var, bit in zip(variables, pi):
        if bit == '1':   terms.append(var)
        elif bit == '0': terms.append(f"¬{var}")
    return ' ∧ '.join(terms) if terms else '1'


def simplified_sop(minterms: List[int], variables: List[str]) -> str:
    if not minterms:
        return '0'
    if len(minterms) == 2 ** len(variables):
        return '1'
    pis = quine_mccluskey(minterms, len(variables))
    exprs = [prime_implicant_to_expr(pi, variables) for pi in pis]
    return ' ∨ '.join(f"({e})" for e in exprs) if exprs else '0'


# ─── K-Map generation ─────────────────────────────────────────────────────────

GRAY_2 = [0, 1, 3, 2]
GRAY_3 = [0, 1, 3, 2, 4, 5, 7, 6]
GRAY_4 = [0, 1, 3, 2, 4, 5, 7, 6, 12, 13, 15, 14, 8, 9, 11, 10]


def generate_kmap(rows: List[Dict], variables: List[str]) -> Dict:
    n = len(variables)
    output_map = {i: rows[i]['output'] for i in range(len(rows))}

    if n == 1:
        cells = [{'minterm': i, 'value': output_map[i], 'row': 0, 'col': i} for i in range(2)]
        return {'variables': variables, 'cells': cells, 'rows_label': [], 'cols_label': variables, 'n': n}

    if n == 2:
        grid = [[output_map[r * 2 + c] for c in GRAY_2[:2]] for r in range(1)]
        cols_label = [format(g, '01b') for g in GRAY_2[:2]]
        cells = [{'minterm': GRAY_2[c], 'value': output_map[GRAY_2[c]], 'row': 0, 'col': c}
                 for c in range(2)]
        return {'variables': variables, 'cells': cells, 'rows_label': [variables[0]], 'cols_label': [variables[1]], 'n': n,
                'grid': [[output_map[GRAY_2[c]] for c in range(2)]]}

    if n == 3:
        cols_label = [format(g, '02b') for g in GRAY_4[:4]]
        cells = []
        grid = []
        for r in range(2):
            row_val = r
            gr = []
            for c in range(4):
                idx = (row_val << 2) | GRAY_4[c]
                if idx < len(rows):
                    cells.append({'minterm': idx, 'value': output_map.get(idx, 0), 'row': r, 'col': c})
                    gr.append(output_map.get(idx, 0))
            grid.append(gr)
        return {'variables': variables, 'cells': cells,
                'rows_label': [variables[0]], 'cols_label': [f"{variables[1]}{variables[2]}"],
                'col_bits': cols_label, 'row_bits': ['0', '1'], 'n': n, 'grid': grid}

    if n == 4:
        cells = []
        grid = []
        for r in range(4):
            gr = []
            row_gray = GRAY_4[r]
            for c in range(4):
                col_gray = GRAY_4[c]
                idx = (row_gray << 2) | col_gray
                cells.append({'minterm': idx, 'value': output_map.get(idx, 0), 'row': r, 'col': c})
                gr.append(output_map.get(idx, 0))
            grid.append(gr)
        col_bits = [format(GRAY_4[c], '02b') for c in range(4)]
        row_bits = [format(GRAY_4[r], '02b') for r in range(4)]
        return {'variables': variables, 'cells': cells,
                'rows_label': [f"{variables[0]}{variables[1]}"],
                'cols_label': [f"{variables[2]}{variables[3]}"],
                'col_bits': col_bits, 'row_bits': row_bits, 'n': n, 'grid': grid}

    # For n > 4, return flat representation
    return {'variables': variables, 'cells': [{'minterm': i, 'value': output_map[i]} for i in range(len(rows))],
            'n': n, 'grid': []}


# ─── Logic gate circuit data ──────────────────────────────────────────────────

def ast_to_gates(ast, counter=None) -> Tuple[List[Dict], List[Dict], str]:
    """Return (nodes, edges, output_id) for circuit visualization."""
    if counter is None:
        counter = [0]

    def new_id(prefix):
        counter[0] += 1
        return f"{prefix}_{counter[0]}"

    nodes, edges = [], []

    def build(node):
        op = node[0]
        if op == 'VAR':
            nid = new_id('inp')
            nodes.append({'id': nid, 'type': 'INPUT', 'label': node[1]})
            return nid
        if op == 'CONST':
            nid = new_id('const')
            nodes.append({'id': nid, 'type': 'CONST', 'label': '1' if node[1] else '0'})
            return nid
        if op == 'NOT':
            child_id = build(node[1])
            nid = new_id('not')
            nodes.append({'id': nid, 'type': 'NOT', 'label': 'NOT'})
            edges.append({'from': child_id, 'to': nid})
            return nid
        left_id  = build(node[1])
        right_id = build(node[2])
        nid = new_id(op.lower())
        nodes.append({'id': nid, 'type': op, 'label': op})
        edges.append({'from': left_id,  'to': nid})
        edges.append({'from': right_id, 'to': nid})
        return nid

    out_id = build(ast)
    out_nid = new_id('out')
    nodes.append({'id': out_nid, 'type': 'OUTPUT', 'label': 'OUT'})
    edges.append({'from': out_id, 'to': out_nid})
    return nodes, edges, out_nid
