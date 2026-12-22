"""Version 2 rank references: nonnegative ray instances, negative graph fallbacks."""
from .core import iter_records, require
from .rays import linked_vector, resolve_graph

ENCODING = "hmec-ray-first-v2"


class WitnessIndex:
    def __init__(self, root):
        self.root = root
        self.graphs = list(iter_records(root, "graphs"))
        self.links = list(iter_records(root, "graph-ray-links"))
        self.by_id = {g["id"]: -i-1 for i, g in enumerate(self.graphs)}
        require(len(self.by_id) == len(self.graphs), "duplicate graph")
        self.original = []
        for i, link in enumerate(self.links):
            key = link["id"]
            ref = self.by_id.get(key)
            require(ref is not None and ref < 0, "unknown or duplicate ray instance")
            self.original.append(self.graphs[-ref-1])
            self.by_id[key] = i

    def graph(self, ref):
        require(type(ref) is int and -len(self.graphs) <= ref < len(self.links), "witness reference")
        if ref >= 0:
            return self.original[ref]
        g = self.graphs[-ref-1]
        require(self.by_id[g["id"]] == ref, "graph fallback bypasses available ray")
        return g

    def vectors(self):
        """Read linked rows from rays, using the original model only as an equality check."""
        rays = list(iter_records(self.root, "rays"))
        values = {}
        for ref in self.by_id.values():
            g = self.graph(ref)
            if ref < 0:
                values[ref] = g["vector_numerators"]
                continue
            link = self.links[ref]
            i = link["ray_record"]
            require(type(i) is int and 0 <= i < len(rays), "ray record")
            v = linked_vector(rays[i], link)
            require(g["vector_denominator"] == 1 and v == g["vector_numerators"], "witness vector")
            values[ref] = v
        return values

    def expand(self, rank, *, original=False):
        """Return legacy IDs for joins, and graph realizations in certificate order."""
        ids, models, links = [], [], {}
        for ref in [*rank["saturated_refs"], rank["outside_ref"]]:
            g = self.graph(ref)
            ids.append(g["id"])
            if ref >= 0:
                links[g["id"]] = self.links[ref]
                if not original:
                    g = resolve_graph(self.root, g, self.links[ref])
            models.append(g)
        return {"rank_certificate": {**rank, "saturated_graph_ids": ids[:-1], "outside_graph_id": ids[-1]},
                "graph_ray_links": links, "graphs": models}
