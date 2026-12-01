# prepare_eir_for_brainbert.py

import os
import json
from pathlib import Path

import numpy as np
from tqdm import tqdm

from Scripts.Data_Loader import EIRDataset


def sanitize(x):
    return str(x).replace("/", "_").replace("\\", "_").replace(" ", "_")


def prepare_brainbert_data(
    input_dir="./Generated/Data_Train/",
    output_dir="./Generated/BrainBERT/pretrain_data",
    task_type="all",
    dtype=np.float32,
):
    output_dir = Path(output_dir)
    manifest_dir = output_dir / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    dataset = EIRDataset(
        input_dir,
        task_type=task_type,
    )

    manifest_lines = []
    metadata_rows = []

    for i in tqdm(range(len(dataset)), desc="Preparing BrainBERT data"):
        eeg, eye, metadata, label, img = dataset[i]

        data = eeg.get_data()  # expected shape: channels x time
        data = np.asarray(data, dtype=dtype)

        if data.ndim != 2:
            raise ValueError(
                f"Expected EEG shape (channels, time), got {data.shape} for sample {i}"
            )

        subject_id = sanitize(metadata.get("subject_id", f"subject_unknown"))
        trial_id = sanitize(metadata.get("trial_id", f"trial_{i}"))
        task = sanitize(metadata.get("task_type", task_type))

        sample_dir = output_dir / subject_id / trial_id
        sample_dir.mkdir(parents=True, exist_ok=True)

        filename = f"sample_{i:06d}.npy"
        sample_path = sample_dir / filename

        np.save(sample_path, data)

        # BrainBERT README: each line contains path to example and length.
        # Length here = number of time samples.
        rel_path = sample_path.relative_to(output_dir)
        length = data.shape[-1]

        manifest_lines.append(f"{rel_path}\t{length}\n")

        metadata_rows.append(
            {
                "index": i,
                "path": str(rel_path),
                "subject_id": subject_id,
                "trial_id": trial_id,
                "task_type": task,
                "label": int(label) if np.isscalar(label) else str(label),
                "img": int(img) if np.isscalar(img) else str(img),
                "n_channels": int(data.shape[0]),
                "n_times": int(data.shape[1]),
                "sfreq": float(eeg.info["sfreq"]),
                "ch_names": list(eeg.info["ch_names"]),
            }
        )

    manifest_path = manifest_dir / "manifests.tsv"
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.writelines(manifest_lines)

    metadata_path = output_dir / "metadata.jsonl"
    with open(metadata_path, "w", encoding="utf-8") as f:
        for row in metadata_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Saved BrainBERT data to: {output_dir}")
    print(f"Manifest: {manifest_path}")
    print(f"Metadata: {metadata_path}")
    print(f"Samples: {len(dataset)}")


if __name__ == "__main__":
    prepare_brainbert_data(
        input_dir="./Generated/Data_Train/",
        output_dir="./Generated/BrainBERT/pretrain_data",
        task_type="all",
    )