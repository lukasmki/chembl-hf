# chembl-hf

Download [ChEMBL 36](https://www.ebi.ac.uk/chembl/) and convert it to HuggingFace `datasets` format.

## Datasets produced

| Config | Description | ~Size |
| --- | --- | --- |
| `molecules` | Canonical SMILES for all compounds | 2.4M rows |
| `targets` | Amino-acid sequences for all protein targets | 15K rows |
| `molecule_target_pairs` | Paired SMILES + sequence with pChEMBL activity values | 1–5M rows |

## Setup

```bash
uv sync
```

## Usage

### 1. Download ChEMBL 36

Downloads the SQLite archive (~5.2 GB), verifies the SHA-256 checksum, and extracts it (~22 GB).

```bash
python src/main.py download
```

### 2. Build HuggingFace datasets

```bash
python src/main.py build
```

To skip the large `molecule_target_pairs` dataset:

```bash
python src/main.py build --no-pairs
```

To use a custom path to the SQLite file:

```bash
python src/main.py build --db /path/to/chembl_36.db
```

Datasets are saved to `data/chembl_hf/`.

### 3. Download and build in one step

```bash
python src/main.py all
```

### 4. Verify saved datasets

```bash
python src/main.py verify
```

### 5. Push to HuggingFace Hub

```bash
python src/main.py push --repo your-org/chembl-36
```

## Loading saved datasets

```python
from datasets import load_from_disk

ds = load_from_disk("data/chembl_hf/")
print(ds["molecules"][0])
# {'chembl_id': 'CHEMBL1', 'canonical_smiles': '...', 'molecule_type': 'Small molecule'}

print(ds["targets"][0])
# {'target_chembl_id': 'CHEMBL2095174', 'pref_name': '...', 'sequence': 'MKTAYIAKQRQISFVKSHFSRQ...', ...}

print(ds["molecule_target_pairs"][0])
# {'chembl_id': '...', 'canonical_smiles': '...', 'sequence': '...', 'pchembl_value': 7.5, ...}
```
