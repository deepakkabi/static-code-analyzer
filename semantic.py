# Semantic analyzer - undeclared vars, type mismatches

DECL_KEYWORDS = {'int', 'float', 'double', 'char'}
SKIP_KEYWORDS = {'return', 'if', 'else', 'while', 'for', 'void', 'break', 'continue'}
IGNORE_FUNCTIONS = {'printf', 'scanf', 'main'}

COMPATIBLE = {
    'int': {'NUMBER', 'IDENTIFIER'},
    'float': {'NUMBER', 'FLOAT', 'IDENTIFIER'},
    'double': {'NUMBER', 'FLOAT', 'IDENTIFIER'},
    'char': {'CHAR_LIT', 'STRING', 'IDENTIFIER'},
}
ARITH_OPS = {'+', '-', '*', '/', '%', '==', '!=', '<', '>', '<=', '>='}

def split_into_statements(tokens):
    """Split tokens into statements on ; { } preprocessor."""
    statements = []
    current = []
    for tok in tokens:
        tok_type, tok_val = tok
        if tok_type == 'SYMBOL' and tok_val in ('{', '}'):
            if current:
                statements.append(current)
                current = []
            statements.append([tok])
            continue
        if tok_type == 'PREPROCESSOR':
            if current:
                statements.append(current)
                current = []
            statements.append([tok])
            continue
        current.append(tok)
        if tok_type == 'SYMBOL' and tok_val == ';':
            statements.append(current)
            current = []
    if current:
        statements.append(current)
    return statements

def _find_op(stmt, op='='):
    for i, (t, v) in enumerate(stmt):
        if t == 'OPERATOR' and v == op:
            return i
    return -1

def _has_arith(tokens):
    return any(t == 'OPERATOR' and v in ARITH_OPS for t, v in tokens)

def classify(stmt):
    """Classify stmt: DECLARATION, DECL_INIT, ASSIGNMENT etc."""
    if not stmt:
        return 'IGNORE'
    first_type, first_val = stmt[0]
    if first_type == 'SYMBOL' and first_val in ('{', '}', ';'):
        return 'IGNORE'
    if first_type == 'PREPROCESSOR':
        return 'IGNORE'
    if first_type == 'KEYWORD' and first_val in SKIP_KEYWORDS:
        return 'IGNORE'
    if first_type == 'KEYWORD' and first_val == 'void':
        return 'IGNORE'
    if first_type == 'IDENTIFIER' and first_val in IGNORE_FUNCTIONS:
        return 'IGNORE'
    if first_type == 'KEYWORD' and first_val in DECL_KEYWORDS:
        if any(v == '(' for _, v in stmt):
            return 'IGNORE'
        if len(stmt) < 3:
            return 'IGNORE'
        eq_idx = _find_op(stmt, '=')
        if eq_idx == -1:
            return 'DECLARATION'
        rhs = stmt[eq_idx + 1 : -1]
        return 'DECL_INIT_EXPR' if _has_arith(rhs) else 'DECL_INIT'
    if first_type == 'IDENTIFIER':
        eq_idx = _find_op(stmt, '=')
        if eq_idx == 1:
            rhs = stmt[eq_idx + 1 : -1]
            return 'ASSIGNMENT_EXPR' if _has_arith(rhs) else 'ASSIGNMENT'
    return 'IGNORE'

def _err_undeclared(var_name, stmt_no):
    return f"[Statement {stmt_no}] Undeclared '{var_name}'"

def check_undeclared(var_name, symbol_table, stmt_no):
    return _err_undeclared(var_name, stmt_no) if var_name not in symbol_table else None

def check_type_mismatch(var_name, declared_type, value_tok, symbol_table, stmt_no):
    tok_type, tok_val = value_tok
    allowed = COMPATIBLE.get(declared_type, set())
    if tok_type in allowed:
        return None
    if tok_type == 'IDENTIFIER':
        if tok_val not in symbol_table:
            return None
        rhs_type = symbol_table[tok_val]
        if rhs_type == declared_type:
            return None
        numeric = {'int', 'float', 'double'}
        if declared_type in numeric and rhs_type in numeric:
            return None
        return f"[Statement {stmt_no}] Type mismatch '{tok_val}'({rhs_type}) to '{var_name}({declared_type})'"
    return f"[Statement {stmt_no}] Type mismatch {tok_type} '{tok_val}' to '{var_name}({declared_type})'"

def check_expression(rhs_tokens, symbol_table, stmt_no):
    errors = []
    seen = set()
    for tok_type, tok_val in rhs_tokens:
        if tok_type != 'IDENTIFIER' or tok_val in DECL_KEYWORDS or tok_val in seen:
            continue
        if tok_val not in symbol_table:
            errors.append(_err_undeclared(tok_val, stmt_no))
            seen.add(tok_val)
    return errors

def analyze(tokens):
    """Semantic analysis: errors list, symbol_table dict."""
    symbol_table = {}
    errors = []
    statements = split_into_statements(tokens)
    for stmt_no, stmt in enumerate(statements, 1):
        kind = classify(stmt)
        if kind == 'DECLARATION':
            _, var_type = stmt[0]
            _, var_name = stmt[1]
            symbol_table[var_name] = var_type
        elif kind == 'DECL_INIT':
            _, var_type = stmt[0]
            _, var_name = stmt[1]
            symbol_table[var_name] = var_type
            eq_idx = _find_op(stmt, '=')
            if eq_idx != -1 and eq_idx + 1 < len(stmt) - 1:
                err = check_type_mismatch(var_name, var_type, stmt[eq_idx + 1], symbol_table, stmt_no)
                if err:
                    errors.append(err)
        elif kind == 'DECL_INIT_EXPR':
            _, var_type = stmt[0]
            _, var_name = stmt[1]
            eq_idx = _find_op(stmt, '=')
            if eq_idx != -1:
                rhs = stmt[eq_idx + 1 : -1]
                errors += check_expression(rhs, symbol_table, stmt_no)
            symbol_table[var_name] = var_type
        elif kind == 'ASSIGNMENT':
            _, var_name = stmt[0]
            err = check_undeclared(var_name, symbol_table, stmt_no)
            if err:
                errors.append(err)
                continue
            var_type = symbol_table[var_name]
            eq_idx = _find_op(stmt, '=')
            if eq_idx != -1 and eq_idx + 1 < len(stmt) - 1:
                err = check_type_mismatch(var_name, var_type, stmt[eq_idx + 1], symbol_table, stmt_no)
                if err:
                    errors.append(err)
        elif kind == 'ASSIGNMENT_EXPR':
            _, var_name = stmt[0]
            err = check_undeclared(var_name, symbol_table, stmt_no)
            if err:
                errors.append(err)
                continue
            eq_idx = _find_op(stmt, '=')
            if eq_idx != -1:
                rhs = stmt[eq_idx + 1 : -1]
                errors += check_expression(rhs, symbol_table, stmt_no)
    return errors, symbol_table

