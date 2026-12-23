#!/usr/bin/env python3
"""Compare the tables and examples in README.md and docs/ with the source.

Reads the source as an AST and never imports the package. No example runs:
each one needs a translation server. Exits 1 on a difference.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE = ast.parse((ROOT / "ovos_translate_server_plugin/__init__.py").read_text("utf-8"))
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
PAGES = {p.relative_to(ROOT).as_posix(): p.read_text("utf-8")
         for p in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]}
CLASSES = {n.name: n for n in TREE.body if isinstance(n, ast.ClassDef)}
CONSTANTS = {n.targets[0].id: n.value.value for n in TREE.body
             if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
TRANSLATOR, DETECTOR = "OVOSTranslateServer", "OVOSLangDetectServer"
failures = []


def check(what, documented, source):
    if documented == source:
        print(f"ok   {what}: {len(source)} item(s)")
    else:
        failures.append(what)
        print(f"FAIL {what}\n  docs:   {documented}\n  source: {source}")


def rows(page, header):
    """Cells of the table whose header row starts with `header`, without backticks."""
    lines = iter(PAGES[page].splitlines())
    for line in lines:
        if line.startswith(header):
            next(lines)
            out = []
            for row in lines:
                if not row.startswith("|"):
                    return out
                out.append([c.strip().replace("`", "") for c in row.strip("|").split("|")])
            return out
    return []


def section(page, title):
    return PAGES[page].split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


def value(node):
    if isinstance(node, ast.Name):
        return CONSTANTS[node.id]
    return node.value


def shown(default):
    return "none" if default is None else json.dumps(default)


def config_keys(cls):
    keys = {}
    for node in ast.walk(CLASSES[cls]):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "self.config.get":
            keys[node.args[0].value] = shown(value(node.args[1]))
    return keys


def methods(cls):
    out = {}
    for node in CLASSES[cls].body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_") and not node.decorator_list:
            names = [a.arg for a in node.args.args[1:]]
            defaults = [None] * (len(names) - len(node.args.defaults)) + node.args.defaults
            params = [n if d is None else f"{n}={json.dumps(d.value)}" for n, d in zip(names, defaults)]
            out[node.name] = (f"{node.name}({', '.join(params)})", names)
    return out


def servers(cls):
    for node in CLASSES[cls].body:
        if isinstance(node, ast.Assign) and node.targets[0].id == "public_servers":
            return [e.value for e in node.value.elts]


def paths():
    out = set()
    for node in ast.walk(TREE):
        if isinstance(node, ast.JoinedStr):
            text = "".join(p.value if isinstance(p, ast.Constant) else "{%s}" % ast.unparse(p.value)
                           for p in node.values)
            if text.startswith("{url}/"):
                out.add("GET " + text.replace("{url}", "<host>", 1).replace("source_for_url", "source"))
    return out


# entry points
source = sorted([name, group, target.split(":")[1]]
                for group, eps in PROJECT["entry-points"].items() for name, target in eps.items())
check("entry points", sorted(r[:3] for r in rows("README.md", "| Entry point |")), source)

# configuration keys and defaults
translator_keys, detector_keys = config_keys(TRANSLATOR), config_keys(DETECTOR)
timeout = shown(CONSTANTS["_DEFAULT_TIMEOUT"])
translator_keys["timeout"] = detector_keys["timeout"] = timeout
source = sorted([k, "both" if k in detector_keys else "translation", v] for k, v in translator_keys.items())
check("config keys", sorted(r[:3] for r in rows("README.md", "| Key |")), source)

# mycroft.conf blocks
modules = {"ovos-translate-plugin-server": translator_keys, "ovos-lang-detector-plugin-server": detector_keys}
for name, text in PAGES.items():
    for block in re.findall(r"^```json\n(.*?)^```", text, re.S | re.M):
        language = json.loads(block)["language"]
        for module, keys in modules.items():
            check(f"{name} config block {module}", sorted(language.get(module, {})), sorted(keys))
        check(f"{name} module names",
              [language["translation_module"], language["detection_module"]], list(modules))

# public servers
table = rows("docs/servers.md", "| Server |")
for column, cls in ((1, TRANSLATOR), (2, DETECTOR)):
    check(f"public servers of {cls}", sorted(r[0] for r in table if r[column] == "yes"), sorted(servers(cls)))

# requests
check("request paths", sorted({r[1] for r in rows("docs/servers.md", "| Call |")}), sorted(paths()))

# status codes and error message
codes = next([e.value for e in n.comparators[0].elts] for n in ast.walk(TREE)
             if isinstance(n, ast.Compare) and isinstance(n.ops[0], ast.NotIn))
events = " ".join(r[0] for r in rows("docs/servers.md", "| Event |"))
check("status codes that raise", re.findall(r"status (\d+) or (\d+)(?! higher)", events)[-1],
      tuple(str(c) for c in codes))
messages = {n.exc.args[0].value for n in ast.walk(TREE) if isinstance(n, ast.Raise) and n.exc
            and ast.unparse(n.exc).startswith("RuntimeError")}
check("RuntimeError message", sorted(set(re.findall(r"All OVOS [^`\n]*!", "\n".join(PAGES.values())))),
      sorted(messages))

# method signatures
for cls in (TRANSLATOR, DETECTOR):
    documented = sorted(re.findall(r"^\| `(\w+\(.*?\))` \|", section("docs/python.md", cls), re.M))
    check(f"methods of {cls}", documented, sorted(sig for sig, _ in methods(cls).values()))

# Python examples: syntax, imported names, method names and keyword arguments
defined = {n.name for n in TREE.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))}
count = 0
for name, text in PAGES.items():
    for block in re.findall(r"^```python\n(.*?)^```", text, re.S | re.M):
        count += 1
        code = ast.parse(block)
        instances, wrong = {}, []
        for node in ast.walk(code):
            if isinstance(node, ast.ImportFrom) and node.module == "ovos_translate_server_plugin":
                wrong += [a.name for a in node.names if a.name not in defined]
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = ast.unparse(node.value.func)
                if func in (TRANSLATOR, DETECTOR):
                    instances[node.targets[0].id] = func
        for node in ast.walk(code):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and ast.unparse(node.func.value) in instances):
                known = methods(instances[node.func.value.id])
                if node.func.attr not in known:
                    wrong.append(node.func.attr)
                else:
                    wrong += [k.arg for k in node.keywords if k.arg not in known[node.func.attr][1]]
        check(f"{name} Python example {count} names", wrong, [])
print(f"Python examples checked (not run, they need a server): {count}")

print(f"differences: {len(failures)}")
sys.exit(1 if failures else 0)
