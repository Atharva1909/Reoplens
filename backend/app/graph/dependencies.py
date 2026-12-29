"""Build a dependency-only projection from immutable snapshot data."""

import ast
import posixpath
from collections import defaultdict
from html.parser import HTMLParser


class Assets(HTMLParser):
    def __init__(self, add):
        super().__init__()
        self.add = add

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        key = {"script": "src", "link": "href"}.get(tag)
        if key and fields.get(key):
            self.add(fields[key].split("?")[0], self.getpos()[0])


def javascript(path, content, paths, by_file, unique, add):
    from app.parser.javascript_parser import JS_LANGUAGE, TS_LANGUAGE, TSX_LANGUAGE
    from tree_sitter import Parser

    language = (
        TSX_LANGUAGE
        if path.endswith(".tsx")
        else TS_LANGUAGE
        if path.endswith(".ts")
        else JS_LANGUAGE
    )
    root = Parser(language).parse(content.encode()).root_node
    definitions = {(r["start_line"], r["name"]): r["id"] for r in by_file[path]}

    def walk(node):
        yield node
        for child in node.named_children:
            yield from walk(child)

    bindings = {}
    for node in walk(root):
        if node.type not in ("import_statement", "export_statement", "call_expression"):
            continue
        source = node.child_by_field_name("source")
        if node.type == "call_expression":
            func = node.child_by_field_name("function")
            args = node.child_by_field_name("arguments")
            if (
                not func
                or func.text not in (b"require", b"import")
                or not args
                or not args.named_children
            ):
                continue
            source = args.named_children[0]
        if not source or source.type != "string":
            continue
        value = source.text.decode()[1:-1]
        if not value.startswith("."):
            continue
        base = posixpath.normpath(posixpath.join(posixpath.dirname(path), value))
        module = next(
            (
                base + s
                for s in (
                    "",
                    ".js",
                    ".ts",
                    ".jsx",
                    ".tsx",
                    ".mjs",
                    ".cjs",
                    "/index.js",
                    "/index.ts",
                )
                if base + s in paths
            ),
            None,
        )
        if not module:
            continue
        add(paths[path], paths[module], "imports", source.start_point.row + 1, value)
        if node.type == "call_expression" and node.parent.type == "variable_declarator":
            var = node.parent.child_by_field_name("name")
            if var.type == "identifier":
                bindings[var.text.decode()] = (module, None)
            elif var.type == "object_pattern":
                for key in var.named_children:
                    if key.type == "shorthand_property_identifier_pattern":
                        bindings[key.text.decode()] = (module, key.text.decode())
        for part in walk(node):
            if part.type == "import_specifier":
                name = part.child_by_field_name("name")
                if name:
                    alias = part.child_by_field_name("alias") or name
                    bindings[alias.text.decode()] = (module, name.text.decode())
            elif part.type == "namespace_import" and part.named_children:
                bindings[part.named_children[-1].text.decode()] = (module, None)

    def calls(n, owner):
        if n.type in (
            "function_declaration",
            "generator_function_declaration",
            "method_definition",
            "arrow_function",
        ):
            name = n.child_by_field_name("name")
            if n.type == "arrow_function" and n.parent.type == "variable_declarator":
                name = n.parent.child_by_field_name("name")
            owner = definitions.get(
                (n.start_point.row + 1, name.text.decode() if name else "<anonymous>")
            )
        if n.type in ("call_expression", "new_expression"):
            func = n.child_by_field_name("function") or n.child_by_field_name(
                "constructor"
            )
            if func:
                text = func.text.decode()
                prefix, _, member = text.partition(".")
                module, symbol = bindings.get(prefix, (path, prefix))
                if not member or (prefix in bindings and not symbol):
                    add(
                        owner,
                        unique(module, member or symbol),
                        "calls",
                        n.start_point.row + 1,
                        text,
                    )
        for child in n.named_children:
            calls(child, owner)

    calls(root, paths[path])


