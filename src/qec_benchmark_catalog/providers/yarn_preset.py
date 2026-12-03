"""Reconstruct paper-noise memory circuits from pinned Yarn inputs."""
from __future__ import annotations

import io
import json
from .._util import digest_bytes
from ..errors import IntegrityError
from ..models import ProviderOutput


def build(params: dict, recipe: dict, *, inputs: dict[str, bytes]) -> ProviderOutput:
    import numpy as np
    import stim

    m = {key: np.load(io.BytesIO(inputs[key]), allow_pickle=False) for key in ("Hx", "Hz", "Lx", "Lz")}
    for key, a in m.items():
        if a.ndim != 2 or not np.all((a == 0) | (a == 1)):
            raise IntegrityError(f"Invalid binary matrix {key}")
        m[key] = a.astype(np.uint8)
    hx, hz, lx, lz = (m[key] for key in ("Hx", "Hz", "Lx", "Lz"))
    n, k = recipe["code"]["n"], recipe["code"]["k"]
    if hx.shape[1] != n or hz.shape[1] != n or lx.shape != (k, n) or lz.shape != (k, n):
        raise IntegrityError("Matrix dimensions disagree with the selected code")
    if np.any(hx @ hz.T % 2) or np.any(lx @ hz.T % 2) or np.any(lz @ hx.T % 2):
        raise IntegrityError("Noncommuting check or logical matrices")
    if not np.array_equal(lx @ lz.T % 2, np.eye(k, dtype=np.uint8)):
        raise IntegrityError("Logical operators are not a paired basis")
    schedule = json.loads(inputs["schedule"])
    layers = {}
    for basis, h in (("X", hx), ("Z", hz)):
        seen = set()
        layers[basis] = []
        for layer in schedule[f"{basis}_layers"]["layers"]:
            pairs = [(int(i), int(j)) for move in layer["moves"] for i, j in move["cz_gates"]]
            if len({i for i, _ in pairs}) != len(pairs) or len({j for _, j in pairs}) != len(pairs):
                raise IntegrityError("Gate conflict in a published layer")
            for i, j in pairs:
                if not (0 <= i < h.shape[0] and 0 <= j < n and h[i, j]) or (i, j) in seen:
                    raise IntegrityError("Schedule does not match the check matrix")
                seen.add((i, j))
            layers[basis].append(pairs)
        if len(seen) != int(h.sum()) or len(layers[basis]) != 12:
            raise IntegrityError("Incomplete or unexpected published schedule")
    mx, mz = len(hx), len(hz)
    xa, za = list(range(n, n+mx)), list(range(n+mx, n+mx+mz))
    mt = mx + mz
    basis, rounds = recipe["experiment"]["memory_basis"], recipe["experiment"]["rounds"]
    p = params["p"]
    c = stim.Circuit()
    c.append("RX" if basis == "X" else "R", range(n))
    def cycle(first: bool):
        t = stim.Circuit()
        t.append("RX", xa)
        t.append("R", za)
        t.append("DEPOLARIZE1", xa + za, p)
        t.append("TICK")
        for b, anc in (("X", xa), ("Z", za)):
            for pairs in layers[b]:
                targets = [q for i,j in pairs for q in ((anc[i],j) if b == "X" else (j,anc[i]))]
                if targets:
                    t.append("CX", targets)
                    t.append("DEPOLARIZE2", targets, p)
                t.append("TICK")
            t.append("DEPOLARIZE1", anc, p)
            t.append("MX" if b == "X" else "M", anc)
            if b == "X":
                t.append("TICK")
        for b, count, offset in (("X",mx,-mt),("Z",mz,-mz)):
            if first and b != basis:
                continue
            for i in range(count):
                rec = [stim.target_rec(offset+i)]
                if not first:
                    rec.append(stim.target_rec(offset+i-mt))
                t.append("DETECTOR", rec, [i,0,0 if b=="X" else 1])
        t.append("SHIFT_COORDS", [], [0,1])
        t.append("TICK")
        return t
    c += cycle(True)
    if rounds > 1:
        c.append(stim.CircuitRepeatBlock(rounds-1,cycle(False)))
    c.append("DEPOLARIZE1", range(n), p)
    c.append("MX" if basis == "X" else "M", range(n))
    h, lo = (hx,lx) if basis == "X" else (hz,lz)
    offset = -n-mt if basis == "X" else -n-mz
    for i,row in enumerate(h):
        c.append("DETECTOR", [stim.target_rec(-n+int(j)) for j in np.flatnonzero(row)] + [stim.target_rec(offset+i)], [i,0,0 if basis=="X" else 1])
    for i,row in enumerate(lo):
        c.append("OBSERVABLE_INCLUDE", [stim.target_rec(-n+int(j)) for j in np.flatnonzero(row)], i)
    labels = [basis]*len(h) + (["X"]*mx+["Z"]*mz)*(rounds-1) + [basis]*len(h)
    return ProviderOutput(c, {"structure": {"data_qubit_ids": list(range(n)), "x_ancilla_ids":xa, "z_ancilla_ids":za,
                    "detector_bases": labels,"observable_labels":[f"{basis}_logical_{i}" for i in range(k)],
                    "detector_semantics":"Yarn matrix row order; X then Z in interior, memory basis at boundaries"},
                "noise":{"parameters":{"p":p,"p_idle":0,"p_data_init":0,"p_cx":p,"p_ancilla_reset":p,"p_measurement":p}},
                "resolved_generation":{"input_sha256":{key:digest_bytes(value) for key,value in inputs.items()},
                                       "x_layers":12,"z_layers":12,"rounds":rounds,"memory_basis":basis},
                "dependency_versions":{"numpy":np.__version__,"stim":stim.__version__}})
