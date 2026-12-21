"""Immutable reference matrices for developing against the contract."""
import json
from pathlib import Path
from contracts import PayoffMatrix

def load_matrix(name: str) -> PayoffMatrix:
    matrices = json.loads((Path(__file__).parent / "payoff_matrices.json").read_text(encoding="utf-8"))
    table = matrices[name]["payoffs"]
    return {(row, col): tuple(values) for row, columns in table.items()
            for col, values in columns.items()}