def project(files, symbols, relations):
    nodes = {}
    paths = {}
    sources = {}
    by_name = defaultdict(list)
    by_file = defaultdict(list)
    for row in files:
        path = row["relative_path"]
        uid = row["id"]
        paths[path] = uid
        sources[path] = row["content"]
        nodes[uid] = dict(
            id=uid,
            file=uid,
            path=path,
            name=posixpath.basename(path),
            kind="file",
            line=1,
        )
    for row in symbols:
        path, uid = row["file_path"], row["id"]
        if path not in paths:
            continue
        name = row["name"]
        nodes[uid] = dict(
            id=uid,
            file=paths[path],
            path=path,
            name=name,
            kind=row["type"],
            line=row["start_line"],
        )
        by_name[path, name].append(uid)
        by_file[path].append(row)

    links = {}

    def add(a, b, kind, line, detail):
        if not a or not b or a == b:
            return
        links[a, b, kind, line] = dict(
            source=a, target=b, kind=kind, line=line, detail=detail[:160]
        )

    def unique(path, name, parent=None):
        matches = [uid for uid in by_name[path, name] if parents[uid] == parent]
        return matches[0] if len(matches) == 1 else None

    parents = {r["id"]: r["parent_id"] for r in symbols}
    modules = defaultdict(set)
    for path in paths:
        if path.endswith(".py"):
            key = path[:-3].removesuffix("/__init__")
            modules[key].add(path)
            modules[posixpath.basename(key)].add(path)

    parsed = set()
    for path, content in sources.items():
        fid = paths[path]
        folder = posixpath.dirname(path)

        def relative(value):
            return posixpath.normpath(posixpath.join(folder, value))

        if path.endswith(".html"):
            Assets(
                lambda value, line: add(
                    fid, paths.get(relative(value)), "loads", line, value
                )
            ).feed(content)
        if path.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")):
            javascript(path, content, paths, by_file, unique, add)
        if not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(content)
        except (SyntaxError, ValueError, RecursionError):
            continue
        parsed.add(path)

        def module(name, level):
            key = name.replace(".", "/")
            if level:
                key = relative("../" * (level - 1) + key)
                return next(iter(modules[key])) if len(modules[key]) == 1 else None
            for option in (relative(key), key):
                if len(modules[option]) == 1:
                    return next(iter(modules[option]))
            return None

        definitions = {(r["start_line"], r["name"]): r["id"] for r in by_file[path]}

        class Visitor(ast.NodeVisitor):
            def __init__(self):
                self.source = fid
                self.aliases = {}
                self.owner = None

            def visit_Import(self, n):
                for alias in n.names:
                    target = module(alias.name, 0)
                    self.aliases[alias.asname or alias.name] = (target, None)
                    add(self.source, paths.get(target), "imports", n.lineno, alias.name)

            def visit_ImportFrom(self, n):
                for alias in n.names:
                    name = n.module or ""
                    source = module(name, n.level) if name else None
                    symbol = unique(source, alias.name) if source else None
                    if not symbol:
                        source = (
                            module((name + "." if name else "") + alias.name, n.level)
                            or source
                        )
                    self.aliases[alias.asname or alias.name] = (source, symbol)
                    add(self.source, paths.get(source), "imports", n.lineno, alias.name)

            def target(self, node):
                if isinstance(node, ast.Name):
                    if node.id in self.aliases:
                        return self.aliases[node.id][1]
                    return unique(path, node.id)
                if isinstance(node, ast.Attribute):
                    if (
                        isinstance(node.value, ast.Name)
                        and node.value.id in ("self", "cls")
                        and self.owner
                    ):
                        return unique(path, node.attr, self.owner)
                    name = ast.unparse(node.value)
                    if name in self.aliases:
                        p, s = self.aliases[name]
                        return unique(p, node.attr, s) if p else None
                    parent = self.target(node.value)
                    if parent:
                        return unique(nodes[parent]["path"], node.attr, parent)
                return None

            def visit_Call(self, n):
                kind = "calls"
                if (
                    isinstance(n.func, ast.Name)
                    and n.func.id in ("Depends", "Security")
                    and n.args
                ):
                    add(
                        self.source,
                        self.target(n.args[0]),
                        "injects",
                        n.lineno,
                        ast.unparse(n.args[0]),
                    )
                add(
                    self.source,
                    self.target(n.func),
                    kind,
                    n.lineno,
                    ast.unparse(n.func),
                )
                self.generic_visit(n)

            def visit_FunctionDef(self, n):
                previous = self.source, self.aliases, self.owner
                self.source = definitions.get((n.lineno, n.name))
                self.aliases = self.aliases.copy()
                if isinstance(n, ast.ClassDef):
                    self.owner = self.source
                    for base in n.bases:
                        add(
                            self.source,
                            self.target(base),
                            "inherits",
                            base.lineno,
                            ast.unparse(base),
                        )
                self.generic_visit(n)
                self.source, self.aliases, self.owner = previous

            visit_AsyncFunctionDef = visit_FunctionDef
            visit_ClassDef = visit_FunctionDef

        visitor = Visitor()
        for statement in tree.body:
            if isinstance(statement, (ast.Import, ast.ImportFrom)):
                visitor.visit(statement)
        visitor.visit(tree)

    resolved_calls = {(a, b) for a, b, k, _ in links if k == "calls"}
    for row in relations:
        a, b = row["source_entity_id"], row["target_entity_id"]
        if a not in nodes or b not in nodes or nodes[a]["path"] in parsed:
            continue
        if (a, b) in resolved_calls:
            continue
        if row["type"] == "IMPORTS":
            a, b = nodes[a]["file"], nodes[b]["file"]
        if row["confidence"] >= 0.8:
            add(a, b, row["type"].lower(), row["line"], nodes[b]["name"])
    return {"nodes": list(nodes.values()), "links": list(links.values())}
