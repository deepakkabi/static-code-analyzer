# Syntax analyzer for C tokens - detects missing ;, invalid decl/assign

DECL_KEYWORDS = {'int', 'float', 'char', 'double'}
SKIP_KEYWORDS = {'return', 'if', 'else', 'while', 'for', 'void', 'break', 'continue'}
IGNORE_FUNCTIONS = {'printf', 'scanf', 'main'}
VALID_RHS_TYPES = {'NUMBER', 'FLOAT', 'STRING', 'CHAR_LIT', 'IDENTIFIER'}

def split_into_statements(tokens):
    """Split tokens into statements, flush incomplete on decl keywords."""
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
        if tok_type == 'KEYWORD' and tok_val in DECL_KEYWORDS and current:
            statements.append(current)
            current = []
        current.append(tok)
        if tok_type == 'SYMBOL' and tok_val == ';':
            statements.append(current)
            current = []
    if current:
        statements.append(current)
    return statements

def should_ignore(stmt):
    """Skip structural/preprocessor/control/function calls."""
    if not stmt:
        return True
    first_type, first_val = stmt[0]
    if first_type == 'SYMBOL' and first_val in ('{', '}'):
        return True
    if first_type == 'PREPROCESSOR':
        return True
    if first_type == 'KEYWORD' and first_val in SKIP_KEYWORDS:
        return True
    if first_type == 'KEYWORD' and first_val == 'void':
        return True
    if first_type == 'IDENTIFIER' and first_val in IGNORE_FUNCTIONS:
        return True
    if first_type == 'KEYWORD' and first_val in DECL_KEYWORDS:
        if any(v == '(' for _, v in stmt):
            return True
    return False

MAIN_RETURN_TYPES = {'int', 'void'}

def check_main_declaration(stmt, stmt_no):
    """Check main return type int/void."""
    if len(stmt) < 3 or stmt[0][0] != 'KEYWORD' or stmt[1][0] != 'IDENTIFIER' or stmt[1][1] != 'main' or stmt[2][0] != 'SYMBOL' or stmt[2][1] != '(':
        return None
    return_type = stmt[0][1]
    if return_type not in MAIN_RETURN_TYPES:
        snippet = ' '.join(v for _, v in stmt[:4])
        return f"[Statement {stmt_no}] Invalid main — must be 'int main()' or 'void main()', got '{return_type} main()' → {snippet}"
    return None

def check_missing_semicolon(stmt, stmt_no):
    """Check stmt ends with ;."""
    last_type, last_val = stmt[-1]
    if not (last_type == 'SYMBOL' and last_val == ';'):
        snippet = ' '.join(v for _, v in stmt)
        return f"[Statement {stmt_no}] Missing semicolon ';' → {snippet}"
    return None

def check_invalid_declaration(stmt, stmt_no):
    """Check decl: TYPE ID ..."""
    first_type, first_val = stmt[0]
    if not (first_type == 'KEYWORD' and first_val in DECL_KEYWORDS):
        return None
    if len(stmt) < 2:
        snippet = ' '.join(v for _, v in stmt)
        return f"[Statement {stmt_no}] Invalid declaration — missing var name → {snippet}"
    second_type, second_val = stmt[1]
    if second_type != 'IDENTIFIER':
        snippet = ' '.join(v for _, v in stmt)
        return f"[Statement {stmt_no}] Invalid declaration — expected var after '{first_val}', got '{second_val}' → {snippet}"
    return None

def check_invalid_assignment(stmt, stmt_no):
    """Check = has valid RHS."""
    for i, (tok_type, tok_val) in enumerate(stmt):
        if tok_type != 'OPERATOR' or tok_val != '=':
            continue
        if i + 1 >= len(stmt):
            snippet = ' '.join(v for _, v in stmt)
            return f"[Statement {stmt_no}] Invalid assignment — nothing after '=' → {snippet}"
        next_type, next_val = stmt[i + 1]
        if next_type not in VALID_RHS_TYPES:
            snippet = ' '.join(v for _, v in stmt)
            return f"[Statement {stmt_no}] Invalid assignment — unexpected '{next_val}' after '=' → {snippet}"
    return None

def analyze(tokens):
    """Analyze tokens for syntax errors, return list[str]."""
    errors = []
    statements = split_into_statements(tokens)
    for stmt_no, stmt in enumerate(statements, 1):
        if should_ignore(stmt):
            continue
        for check in [check_missing_semicolon, check_invalid_declaration, check_invalid_assignment, check_main_declaration]:
            err = check(stmt, stmt_no)
            if err:
                errors.append(err)
    return errors

