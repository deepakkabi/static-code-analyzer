from flask import Flask, render_template, request
from collections import defaultdict
from lexer import tokenize
from parser import analyze as syntax_analyze
from semantic import analyze as semantic_analyze

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    tokens = []
    syntax_errors = []
    semantic_errors = []
    code = ""
    distinct_tokens = []

    if request.method == "POST":
        file = request.files.get("file")
        if file and file.filename:
            code = file.read().decode("utf-8")
        else:
            code = request.form.get("code", "")
        tokens = tokenize(code)
        syntax_errors = syntax_analyze(tokens)
        semantic_errors, _ = semantic_analyze(tokens)
        seen = set()
        distinct_tokens = []
        for tok_type, tok_value in tokens:
            key = (tok_type, tok_value)
            if key not in seen:
                seen.add(key)
                distinct_tokens.append((tok_type, tok_value))

    return render_template(
        "index.html",
        tokens=distinct_tokens,
        syntax_errors=syntax_errors,
        semantic_errors=semantic_errors,
        code=code
    )

if __name__ == "__main__":
    app.run(debug=True)