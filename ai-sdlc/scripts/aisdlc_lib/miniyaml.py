"""Small YAML subset reader (no PyYAML on the owner's machine).

Supports: nested maps (2-space indent), block lists of scalars or maps, inline lists [a, b],
quoted strings, ints, true/false/null, '#' comments. Anything else raises YamlError.
"""
import re


class YamlError(ValueError):
    pass


def _scalar(s):
    s = s.strip()
    if s == "" or s in ("null", "~"):
        return None
    if s in ("true", "false"):
        return s == "true"
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    if s.startswith("["):
        if not s.endswith("]"):
            raise YamlError(f"unterminated inline list: {s}")
        inner = s[1:-1].strip()
        return [] if not inner else [_scalar(p) for p in inner.split(",")]
    if s.startswith("{") or s[0] in "&*!|>":
        raise YamlError(f"unsupported YAML syntax: {s}")
    return s


def _strip(line):
    out, q = [], None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or line[i - 1] == " "):
            break
        out.append(ch)
    return "".join(out).rstrip()


def loads(text):
    rows = []
    for n, raw in enumerate(text.splitlines(), 1):
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise YamlError(f"line {n}: tab indentation")
        line = _strip(raw)
        if line.strip():
            rows.append((n, len(line) - len(line.lstrip(" ")), line.strip()))
    if not rows:
        return {}
    val, pos = _block(rows, 0, rows[0][1])
    if pos != len(rows):
        raise YamlError(f"line {rows[pos][0]}: unexpected indentation")
    return val


def _kv(text, n):
    m = re.match(r"^([A-Za-z0-9_.\-]+):(?:\s+(.*))?$", text)
    if not m:
        raise YamlError(f"line {n}: expected 'key: value', got '{text}'")
    return m.group(1), m.group(2)


def _block(rows, pos, indent):
    n, ind, text = rows[pos]
    if ind != indent:
        raise YamlError(f"line {n}: bad indentation")
    if text.startswith("- ") or text == "-":
        return _list(rows, pos, indent)
    return _map(rows, pos, indent)


def _map(rows, pos, indent, first=None):
    out = {}
    while pos < len(rows):
        n, ind, text = rows[pos]
        if ind < indent:
            break
        if ind > indent:
            raise YamlError(f"line {n}: bad indentation")
        if text.startswith("- "):
            break
        k, v = _kv(text, n)
        if k in out:
            raise YamlError(f"line {n}: duplicate key '{k}'")
        pos += 1
        if v is None:
            if pos < len(rows) and (rows[pos][1] > indent or
                                    (rows[pos][1] == indent and rows[pos][2].startswith("- "))):
                out[k], pos = _block(rows, pos, rows[pos][1])
            else:
                out[k] = None
        else:
            out[k] = _scalar(v)
    return out, pos


def _list(rows, pos, indent):
    out = []
    while pos < len(rows):
        n, ind, text = rows[pos]
        if ind < indent or not (text.startswith("- ") or text == "-"):
            break
        if ind > indent:
            raise YamlError(f"line {n}: bad indentation")
        item = text[1:].strip()
        if re.match(r"^[A-Za-z0-9_.\-]+:(\s|$)", item):
            # map item: rewrite first line as a nested row at indent+2
            rows[pos] = (n, indent + 2, item)
            val, pos = _map(rows, pos, indent + 2)
            out.append(val)
        else:
            out.append(_scalar(item))
            pos += 1
    return out, pos
