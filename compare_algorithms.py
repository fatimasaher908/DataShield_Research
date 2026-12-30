
from pathlib import Path
import csv
import statistics

BASE_DIR = Path(__file__).resolve().parent

# ============================================================
# 1. INPUT FILES
# ============================================================

FILES = {
    "AES-256-GCM": BASE_DIR / "aes_trial_results_improved.csv",
    "ChaCha20-Poly1305": BASE_DIR / "chacha_trial_results_improved.csv",
    "ASCON-AEAD128": BASE_DIR / "ascon_trial_results_improved.csv",
    "Lightweight-Image-Encryption": BASE_DIR / "lightweight_trial_results_improved.csv",
}

# ============================================================
# 2. ALGORITHM METHODOLOGY AND SECURITY INFORMATION
# ============================================================

ALGORITHM_INFO = {
    "AES-256-GCM": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "operations_per_trial": 20,
        "authentication_supported": True,
        "tampering_test_recorded": False,
        "overhead_interpretation": (
            "Ciphertext/container size minus original file size"
        ),
        "verification_interpretation": (
            "Decryption correctness"
        ),
    },

    "ChaCha20-Poly1305": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "operations_per_trial": 20,
        "authentication_supported": True,
        "tampering_test_recorded": False,
        "overhead_interpretation": (
            "Ciphertext/container size minus original file size"
        ),
        "verification_interpretation": (
            "Decryption correctness"
        ),
    },

    "ASCON-AEAD128": {
        "benchmark_group": "Raw TIFF file bytes",
        "data_representation": "Raw TIFF file bytes",
        "operations_per_trial": 20,
        "authentication_supported": True,
        "tampering_test_recorded": True,
        "overhead_interpretation": (
            "Ciphertext/container size minus original file size"
        ),
        "verification_interpretation": (
            "Decryption correctness"
        ),
    },

    "Lightweight-Image-Encryption": {
        "benchmark_group": "Decoded pixel arrays",
        "data_representation": "Decoded image pixel arrays",
        "operations_per_trial": 1,
        "authentication_supported": False,
        "tampering_test_recorded": False,
        "overhead_interpretation": (
            "Array byte-count difference only; not serialized "
            "encryption storage overhead"
        ),
        "verification_interpretation": (
            "Image reconstruction correctness; not tamper detection"
        ),
    },
}

# ============================================================
# 3. OUTPUT FILES
# ============================================================

OUTPUT_SUMMARY = BASE_DIR / "algorithm_comparison.csv"
OUTPUT_DETAILS = BASE_DIR / "algorithm_per_image.csv"


# ============================================================
# 4. HELPER FUNCTIONS
# ============================================================

def average(values):
    return statistics.mean(values) if values else 0


def read_algorithm(name, path):

    if not path.exists():
        raise FileNotFoundError(
            f"Missing experiment file: {path.name}"
        )

    grouped = {}

    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        reader = csv.DictReader(f)

        required_columns = {
            "filename",
            "average_encryption_time_seconds",
            "average_decryption_time_seconds",
            "encryption_throughput_MB_s",
            "decryption_throughput_MB_s",
            "original_size_bytes",
            "encrypted_size_bytes",
            "verified",
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"{path.name} is missing columns: "
                f"{sorted(missing)}"
            )

        for row in reader:

            filename = (
                row["filename"]
                .replace("/", "\\")
                .casefold()
            )

            enc = float(
                row["average_encryption_time_seconds"]
            )

            dec = float(
                row["average_decryption_time_seconds"]
            )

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
                row["verified"].strip().lower()
                in ("true", "1", "yes")
            )

    if not grouped:
        raise RuntimeError(
            f"No experiment records found in {path.name}"
        )

    return grouped


def write_csv(path, rows):

    if not rows:
        raise RuntimeError(
            f"No data available to write to {path.name}"
        )

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# 5. LOAD EXPERIMENT RESULTS
# ============================================================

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
        "No common image filenames found across all four algorithms."
    )

print(
    f"\nCommon images found across all four algorithms: "
    f"{len(common_files)}"
)


# ============================================================
# 6. PER-IMAGE COMPARISON
# ============================================================

detail_rows = []

for filename in sorted(common_files):

    for algorithm, records in data.items():

        item = records[filename]
        info = ALGORITHM_INFO[algorithm]

        original_size = item["original_sizes"][0]
        encrypted_size = item["encrypted_sizes"][0]

        detail_rows.append({

            "algorithm": algorithm,

            "benchmark_group": info["benchmark_group"],

            "data_representation": info["data_representation"],

            "operations_per_trial": info["operations_per_trial"],

            "authentication_supported": (
                info["authentication_supported"]
            ),

            "tampering_test_recorded": (
                info["tampering_test_recorded"]
            ),

            "overhead_interpretation": (
                info["overhead_interpretation"]
            ),

            "verification_interpretation": (
                info["verification_interpretation"]
            ),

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

            "original_size_bytes": original_size,

            "encrypted_size_bytes": encrypted_size,

            "overhead_bytes": (
                encrypted_size - original_size
            ),

            "verified_measurements": sum(
                item["verified"]
            ),

            "total_measurements": len(
                item["verified"]
            ),
        })


# ============================================================
# 7. OVERALL ALGORITHM SUMMARY
# Each image receives equal weight.
# ============================================================

summary_rows = []

