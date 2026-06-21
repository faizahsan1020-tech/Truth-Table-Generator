# DiscreteLogic — Boolean Expression Analyzer

A full-stack Discrete Mathematics Truth Table Generator built with **Flask (Python)** as the primary backend. All computation — parsing, evaluation, simplification, K-Map generation, circuit data — runs exclusively in Python.

## Features

| Feature | Python Module |
|---|---|
| Expression parsing (recursive-descent) | `utils/boolean_engine.py` |
| Truth table generation | `boolean_engine.generate_truth_table()` |
| Boolean simplification (algebraic + Q-M) | `boolean_engine.simplify_ast()` |
| SOP / POS canonical forms | `boolean_engine.canonical_forms()` |
| Minterm / Maxterm calculation | `boolean_engine.get_minterms_maxterms()` |
| Quine-McCluskey simplification | `boolean_engine.quine_mccluskey()` |
| K-Map generation (2–4 vars, Gray code) | `boolean_engine.generate_kmap()` |
| Step-by-step evaluation | `boolean_engine.evaluate_steps()` |
| Logic gate circuit data (AST→graph) | `boolean_engine.ast_to_gates()` |
| Search history (Python list) | `app.py _history` |
| CSV export | `utils/export.export_csv()` |
| PDF export (ReportLab) | `utils/export.export_pdf()` |

## Supported Operators

| Symbol | Aliases | Operation |
|---|---|---|
| `AND` | `&&`, `&`, `∧`, `*` | Conjunction |
| `OR` | `\|\|`, `\|`, `∨`, `+` | Disjunction |
| `NOT` | `!`, `~`, `¬` | Negation |
| `XOR` | `^`, `⊕` | Exclusive OR |
| `NAND` | `⊼` | NOT-AND |
| `NOR` | `⊽` | NOT-OR |
| `IMP` | `->`, `→`, `=>` | Implication |
| `BICON` | `<->`, `↔`, `<=>` | Biconditional |

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the server
python app.py

# 3. Open in browser
open http://localhost:5000
```

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/validate` | POST | Validate expression syntax |
| `/api/truth-table` | POST | Generate full truth table + canonical forms |
| `/api/simplify` | POST | Simplify expression using Boolean laws |
| `/api/steps` | POST | Step-by-step evaluation for given inputs |
| `/api/kmap` | POST | K-Map data (2–4 variables) |
| `/api/circuit` | POST | Logic gate circuit graph data |
| `/api/history` | GET | Retrieve search history |
| `/api/history` | DELETE | Clear search history |
| `/api/export/csv` | POST | Download truth table as CSV |
| `/api/export/pdf` | POST | Download analysis report as PDF |

## Example Expressions

```
A AND B
NOT (A AND B)
(A OR B) AND NOT C
A XOR B XOR C
A IMP B
(A BICON B) AND C
A NAND (B NOR C)
(A AND B) OR (NOT A AND C)
```

## Project Structure

```
discrete-math/
├── app.py                 # Flask application + API routes
├── requirements.txt
├── utils/
│   ├── boolean_engine.py  # Core discrete math engine
│   └── export.py          # CSV / PDF export
└── templates/
    └── index.html         # Frontend (display only)
```

## Discrete Mathematics Concepts Demonstrated

- **Propositional Logic**: Variables, operators, truth values
- **Truth Tables**: Exhaustive enumeration of 2ⁿ input combinations
- **Canonical Forms**: SOP (Sum of Products), POS (Product of Sums)
- **Minterms & Maxterms**: Σm and ΠM notation
- **Boolean Algebra**: Identity, Null, Idempotent, Complement, De Morgan's, Absorption laws
- **Karnaugh Maps**: Gray-code ordering, 2×2 to 4×4 grids
- **Quine-McCluskey**: Prime implicant computation for minimal SOP
- **Logic Circuits**: AST-to-graph transformation for gate visualization
