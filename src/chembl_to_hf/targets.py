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
    cs.sequence,
    GROUP_CONCAT(DISTINCT csyn.component_synonym) AS gene_names,
    GROUP_CONCAT(DISTINCT pc_l1.pref_name)        AS protein_class_l1,
    GROUP_CONCAT(DISTINCT pc_l2.pref_name)        AS protein_class_l2
FROM target_dictionary td
JOIN target_components tc ON td.tid = tc.tid
JOIN component_sequences cs ON tc.component_id = cs.component_id
LEFT JOIN component_synonyms csyn
    ON cs.component_id = csyn.component_id AND csyn.syn_type = 'GENE'
LEFT JOIN component_class cc ON cs.component_id = cc.component_id
LEFT JOIN protein_classification pc ON cc.protein_class_id = pc.protein_class_id
LEFT JOIN protein_classification pc_l1
    ON pc_l1.class_level = 1
    AND (pc.protein_class_desc = pc_l1.protein_class_desc
         OR pc.protein_class_desc LIKE pc_l1.protein_class_desc || '  %')
LEFT JOIN protein_classification pc_l2
    ON pc_l2.class_level = 2
    AND (pc.protein_class_desc = pc_l2.protein_class_desc
         OR pc.protein_class_desc LIKE pc_l2.protein_class_desc || '  %')
WHERE cs.sequence IS NOT NULL
GROUP BY
    td.chembl_id,
    td.pref_name,
    td.target_type,
    td.organism,
    td.tax_id,
    cs.accession,
    cs.sequence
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
