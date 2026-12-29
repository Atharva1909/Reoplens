"""Resolve references only after all files have been parsed."""

import posixpath
import re
from collections import defaultdict
from pathlib import PurePosixPath
from uuid import uuid4


def scope(result):
    ids = {}
    for e in result.entities:
        old = e.id
        e.id = uuid4().hex
        ids[old] = e.id
    for e in result.entities:
        e.parent_id = ids.get(e.parent_id)
    for ref in result.references:
        ref.source_entity_id = ids.get(ref.source_entity_id)


def resolve(results):
    names, imports = defaultdict(list), defaultdict(dict)
    entities = {}
    for result in results:
        for e in result.entities:
            entities[e.id] = e
            if e.type == "import":
                module = e.import_source or e.name
                if e.language in ("javascript", "typescript"):
                    module = posixpath.normpath(
                        posixpath.join(posixpath.dirname(e.file_path), module)
                    )
                    if module.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")):
                        module = posixpath.splitext(module)[0]
                else:
                    module = (
                        (
                            module
                            if e.language == "java"
                            else module.removesuffix("." + e.name)
                        )
                        .strip(".")
                        .replace(".", "/")
                    )
                imports[e.file_path][e.name] = module
            elif e.type not in ("variable", "document", "element", "selector"):
                names[e.name].append(e)

    def target(src, name):
        bits = name.split(".")
        choices = [
            x
            for x in names[bits[-1]]
            if x.language == src.language
            or {x.language, src.language} <= {"javascript", "typescript"}
        ]
        same = [x for x in choices if x.file_path == src.file_path]
        module = imports[src.file_path].get(bits[0])
        if module:
            matches = [
                x
                for x in choices
                if ("/" + str(PurePosixPath(x.file_path).with_suffix(""))).endswith(
                    "/" + module
                )
            ]
            if matches:
                choices = matches
            else:
                return None
        elif same:
            scoped = [x for x in same if x.parent_id == src.parent_id]
            choices = scoped or same
        else:
            choices = [x for x in choices if x.language == src.language]
        if len(choices) == 1:
            return choices[0], 1.0 if same or module else 0.55

    selectors = defaultdict(list)
    for e in entities.values():
        if e.type == "selector":
            selectors[e.name].append(e.id)
    edges = set()
    for result in results:
        for e in result.entities:
            if e.parent_id:
                edges.add((e.parent_id, e.id, "CONTAINS", 1.0))
            if e.type == "import":
                match = target(e, e.name)
                if match:
                    edges.add((e.id, match[0].id, "IMPORTS", match[1]))
            if e.type == "element":
                for cls in re.findall(r'class=["\x27]([^"\x27]+)', e.name):
                    for word in cls.split():
                        for css in selectors.get("." + word, []):
                            edges.add((e.id, css, "REFERENCES", 0.8))
        for ref in result.references:
            src = entities.get(ref.source_entity_id)
            if src and (match := target(src, ref.target_name)):
                edges.add((src.id, match[0].id, ref.type.upper(), match[1]))
    return sorted(edges)
