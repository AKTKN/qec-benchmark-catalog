"""Run the pinned upstream QUITS implementation in a deterministic child process."""
from __future__ import annotations

import importlib.metadata
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .._util import digest_bytes, digest_json
from ..errors import ProviderError, IntegrityError
from ..models import ProviderOutput


def _verify_quits(commit: str):
    try:
        dist = importlib.metadata.distribution("quits")
        direct = json.loads(dist.read_text("direct_url.json") or "{}")
    except (importlib.metadata.PackageNotFoundError, ValueError) as exc:
        raise ProviderError("Install the pinned optional dependency with pip install '.[quits]'") from exc
    if direct.get("vcs_info", {}).get("commit_id") != commit:
        raise ProviderError("QUITS must be installed from the pinned Git commit; pip install '.[quits]'")
    return dist.version


def build(params: dict, recipe: dict, *, inputs: dict[str, bytes]) -> ProviderOutput:
    import stim
    cfg = recipe["provider_config"]
    _verify_quits(cfg["upstream_commit"])
    with tempfile.TemporaryDirectory(prefix="qbc-quits-") as folder:
        path = Path(folder)
        request = {"config":cfg,"code":recipe["code"],"p":params["p"],"h":inputs.get("h", b"").decode("ascii")}
        (path / "request.json").write_text(json.dumps(request), encoding="utf-8")
        env = dict(os.environ, PYTHONHASHSEED="0")
        try:
            result = subprocess.run([sys.executable,"-m",__name__,str(path)],env=env,capture_output=True,text=True,timeout=900,check=False)
        except subprocess.TimeoutExpired as exc:
            raise ProviderError("Native QUITS generation exceeded 900 seconds") from exc
        if result.returncode:
            raise ProviderError("Native QUITS generation failed: " + result.stderr[-4000:])
        circuit = stim.Circuit((path / "circuit.stim").read_text())
        details = json.loads((path / "details.json").read_text())
        details["resolved_generation"]["input_sha256"] = {key:digest_bytes(val) for key,val in inputs.items()}
        return ProviderOutput(circuit, details)


def _child(path: Path):
    import numpy as np
    import networkx as nx
    import stim
    from quits.qldpc_code.hgp import HgpCode
    from quits.qldpc_code.qlp import QlpCode
    from quits.noise.error_model import ErrorModel
    from quits.qldpc_code.circuit_construction.circuit_build_options import CircuitBuildOptions
    req = json.loads((path / "request.json").read_text())
    cfg, p = req["config"], req["p"]
    version = _verify_quits(cfg["upstream_commit"])
    if cfg["class"] == "HgpCode":
        h = np.loadtxt(io.StringIO(req["h"]),dtype=int)
        code = HgpCode(h,h)
    elif cfg["class"] == "QlpCode":
        b = np.array(cfg["base_matrix_exponents"],dtype=int)
        code = QlpCode(b,b,cfg["lift_size"])
    else:
        raise ProviderError("Unsupported QUITS construction")
    circuit = code.build_circuit(strategy=cfg["strategy"],error_model=ErrorModel(p,p,p,p),num_rounds=cfg["num_rounds"],basis=cfg["basis"],circuit_build_options=CircuitBuildOptions(**cfg["options"]),seed=cfg["seed"])
    if int(code.depth) != cfg["expected_two_qubit_depth"]:
        raise IntegrityError(f"Unexpected QUITS depth: {code.depth}")
    if len(code.data_qubits) != req["code"]["n"] or circuit.num_observables != req["code"]["k"]:
        raise IntegrityError("QUITS code parameters disagree with recipe")
    basis = cfg["basis"]
    layers = [[direction, int(color), [[int(q) for q in edge] for edge in edges]]
              for direction in ("E","N","S","W")
              for color,edges in sorted(getattr(code,f"colored_edges_{direction}").items())]
    details = {"structure":{"data_qubit_ids":[int(q) for q in code.data_qubits],
               "x_ancilla_ids":[int(q) for q in code.xcheck_qubits],"z_ancilla_ids":[int(q) for q in code.zcheck_qubits],
               "detector_bases":[basis]*circuit.num_detectors,"observable_labels":[f"{basis}_logical_{i}" for i in range(circuit.num_observables)],
               "detector_semantics":"Native QUITS memory-basis detectors"},
               "noise":{"parameters":{"p":p,"idle_error":p,"sqgate_error":p,"tqgate_error":p,"spam_error":p}},
               "resolved_generation":{"strategy":cfg["strategy"],"seed":cfg["seed"],"pythonhashseed":0,"depth":int(code.depth),
                                       "gate_schedule_sha256":digest_json(layers),"matrices_sha256":{a:digest_json(np.asarray(getattr(code,a)).tolist()) for a in ("hx","hz","lx","lz")},
                                       "upstream_commit":cfg["upstream_commit"],"historical_schedule_identity":"not established"},
               "dependency_versions":{"quits":version,"networkx":nx.__version__,"numpy":np.__version__,"stim":stim.__version__}}
    (path/"circuit.stim").write_text(str(circuit),encoding="utf-8")
    (path/"details.json").write_text(json.dumps(details),encoding="utf-8")


if __name__ == "__main__":
    _child(Path(sys.argv[1]))
