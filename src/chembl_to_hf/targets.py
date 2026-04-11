"""Build the `targets` HuggingFace dataset from ChEMBL SQLite.

Each row is a (target, component) pair with the amino-acid FASTA sequence.
Multi-component targets (e.g. protein complexes) produce one row per component.
"""

from pathlib import Path

from datasets import Dataset
from tqdm import tqdm

from .db import iter_query

QUERY = """
SELECT
    td.chembl_id          AS target_chembl_id,
    td.pref_name,
    td.target_type,
    td.organism,
    td.tax_id,
    cs.accession,
    cs.sequence
FROM target_dictionary td
JOIN target_components tc ON td.tid = tc.tid
JOIN component_sequences cs ON tc.component_id = cs.component_id
WHERE cs.sequence IS NOT NULL
"""


def build(db_path: str | Path, chunksize: int = 50_000) -> Dataset:
    """Return a Dataset of all ChEMBL targets with their protein sequences."""
    records: list[dict] = []
    for chunk in tqdm(iter_query(db_path, QUERY, chunksize=chunksize), desc="targets"):
        records.extend(
            {k: None if v != v else v for k, v in row.items()}
            for row in chunk.to_dict(orient="records")
        )
    return Dataset.from_list(records)