for algorithm, records in data.items():

    selected = [
        records[name]
        for name in common_files
    ]

    info = ALGORITHM_INFO[algorithm]

    enc_times = [
        average(item["encryption_times"])
        for item in selected
    ]

    dec_times = [
        average(item["decryption_times"])
        for item in selected
    ]

    enc_throughputs = [
        average(item["encryption_throughputs"])
        for item in selected
    ]

    dec_throughputs = [
        average(item["decryption_throughputs"])
        for item in selected
    ]

    verified = sum(
        sum(item["verified"])
        for item in selected
    )

    total = sum(
        len(item["verified"])
        for item in selected
    )

    summary_rows.append({

        "algorithm": algorithm,

        "benchmark_group": info["benchmark_group"],

        "data_representation": info["data_representation"],

        "operations_per_trial": info["operations_per_trial"],

        "authentication_supported": (
            info["authentication_supported"]
        ),

        "tampering_test_recorded": (
            info["tampering_test_recorded"]
        ),

        "overhead_interpretation": (
            info["overhead_interpretation"]
        ),

        "verification_interpretation": (
            info["verification_interpretation"]
        ),

        "common_images": len(common_files),

        "average_measurements_per_image": average([
            len(item["encryption_times"])
            for item in selected
        ]),

        "mean_encryption_time_seconds": average(
            enc_times
        ),

        "mean_decryption_time_seconds": average(
            dec_times
        ),

        "mean_encryption_throughput_MB_s": average(
            enc_throughputs
        ),

        "mean_decryption_throughput_MB_s": average(
            dec_throughputs
        ),

        "mean_overhead_bytes": average([
            item["encrypted_sizes"][0]
            - item["original_sizes"][0]
            for item in selected
        ]),

        "verified_measurements": verified,

        "total_measurements": total,

        "verification_rate_percent": (
            verified / total * 100
            if total else 0
        ),
    })


# ============================================================
# 8. SAVE COMPARISON CSV FILES
# ============================================================

write_csv(
    OUTPUT_SUMMARY,
    summary_rows
)

write_csv(
    OUTPUT_DETAILS,
    detail_rows
)


# ============================================================
# 9. DISPLAY OVERALL RESULTS
# ============================================================

print("\n========== ALGORITHM COMPARISON ==========")

for row in summary_rows:

    print(f"\n{row['algorithm']}")

    print(
        f"  Benchmark group: "
        f"{row['benchmark_group']}"
    )

    print(
        f"  Images: "
        f"{row['common_images']}"
    )

    print(
        f"  Measurements per image (average): "
        f"{row['average_measurements_per_image']:.1f}"
    )

    print(
        f"  Operations per trial: "
        f"{row['operations_per_trial']}"
    )

    print(
        f"  Encryption time: "
        f"{row['mean_encryption_time_seconds']:.8f} seconds"
    )

    print(
        f"  Decryption time: "
        f"{row['mean_decryption_time_seconds']:.8f} seconds"
    )

    print(
        f"  Encryption throughput: "
        f"{row['mean_encryption_throughput_MB_s']:.2f} MB/s"
    )

    print(
        f"  Decryption throughput: "
        f"{row['mean_decryption_throughput_MB_s']:.2f} MB/s"
    )

    print(
        f"  Average size difference: "
        f"{row['mean_overhead_bytes']:.2f} bytes"
    )

    print(
        f"  Verification: "
        f"{row['verified_measurements']}/"
        f"{row['total_measurements']} "
        f"({row['verification_rate_percent']:.2f}%)"
    )

    print(
        f"  Authentication supported: "
        f"{row['authentication_supported']}"
    )

    print(
        f"  Separate tampering test recorded: "
        f"{row['tampering_test_recorded']}"
    )


# ============================================================
# 10. PRELIMINARY RANKINGS
# Only compare implementations processing raw TIFF bytes.
# ============================================================

print(
    "\n========== PRELIMINARY RANKINGS =========="
)

comparable_algorithms = [
    row for row in summary_rows
    if row["benchmark_group"] == "Raw TIFF file bytes"
]

for metric, label, reverse in [

    (
        "mean_encryption_time_seconds",
        "Fastest encryption",
        False
    ),

    (
        "mean_decryption_time_seconds",
        "Fastest decryption",
        False
    ),

    (
        "mean_encryption_throughput_MB_s",
        "Highest encryption throughput",
        True
    ),

    (
        "mean_decryption_throughput_MB_s",
        "Highest decryption throughput",
        True
    ),
]:

    ranked = sorted(
        comparable_algorithms,
        key=lambda row: row[metric],
        reverse=reverse
    )

    print(
        f"\n{label}: {ranked[0]['algorithm']}"
    )


print(
    "\nLightweight-Image-Encryption is excluded from "
    "direct rankings because it processes decoded pixel "
    "arrays rather than raw TIFF file bytes."
)


# ============================================================
# 11. METHODOLOGY NOTES
# ============================================================

print("\n========== METHODOLOGY NOTES ==========")

print(
    "All four algorithms use 10 trials per image."
)

print(
    "AES, ChaCha and ASCON use 20 operations per trial."
)

print(
    "Lightweight uses 1 operation per trial."
)

print(
    "AES, ChaCha and ASCON process raw TIFF file bytes."
)

print(
    "Lightweight processes decoded image pixel arrays."
)

print(
    "Lightweight key generation and context initialization "
    "are measured separately from encryption and decryption."
)

print(
    "Lightweight does not provide authenticated tamper detection."
)

print(
    "Only the ASCON tampering test is separately recorded."
)

print(
    "These results compare tested software implementations, "
    "not isolated algorithm performance under identical workloads."
)

print(
    "\nTreat performance rankings as preliminary."
)


# ============================================================
# 12. OUTPUT CONFIRMATION
# ============================================================

print("\n========== COMPARISON FILES CREATED ==========")

print(OUTPUT_SUMMARY.name)
print(OUTPUT_DETAILS.name)

print("\nComparison completed successfully.")
