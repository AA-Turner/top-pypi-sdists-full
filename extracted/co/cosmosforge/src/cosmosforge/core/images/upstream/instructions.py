"""Read Dockerfile instructions without rewriting heredoc bodies."""

import re
import shlex


def instructions(source: str):
    """Yield intact logical instructions, including continuations and heredocs."""
    lines = iter(source.splitlines(keepends=True))
    escape = "\\"
    directives = True
    for line in lines:
        if directives:
            directive = re.match(r"^#\s*escape\s*=\s*([`\\])\s*$", line, re.I)
            if directive:
                escape = directive.group(1)
            elif not re.match(r"^#\s*\w+\s*=", line):
                directives = False
        block = [line]
        logical = []
        current = line
        while True:
            stripped = current.strip()
            if not stripped or stripped.startswith("#"):
                if not logical:
                    break
            else:
                part = current.rstrip()
                continued = part.endswith(escape)
                logical.append(part[:-1] if continued else part)
                if not continued:
                    break
            current = next(lines, "")
            if not current:
                break
            block.append(current)
        instruction = " ".join(logical)
        header_length = len(block)
        # Shell tokenization keeps quoted literals such as "<<EOF" out of the
        # delimiter list, while accepting <<'EOF' and multiple heredocs.
        if re.match(r"^\s*(RUN|COPY|ADD)\s", instruction, re.I):
            lexer = shlex.shlex(instruction, posix=False, punctuation_chars="<")
            lexer.whitespace_split = True
            try:
                tokens = list(lexer)
            except ValueError:
                tokens = []
            for token, word in zip(tokens, tokens[1:]):
                if token != "<<":
                    continue
                tabs = word.startswith("-")
                word = word.removeprefix("-")
                if not word or word == escape:
                    continue
                delimiter = word.strip("\"'")
                for body in lines:
                    block.append(body)
                    value = body.rstrip("\r\n")
                    if (value.lstrip("\t") if tabs else value) == delimiter:
                        break
        yield "".join(block[:header_length]), instruction, "".join(block[header_length:])
