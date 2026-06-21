"""
Discrete Mathematics Truth Table Generator
Flask Backend — all computation done server-side in Python.
"""

from flask import Flask, request, jsonify, render_template, make_response
from utils.boolean_engine import (
    parse_expression, generate_truth_table, get_minterms_maxterms,
    canonical_forms, get_simplification_steps, generate_kmap,
    ast_to_gates, evaluate_steps, simplified_sop, ParseError
)
from utils.export import export_csv, export_pdf
import json
import time

app = Flask(__name__)

# ─── In-memory history (Python list as stack) ─────────────────────────────────
_history: list = []          # [{expression, timestamp, variables, minterms}]
MAX_HISTORY = 50


def _add_history(expr: str, variables: list, minterms: list):
    entry = {
        'expression': expr,
        'variables': variables,
        'minterms': minterms,
        'timestamp': int(time.time() * 1000)
    }
    # deduplicate
    _history[:] = [h for h in _history if h['expression'] != expr]
    _history.insert(0, entry)
    if len(_history) > MAX_HISTORY:
        _history.pop()


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/truth-table', methods=['POST'])
def api_truth_table():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression is required'}), 400
    try:
        tt = generate_truth_table(expr)
        mm = get_minterms_maxterms(tt['rows'], tt['variables'])
        cf = canonical_forms(tt['rows'], tt['variables'])
        simp = simplified_sop(mm['minterms'], tt['variables'])
        _add_history(expr, tt['variables'], mm['minterms'])
        return jsonify({
            'variables': tt['variables'],
            'rows': tt['rows'],
            'expression': expr,
            'minterms': mm['minterms'],
            'maxterms': mm['maxterms'],
            'sop_notation': mm['sop_notation'],
            'pos_notation': mm['pos_notation'],
            'canonical_sop': cf['sop'],
            'canonical_pos': cf['pos'],
            'simplified_sop': simp,
        })
    except ParseError as e:
        return jsonify({'error': f'Parse error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/simplify', methods=['POST'])
def api_simplify():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression is required'}), 400
    try:
        result = get_simplification_steps(expr)
        return jsonify(result)
    except ParseError as e:
        return jsonify({'error': f'Parse error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/steps', methods=['POST'])
def api_steps():
    data = request.get_json(force=True)
    expr  = (data.get('expression') or '').strip()
    input_vals = data.get('inputs', {})
    if not expr:
        return jsonify({'error': 'Expression is required'}), 400
    try:
        ast, variables = parse_expression(expr)
        env = {}
        for v in variables:
            raw = input_vals.get(v, 0)
            env[v] = bool(int(raw))
        steps, final = evaluate_steps(ast, env)
        return jsonify({'steps': steps, 'final': int(final), 'variables': variables, 'inputs': input_vals})
    except ParseError as e:
        return jsonify({'error': f'Parse error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/kmap', methods=['POST'])
def api_kmap():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression is required'}), 400
    try:
        tt = generate_truth_table(expr)
        if len(tt['variables']) > 4:
            return jsonify({'error': 'K-Map supports up to 4 variables'}), 400
        if len(tt['variables']) < 2:
            return jsonify({'error': 'K-Map requires at least 2 variables'}), 400
        kmap = generate_kmap(tt['rows'], tt['variables'])
        mm   = get_minterms_maxterms(tt['rows'], tt['variables'])
        simp = simplified_sop(mm['minterms'], tt['variables'])
        return jsonify({**kmap, 'simplified_sop': simp, 'minterms': mm['minterms']})
    except ParseError as e:
        return jsonify({'error': f'Parse error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/circuit', methods=['POST'])
def api_circuit():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression is required'}), 400
    try:
        ast, variables = parse_expression(expr)
        nodes, edges, out_id = ast_to_gates(ast)
        return jsonify({'nodes': nodes, 'edges': edges, 'output_id': out_id, 'variables': variables})
    except ParseError as e:
        return jsonify({'error': f'Parse error: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/validate', methods=['POST'])
def api_validate():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'valid': False, 'error': 'Empty expression'})
    try:
        _, variables = parse_expression(expr)
        return jsonify({'valid': True, 'variables': variables, 'count': len(variables)})
    except ParseError as e:
        return jsonify({'valid': False, 'error': str(e)})
    except Exception as e:
        return jsonify({'valid': False, 'error': str(e)})


@app.route('/api/history', methods=['GET'])
def api_history():
    return jsonify(_history)


@app.route('/api/history', methods=['DELETE'])
def api_history_clear():
    _history.clear()
    return jsonify({'ok': True})


@app.route('/api/export/csv', methods=['POST'])
def api_export_csv():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression required'}), 400
    try:
        tt  = generate_truth_table(expr)
        csv_str = export_csv(tt['variables'], tt['rows'], expr)
        resp = make_response(csv_str)
        resp.headers['Content-Type'] = 'text/csv'
        resp.headers['Content-Disposition'] = 'attachment; filename=truth_table.csv'
        return resp
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/pdf', methods=['POST'])
def api_export_pdf():
    data = request.get_json(force=True)
    expr = (data.get('expression') or '').strip()
    if not expr:
        return jsonify({'error': 'Expression required'}), 400
    try:
        tt  = generate_truth_table(expr)
        cf  = canonical_forms(tt['rows'], tt['variables'])
        mm  = get_minterms_maxterms(tt['rows'], tt['variables'])
        pdf = export_pdf(
            tt['variables'], tt['rows'], expr,
            sop=cf['sop'], pos=cf['pos'],
            minterms=mm['minterms'], maxterms=mm['maxterms']
        )
        resp = make_response(pdf)
        resp.headers['Content-Type'] = 'application/pdf'
        resp.headers['Content-Disposition'] = 'attachment; filename=truth_table.pdf'
        return resp
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
