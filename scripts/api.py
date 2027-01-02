#!/usr/bin/env python3
"""Keeps vena/api.txt, the list of Vena's public names with a promise for each.

  api.py             Compare the source with the list. Fails when a stable name is gone or has
                     changed, and when a public name is not on the list.
  api.py --update    Write the list again. New names come in as experimental. A stable name that
                     is gone or has changed needs a line in docs/api.md first, under the version
                     in vena/package.blood.
  api.py --uses DIR  Which names the game in DIR uses, by promise.

What the promises mean is in docs/api.md. To change one, edit the first word of its line.
Needs nothing but Python and the source.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "vena/src"
LIST = ROOT / "vena/api.txt"
NOTES = ROOT / "docs/api.md"
LEVELS = ("stable", "experimental", "internal")
HEAD = """# Vena's public names. Made by scripts/api.py, what the words mean is in docs/api.md.
#   stable        kept, and changed only with a note and a new version
#   experimental  use it, and expect it to change
#   internal      public by accident, leave it alone
# "..." at the end of a type: it has private parts, so only Vena's own functions make one.
"""


def clean(text):
    """The source without comments and with the insides of strings that hold braces kept whole."""
    out, i = [], 0
    while i < len(text):
        if text.startswith('r#"', i):
            end = text.index('"#', i + 3) + 2
            out.append('""')
            i = end
        elif text[i] == '"':
            end = i + 1
            while text[end] != '"':
                end += 2 if text[end] == "\\" else 1
            out.append(text[i:end + 1].replace("{", "\x01").replace("}", "\x02").replace("(", "\x03").replace(")", "\x04").replace(",", "\x05"))
            i = end + 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def whole(text):
    for mark, sign in zip("\x01\x02\x03\x04\x05", "{}(),"):
        text = text.replace(mark, sign)
    return re.sub(r"\s+", " ", text).strip()


def close(text, at):
    """The place after the bracket that closes the one at `at`."""
    depth = 0
    for i in range(at, len(text)):
        if text[i] in "([{":
            depth += 1
        elif text[i] in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("unbalanced")


def parts(text):
    """Split at the commas and line ends that stand outside all brackets."""
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c in "([{<":
            depth += 1
        elif c in ")]}" or (c == ">" and text[i - 1] not in "-="):
            depth -= 1
        elif c == "," and depth == 0:
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return [whole(p) for p in out if p.strip()]


def read_source():
    names = {}
    for path in sorted(SOURCE.rglob("*.blood")):
        if path.name.endswith("_tests.blood"):
            continue
        text = clean(path.read_text())
        for m in re.finditer(r"^((?:@[^\n]*\n|@[^\n]*\) )*)pub (extern service|service|fn|(?:linear )?struct|enum|const|type|trait) ([\w.]+)", text, re.M):
            marks, kind, name = m.groups()
            if kind == "fn":
                end = close(text, text.index("(", m.end()))
                body = re.compile(r"\s*\{|\n(?!\s*(?:->|needs|fails))").search(text, end)
                # `needs { .. }` and `fails { .. }` are part of what a caller sees.
                rest = re.match(r"\s*(?:->\s*(?:[^{\n]|\{(?=\d))*?)?(?=\s*(?:needs|fails|\{))(?:\s*needs\s*\{[^}]*\})?(?:\s*fails\s*\{[^}]*\})?", text[end:])
                end += rest.end() if rest else body.start() - end
                shape = whole(text[m.end():end])
            elif kind == "const":
                shape = whole(text[m.end():text.index("\n", m.end())])
            elif kind in ("struct", "linear struct", "enum"):
                at = text.index("{", m.end())
                fields = parts(text[at + 1:close(text, at) - 1])
                seen = [f for f in fields if not re.match(r"(?:@\S+ )*priv ", f)]
                seen = [re.sub(r"@std\.Json\([^)]*\) ", "", f) for f in seen]
                derives = ", ".join(sorted(set(re.findall(r"\w[\w.]*", " ".join(re.findall(r"@derive\(([^)]*)\)", marks))))))
                shape = whole(text[m.end():at]) + " { " + ", ".join(seen + (["..."] if len(seen) < len(fields) else [])) + " }"
                if derives:
                    shape += f" derives {derives}"
            else:
                shape = ""
            if name in names:
                sys.exit(f"{name} is public twice")
            names[name] = (kind.split()[-1], ("linear " if "linear" in kind else "") + whole(shape))
    return names


def read_list():
    names = {}
    for line in LIST.read_text().splitlines() if LIST.exists() else []:
        if not line or line.startswith("#"):
            continue
        level, kind, rest = line.split(" ", 2)
        name = re.match(r"[\w.]+", rest).group()
        if level not in LEVELS:
            sys.exit(f"{LIST.name}: {name} is {level}. Choose {', '.join(LEVELS)}")
        names[name] = (level, kind, rest[len(name):].strip())
    return names


def only_adds(kind, old, new):
    """True when nothing that compiles against the old shape stops: new parameters and fields
    at the end, with a default, and new things a type can do."""
    if kind == "fn":
        a, b = old.index("("), new.index("(")
        x, y = close(old, a), close(new, b)
        before, after = parts(old[a + 1:x - 1]), parts(new[b + 1:y - 1])
        return old[:a] == new[:b] and old[x:] == new[y:] and after[:len(before)] == before and all(" = " in p for p in after[len(before):])
    if kind == "struct":
        a, b = old.index("{"), new.index("{")
        x, y = close(old, a), close(new, b)
        before, after = parts(old[a + 1:x - 1]), parts(new[b + 1:y - 1])
        can = [set(re.findall(r"[\w.]+", s.replace("derives", ""))) for s in (old[x:], new[y:])]
        return old[:a] == new[:b] and all(f in after for f in before) and ("..." in before or "..." not in after) \
            and all(" = " in f for f in after if f not in before and f != "...") and can[0] <= can[1]
    return False


def compare(source, listed):
    gone, changed, grown, fresh = [], [], [], []
    for name, (level, kind, shape) in listed.items():
        now = source.get(name)
        if now == (kind, shape):
            continue
        if now and now[0] == kind and only_adds(kind, shape, now[1]):
            grown.append(name)
        elif level == "stable":
            (changed if now else gone).append(name)
        else:
            grown.append(name)
    fresh = [n for n in source if n not in listed]
    return gone, changed, grown, fresh


def noted(name):
    version = re.search(r'version: "([^"]+)"', (ROOT / "vena/package.blood").read_text()).group(1)
    section = re.search(rf"^### {re.escape(version)}\b.*?(?=^### |\Z)", NOTES.read_text(), re.M | re.S)
    return bool(section) and f"`{name}`" in section.group()


def write_list(source, listed):
    lines = [f"{listed[n][0] if n in listed else 'experimental'} {k} {n}{'' if not s or s[0] in '(<' else ' '}{s}".replace(" : ", ": ")
             for n, (k, s) in sorted(source.items())]
    LIST.write_text(HEAD + "\n".join(lines) + "\n")


def uses(folder, listed):
    text = "\n".join(clean(p.read_text()) for p in pathlib.Path(folder).rglob("*.blood") if "vena" not in p.parts[len(pathlib.Path(folder).parts):])
    found = {n for n in re.findall(r"\bvena\.([A-Za-z_]\w*(?:\.[a-z_]\w*)?)", text)}
    found = {n if n in listed else n.split(".")[0] for n in found}
    for level in LEVELS:
        these = sorted(n for n in found if n in listed and listed[n][0] == level)
        print(f"{level}: {len(these)}\n  {' '.join(these)}")
    print("Methods called on a value, as in world.spawn(..), are not in this list.")


def main(args):
    if args == ["-h"] or args == ["--help"]:
        sys.exit(__doc__)
    listed = read_list()
    if len(args) == 2 and args[0] == "--uses":
        return uses(args[1], listed)
    if args not in ([], ["--update"]):
        sys.exit(__doc__)
    source = read_source()
    gone, changed, grown, fresh = compare(source, listed)
    broken = gone + changed
    if args:
        silent = [n for n in broken if not noted(n)]
        if silent:
            sys.exit("Stable names are gone or have changed. Say so in docs/api.md under this version first:\n  " + "\n  ".join(silent))
        write_list(source, listed)
        print(f"Wrote {LIST.relative_to(ROOT)}: {len(source)} names, {len(fresh)} new, {len(broken)} stable ones changed")
        return
    for n in gone:
        print(f"GONE     {n} is stable, and no longer there")
    for n in changed:
        print(f"CHANGED  {n} is stable\n  was  {listed[n][2]}\n  now  {source[n][1]}")
    for n in grown + fresh:
        print(f"{'NEW     ' if n in fresh else 'DIFFERS '} {n}")
    if broken or grown or fresh:
        sys.exit("The public names are not the ones in vena/api.txt.\n"
                 + ("A stable name needs a note in docs/api.md, see there. " if broken else "") + "Then run scripts/api.py --update and look at the difference.")
    counts = [sum(1 for v in listed.values() if v[0] == level) for level in LEVELS]
    print("Public names: " + ", ".join(f"{n} {level}" for n, level in zip(counts, LEVELS)))


main(sys.argv[1:])
