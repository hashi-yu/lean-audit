"""Keep source offsets intact while hiding comments and literal contents."""

import re

_START = re.compile(r"""--|/-|(?<![\w'])r(#+)"|"|«|(?<![\w'])'(?:\\.|[^'\\\n])'""")
_BLOCK = re.compile(r"/-|-/")
_STRING = re.compile(r'\\[\s\S]|"')


def mask_literals(source: str) -> str:
    parts = []
    end = 0
    while match := _START.search(source, end):
        parts.append(source[end : match.start()])
        token = match[0]
        end = match.end()
        if token == "--":
            newline = source.find("\n", end)
            end = len(source) if newline == -1 else newline
        elif token == "/-":
            depth = 1
            for marker in _BLOCK.finditer(source, end):
                depth += 1 if marker[0] == "/-" else -1
                if depth == 0:
                    end = marker.end()
                    break
            else:
                end = len(source)
        elif token == '"':
            end = next(
                (m.end() for m in _STRING.finditer(source, end) if m[0] == '"'),
                len(source),
            )
        elif token == "«" or match[1]:
            closer = "»" if token == "«" else '"' + match[1]
            close = source.find(closer, end)
            end = len(source) if close == -1 else close + len(closer)
        masked = " " * (end - match.start())
        # Keep a placeholder so a literal cannot join unrelated syntax.
        parts.append(masked if token in ("--", "/-") else "_" + masked[1:])
    parts.append(source[end:])
    return "".join(parts)
