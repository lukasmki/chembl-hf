"""Build the `molecule_target_pairs` HuggingFace dataset from ChEMBL SQLite.

Each row pairs a compound's canonical SMILES with a target's amino-acid
sequence and the measured bioactivity (pChEMBL value, -log10 scale).

Multi-component targets have their sequences concatenated with '|'.

Only rows where both SMILES and sequence are present, and pchembl_value is
non-null, are included.
"""

from pathlib import Path

from datasets import Dataset
from tqdm import tqdm

from .db import iter_query

# Aggregate sequences for multi-component targets using GROUP_CONCAT.
# pchembl_value is the standardised -log10 activity (e.g. pIC50, pKi).
QUERY = """
SELECT
    md.chembl_id,
    cs.canonical_smiles,
    td.chembl_id          AS target_chembl_id,
    td.pref_name          AS target_pref_name,
    td.organism,
    GROUP_CONCAT(cseq.sequence, '|') AS sequence,
    act.standard_type,
    act.standard_value,
    act.standard_units,
    act.standard_relation,
    act.pchembl_value,
    asy.assay_type
FROM activities act
JOIN assays asy              ON act.assay_id      = asy.assay_id
JOIN molecule_dictionary md  ON act.molregno       = md.molregno
JOIN compound_structures cs  ON md.molregno        = cs.molregno
JOIN target_dictionary td    ON asy.tid            = td.tid
JOIN target_components tc    ON td.tid             = tc.tid
JOIN component_sequences cseq ON tc.component_id  = cseq.component_id
WHERE cs.canonical_smiles IS NOT NULL
  AND cseq.sequence IS NOT NULL
  AND act.pchembl_value IS NOT NULL
GROUP BY
    act.activity_id,
    md.chembl_id,
    cs.canonical_smiles,
    td.chembl_id,
    td.pref_name,
    td.organism,
    act.standard_type,
    act.standard_value,
    act.standard_units,
    act.standard_relation,
    act.pchembl_value,
    asy.assay_type
"""


def build(db_path: str | Path, chunksize: int = 50_000) -> Dataset:
    """Return a Dataset of paired (SMILES, sequence, pchembl_value) rows."""
    def _generate():
        for chunk in tqdm(iter_query(db_path, QUERY, chunksize=chunksize), desc="pairs"):
            for row in chunk.to_dict(orient="records"):
                yield {k: None if v != v else v for k, v in row.items()}

    return Dataset.from_generator(_generate)
