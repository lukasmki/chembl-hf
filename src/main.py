"""CLI entry point for the ChEMBL → HuggingFace pipeline.

Usage:
    # 1. Download ChEMBL 36 SQLite (5.2 GB download, ~22 GB extracted)
    python src/main.py download

    # 2. Build HuggingFace datasets from the local SQLite file
    python src/main.py build

    # 3. Download then build in one step
    python src/main.py all

    # 4. (Optional) Push datasets to the HuggingFace Hub
    python src/main.py push --repo your-org/chembl-36
"""

import argparse
from pathlib import Path

DATA_DIR = Path("data/chembl")
DB_PATH = DATA_DIR / "chembl_36" / "chembl_36_sqlite" / "chembl_36.db"
HF_DIR = Path("data/chembl_hf")


def cmd_download(args: argparse.Namespace) -> None:
    from chembl_to_hf.download import download, extract, verify

    download(DATA_DIR)
    verify(DATA_DIR)
    extract(DATA_DIR)


def cmd_build(args: argparse.Namespace) -> None:
    from datasets import DatasetDict

    from chembl_to_hf import molecules, pairs, targets

    db = args.db or DB_PATH
    if not Path(db).exists():
        raise FileNotFoundError(
            f"SQLite database not found at {db}. Run `python src/main.py download` first."
        )

    print("Building molecules dataset...")
    ds_molecules = molecules.build(db)

    print("Building targets dataset...")
    ds_targets = targets.build(db)

    ds = DatasetDict({"molecules": ds_molecules, "targets": ds_targets})

    if not args.no_pairs:
        print("Building molecule_target_pairs dataset...")
        ds["molecule_target_pairs"] = pairs.build(db)

    HF_DIR.mkdir(parents=True, exist_ok=True)
    ds.save_to_disk(str(HF_DIR))
    print(f"Saved to {HF_DIR}/")
    print(ds)


def cmd_push(args: argparse.Namespace) -> None:
    from datasets import load_from_disk
    from huggingface_hub import DatasetCard

    if not HF_DIR.exists():
        raise FileNotFoundError(
            f"{HF_DIR} not found. Run `python src/main.py build` first."
        )

    ds = load_from_disk(str(HF_DIR))
    for config_name, dataset in ds.items():
        print(f"Pushing {config_name} → {args.repo}...")
        dataset.push_to_hub(args.repo, config_name=config_name)

    card_path = Path("DATASET_CARD.md")
    if card_path.exists():
        print("Uploading dataset card...")
        DatasetCard.load(card_path).push_to_hub(args.repo)

    print("Done.")


def cmd_verify(args: argparse.Namespace) -> None:
    from datasets import load_from_disk

    ds = load_from_disk(str(HF_DIR))
    print(ds)
    for name, dataset in ds.items():
        print(f"\n--- {name} (first row) ---")
        print(dataset[0])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ChEMBL 36 → HuggingFace dataset pipeline"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("download", help="Download and extract ChEMBL 36 SQLite")

    p_build = sub.add_parser("build", help="Build HuggingFace datasets from SQLite")
    p_build.add_argument(
        "--db", default=None, help=f"Path to chembl_36.db (default: {DB_PATH})"
    )
    p_build.add_argument(
        "--no-pairs",
        action="store_true",
        help="Skip building the large molecule_target_pairs dataset",
    )

    p_push = sub.add_parser("push", help="Push datasets to HuggingFace Hub")
    p_push.add_argument(
        "--repo", required=True, help="HuggingFace repo id, e.g. org/chembl-36"
    )

    sub.add_parser("verify", help="Load saved datasets and print summary")

    p_all = sub.add_parser("all", help="Run download + build in sequence")
    p_all.add_argument(
        "--no-pairs", action="store_true", help="Skip molecule_target_pairs"
    )

    args = parser.parse_args()

    if args.command == "download":
        cmd_download(args)
    elif args.command == "build":
        cmd_build(args)
    elif args.command == "push":
        cmd_push(args)
    elif args.command == "verify":
        cmd_verify(args)
    elif args.command == "all":
        cmd_download(args)
        args.db = None
        cmd_build(args)


if __name__ == "__main__":
    main()
