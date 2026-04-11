"""Build the `molecules` HuggingFace dataset from ChEMBL SQLite.

Each row is a unique compound with its canonical SMILES and molecule type.
"""

from pathlib import Path

from datasets import Dataset
from tqdm import tqdm

from .db import iter_query

QUERY = """
SELECT
    md.chembl_id,
    cs.canonical_smiles,
    md.molecule_type
FROM molecule_dictionary md
JOIN compound_structures cs ON md.molregno = cs.molregno
WHERE cs.canonical_smiles IS NOT NULL
"""


def build(db_path: str | Path, chunksize: int = 50_000) -> Dataset:
    """Return a Dataset of all ChEMBL compounds with canonical SMILES."""
    records: list[dict] = []
    for chunk in tqdm(iter_query(db_path, QUERY, chunksize=chunksize), desc="molecules"):
        records.extend(
            {k: None if v != v else v for k, v in row.items()}
            for row in chunk.to_dict(orient="records")
        )
    return Dataset.from_list(records)
