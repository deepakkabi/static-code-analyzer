import re

# Keywords
KEYWORDS = {
    'int', 'float', 'char', 'double', 'void',
    'if', 'else', 'while', 'for', 'return',
    'break', 'continue', 'struct', 'true', 'false',
}

# Token rules (most specific first)
TOKEN_RULES = [
    ('PREPROCESSOR', r'#[^\\n]*'),
    ('FLOAT', r'\\d+\\.\\d+'),
    ('NUMBER', r'\\d+'),
    ('STRING', r'"[^"]*"'),
    ('CHAR_LIT', r"'[^'\\\\]'|'\\\\.'"),
    ('OPERATOR', r'[=][=]|[!][=]|[<][=]|[>][=]|[&][&]|[|][|]|[+]|[-]|[*]|[/]|[%]|[=]|[<]|[>]|[!]'),
    ('SYMBOL', r'[(){}\\[\\];,.]'),
    ('IDENTIFIER', r'[A-Za-z_]\\w*'),
    ('WHITESPACE', r'\\s+'),
    ('UNKNOWN', r'.'),
]

MASTER_PATTERN = re.compile(
    '|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_RULES)
)

def tokenize(source_code: str) -> list:
    """Tokenize C-like source code into (type, value) list."""
    tokens = []
    for match in MASTER_PATTERN.finditer(source_code):
        tok_type = match.lastgroup
        value = match.group()
        if tok_type == 'WHITESPACE':
            continue
        if tok_type == 'IDENTIFIER' and value in KEYWORDS:
            tok_type = 'KEYWORD'
        tokens.append((tok_type, value))
    return tokens