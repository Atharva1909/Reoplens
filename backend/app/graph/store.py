"""Embedded property graph, one immutable database per analysis."""

from pathlib import Path
from uuid import UUID

import kuzu
from app.config import settings


def location(repo):
    return Path(settings.database_url).resolve().parent / (str(UUID(repo)) + ".kuzu")


def write(repo, files, entities, edges):
    nodes = {
        e.id: (e.name, e.type, e.file_path, e.start_line, e.end_line) for e in entities
    }
    links = list(edges)
    for path, fid in files.items():
        nodes[fid] = (path.split("/")[-1], "file", path, 1, 1)
        child = fid
        for parent in Path(path).parents:
            key = "dir:" + parent.as_posix()
            links.append((key, child, "CONTAINS", 1.0))
            if key in nodes:
                break
            nodes[key] = (parent.name or "Root", "directory", parent.as_posix(), 0, 0)
            child = key
    links.extend(
        (files[e.file_path], e.id, "DEFINES", 1.0) for e in entities if not e.parent_id
    )
    with (
        kuzu.Database(
            str(location(repo)), buffer_pool_size=128 << 20, max_num_threads=2
        ) as db,
        kuzu.Connection(db) as c,
    ):
        c.execute(
            "CREATE NODE TABLE Item(uid STRING, name STRING, kind STRING, path STRING, firstLine INT64, lastLine INT64, PRIMARY KEY(uid))"
        )
        c.execute(
            "CREATE REL TABLE Link(FROM Item TO Item, kind STRING, weight DOUBLE)"
        )
        rows = [
            dict(uid=k, n=v[0], kind=v[1], p=v[2], a=v[3], b=v[4])
            for k, v in nodes.items()
        ]
        for i in range(0, len(rows), 500):
            c.execute(
                "UNWIND $rows AS r CREATE (:Item {uid:r.uid,name:r.n,kind:r.kind,path:r.p,firstLine:r.a,lastLine:r.b})",
                {"rows": rows[i : i + 500]},
            )
        rows = [dict(src=a, dst=b, kind=t, w=w) for a, b, t, w in links]
        for i in range(0, len(rows), 500):
            c.execute(
                "UNWIND $rows AS r MATCH (a:Item {uid:r.src}), (b:Item {uid:r.dst}) CREATE (a)-[:Link {kind:r.kind,weight:r.w}]->(b)",
                {"rows": rows[i : i + 500]},
            )


def view(repo, center, depth, limit):
    nodes, edges = {}, {}
    with (
        kuzu.Database(
            str(location(repo)),
            read_only=True,
            buffer_pool_size=64 << 20,
            max_num_threads=2,
        ) as db,
        kuzu.Connection(db) as c,
    ):
        frontier = [center or "dir:."]
        for _ in range(depth):
            rows = c.execute(
                """MATCH (a:Item)-[e:Link]->(b:Item)
                WHERE a.uid IN $ids OR b.uid IN $ids RETURN a,e,b ORDER BY a.path,b.path,b.firstLine LIMIT """
                + str(limit * 4),
                {"ids": frontier},
            )
            before = set(nodes)
            while rows.has_next():
                a, e, b = rows.get_next()
                for n in (a, b):
                    if len(nodes) < limit:
                        nodes[n["uid"]] = dict(
                            id=n["uid"],
                            name=n["name"],
                            type=n["kind"],
                            file_path=n["path"],
                            start_line=n["firstLine"],
                            end_line=n["lastLine"],
                        )
                if a["uid"] in nodes and b["uid"] in nodes:
                    edges[a["uid"], b["uid"], e["kind"]] = dict(
                        source=a["uid"],
                        target=b["uid"],
                        type=e["kind"],
                        confidence=e["weight"],
                    )
            frontier = list(nodes.keys() - before)
            if not frontier or len(nodes) >= limit:
                break
    return dict(
        nodes=list(nodes.values()),
        edges=list(edges.values()),
        total_nodes=len(nodes),
        total_edges=len(edges),
    )
