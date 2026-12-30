
from pathlib import Path
import csv
import statistics

BASE_DIR = Path(__file__).resolve().parent

FILES = {
    "AES-256-GCM": BASE_DIR / "aes_trial_results_improved.csv",
    "ChaCha20-Poly1305": BASE_DIR / "chacha_trial_results_improved.csv",
    "ASCON-AEAD128": BASE_DIR / "ascon_trial_results_improved.csv",
    "Lightweight-Image-Encryption": BASE_DIR / "lightweight_trial_results_improved.csv",
}

ALGORITHM_INFO = {
    "AES-256-GCM": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "authentication_supported": True,
        "tampering_test_recorded": False,
    },
    "ChaCha20-Poly1305": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "authentication_supported": True,
        "tampering_test_recorded": False,
    },
    "ASCON-AEAD128": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "authentication_supported": True,
        "tampering_test_recorded": True,
    },
    "Lightweight-Image-Encryption": {
        "benchmark_group": "Decoded pixel arrays",
        "data_representation": "Decoded image pixel arrays",
        "authentication_supported": False,
        "tampering_test_recorded": False,
    },
}

OUTPUT_SUMMARY = BASE_DIR / "algorithm_comparison.csv"
OUTPUT_DETAILS = BASE_DIR / "algorithm_per_image.csv"


def read_algorithm(name, path):
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path.name}")

    grouped = {}

    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            filename = row["filename"].replace("/", "\\").casefold()

            enc = float(row["average_encryption_time_seconds"])
            dec = float(row["average_decryption_time_seconds"])

            item = grouped.setdefault(filename, {
                "filename": row["filename"],
                "encryption_times": [],
                "decryption_times": [],
                "encryption_throughputs": [],
                "decryption_throughputs": [],
                "original_sizes": [],
                "encrypted_sizes": [],
                "verified": [],
            })

            item["encryption_times"].append(enc)
            item["decryption_times"].append(dec)
            item["encryption_throughputs"].append(
                float(row["encryption_throughput_MB_s"])
            )
            item["decryption_throughputs"].append(
                float(row["decryption_throughput_MB_s"])
            )
            item["original_sizes"].append(
                int(row["original_size_bytes"])
            )
            item["encrypted_sizes"].append(
                int(row["encrypted_size_bytes"])
            )
            item["verified"].append(
                row["verified"].strip().lower() in ("true", "1", "yes")
            )

    return grouped


def average(values):
    return statistics.mean(values) if values else 0


print("Loading experiment results...")

data = {
    name: read_algorithm(name, path)
    for name, path in FILES.items()
}

common_files = set.intersection(
    *(set(records.keys()) for records in data.values())
)

if not common_files:
    raise RuntimeError(
        "No common image filenames found across all three algorithms."
    )

print(f"\nCommon images found: {len(common_files)}")

# Per-image comparison
detail_rows = []

for filename in sorted(common_files):
    for algorithm, records in data.items():
        item = records[filename]

        detail_rows.append({
            "algorithm": algorithm,
            "filename": item["filename"],
            "measurements": len(item["encryption_times"]),
            "mean_encryption_time_seconds": average(
                item["encryption_times"]
            ),
            "mean_decryption_time_seconds": average(
                item["decryption_times"]
            ),
            "mean_encryption_throughput_MB_s": average(
                item["encryption_throughputs"]
            ),
            "mean_decryption_throughput_MB_s": average(
                item["decryption_throughputs"]
            ),
            "original_size_bytes": item["original_sizes"][0],
            "encrypted_size_bytes": item["encrypted_sizes"][0],
            "overhead_bytes": (
                item["encrypted_sizes"][0] - item["original_sizes"][0]
            ),
            "verified_measurements": sum(item["verified"]),
            "total_measurements": len(item["verified"]),
        })


# Overall summary: each image receives equal weight
summary_rows = []

for algorithm, records in data.items():
    selected = [records[name] for name in common_files]

    enc_times = [
        average(item["encryption_times"]) for item in selected
    ]
    dec_times = [
        average(item["decryption_times"]) for item in selected
    ]
    enc_throughputs = [
        average(item["encryption_throughputs"]) for item in selected
    ]
    dec_throughputs = [
        average(item["decryption_throughputs"]) for item in selected
    ]

    verified = sum(
        sum(item["verified"]) for item in selected
    )
    total = sum(
        len(item["verified"]) for item in selected
    )

    summary_rows.append({
        "algorithm": algorithm,
        "common_images": len(common_files),
        "average_measurements_per_image": average([
            len(item["encryption_times"]) for item in selected
        ]),
        "mean_encryption_time_seconds": average(enc_times),
        "mean_decryption_time_seconds": average(dec_times),
        "mean_encryption_throughput_MB_s": average(enc_throughputs),
        "mean_decryption_throughput_MB_s": average(dec_throughputs),
        "mean_overhead_bytes": average([
            item["encrypted_sizes"][0] - item["original_sizes"][0]
            for item in selected
        ]),
        "verified_measurements": verified,
        "total_measurements": total,
        "verification_rate_percent": (
            verified / total * 100 if total else 0
        ),
    })


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


write_csv(OUTPUT_SUMMARY, summary_rows)
write_csv(OUTPUT_DETAILS, detail_rows)

print("\n========== ALGORITHM COMPARISON ==========")

for row in summary_rows:
    print(f"\n{row['algorithm']}")
    print(f"  Images: {row['common_images']}")
    print(f"  Measurements per image (average): "
          f"{row['average_measurements_per_image']:.1f}")
    print(f"  Encryption time: "
          f"{row['mean_encryption_time_seconds']:.8f} seconds")
    print(f"  Decryption time: "
          f"{row['mean_decryption_time_seconds']:.8f} seconds")
    print(f"  Encryption throughput: "
          f"{row['mean_encryption_throughput_MB_s']:.2f} MB/s")
    print(f"  Decryption throughput: "
          f"{row['mean_decryption_throughput_MB_s']:.2f} MB/s")
    print(f"  Average overhead: "
          f"{row['mean_overhead_bytes']:.2f} bytes")
    print(f"  Verification: "
          f"{row['verified_measurements']}/"
          f"{row['total_measurements']} "
          f"({row['verification_rate_percent']:.2f}%)")

print("\n========== PRELIMINARY RANKINGS ==========")

for metric, label, reverse in [
    ("mean_encryption_time_seconds", "Fastest encryption", False),
    ("mean_decryption_time_seconds", "Fastest decryption", False),
    ("mean_encryption_throughput_MB_s", "Highest encryption throughput", True),
    ("mean_decryption_throughput_MB_s", "Highest decryption throughput", True),
]:
    ranked = sorted(summary_rows, key=lambda r: r[metric], reverse=reverse)
    print(f"\n{label}: {ranked[0]['algorithm']}")

print("\nComparison files created:")
print(OUTPUT_SUMMARY.name)
print(OUTPUT_DETAILS.name)

print("\nNOTE: AES and ChaCha use repeated trials.")
print("ASCON currently has one measurement per image.")
print("Treat rankings as preliminary, not a fully controlled benchmark.")
