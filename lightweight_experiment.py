
from pathlib import Path
import csv
import hashlib
import statistics
import sys
import time

import cv2
import numpy as np


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "misc"

LIGHTWEIGHT_DIR = BASE_DIR / "lightweight_encryption"

ENCRYPTED_DIR = BASE_DIR / "encrypted_lightweight_dataset"
DECRYPTED_DIR = BASE_DIR / "decrypted_lightweight_dataset"

TRIAL_RESULTS = (
    BASE_DIR / "lightweight_trial_results_improved.csv"
)

SUMMARY_RESULTS = (
    BASE_DIR / "lightweight_summary_results_improved.csv"
)

TRIALS = 10

R = 4
C = 4

ALGORITHM_NAME = "Lightweight-Image-Encryption"


# ============================================================
# 2. IMPORT CUSTOM ALGORITHM
# ============================================================

sys.path.insert(0, str(LIGHTWEIGHT_DIR.resolve()))

from master_key.master_key import generate_master_key

from encryption.encrypt import (
    initialize_cipher,
    encrypt
)

from decryption.algorithm12 import decrypt_image


# ============================================================
# 3. HELPER FUNCTIONS
# ============================================================

def calculate_sha256(data):

    return hashlib.sha256(data).hexdigest()


def calculate_throughput(size_bytes, time_seconds):

    if time_seconds <= 0:
        return 0.0

    return size_bytes / time_seconds / (1024 * 1024)


def calculate_statistics(values):

    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "std_dev": (
            statistics.stdev(values)
            if len(values) > 1 else 0.0
        )
    }


def decrypt_array(encrypted_image, context):

    return decrypt_image(
        eimg=encrypted_image,
        hkey=context.master_key,
        himage=context.himage,
        R=R,
        C=C,
        r0=context.r0,
        r1=context.r1,
        r2=context.r2,
        x=context.initial_x
    )


def verify_image(original, recovered, original_hash):

    if original.shape != recovered.shape:
        return False

    if original.dtype != recovered.dtype:
        return False

    if not np.array_equal(original, recovered):
        return False

    recovered_hash = calculate_sha256(
        recovered.tobytes()
    )

    return recovered_hash == original_hash


# ============================================================
# 4. PREPARE OUTPUT FOLDERS
# ============================================================

ENCRYPTED_DIR.mkdir(parents=True, exist_ok=True)
DECRYPTED_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 5. FIND DATASET IMAGES
# ============================================================

if not INPUT_DIR.is_dir():

    raise FileNotFoundError(
        f"Dataset folder not found: {INPUT_DIR}"
    )

image_files = sorted(
    path for path in INPUT_DIR.rglob("*")
    if path.is_file()
    and path.suffix.lower() in {".tif", ".tiff"}
)

if not image_files:

    raise FileNotFoundError(
        "No TIFF images found."
    )

print("\n========== LIGHTWEIGHT EXPERIMENT ==========")

print(f"Dataset images: {len(image_files)}")
print(f"Trials per image: {TRIALS}")
print("Encryption operations per trial: 1")
print("Decryption operations per trial: 1")
print(f"Tile configuration: {R} x {C}")


# ============================================================
# 6. RUN EXPERIMENTS
# ============================================================

trial_rows = []
summary_rows = []

overall_enc_times = []
overall_dec_times = []

total_bytes = 0
total_enc_seconds = 0.0
total_dec_seconds = 0.0

verified_trials = 0
total_trials = 0


for index, image_path in enumerate(image_files, start=1):

    relative_path = image_path.relative_to(INPUT_DIR)

    print(
        f"\n[{index}/{len(image_files)}] "
        f"Processing {relative_path}"
    )

    # --------------------------------------------------------
    # READ ORIGINAL IMAGE
    # --------------------------------------------------------

    original = cv2.imread(
        str(image_path),
        cv2.IMREAD_UNCHANGED
    )

    if original is None:

        raise RuntimeError(
            f"Could not read image: {image_path}"
        )

    if original.dtype != np.uint8:

        raise ValueError(
            f"Unsupported image data type: "
            f"{relative_path} - {original.dtype}"
        )

    if original.ndim not in (2, 3):

        raise ValueError(
            f"Unsupported image dimensions: {relative_path}"
        )

    if original.ndim == 3 and original.shape[2] not in (3, 4):

        raise ValueError(
            f"Unsupported channel count: {relative_path}"
        )

    original_hash = calculate_sha256(
        original.tobytes()
    )

    original_size = original.nbytes

    # --------------------------------------------------------
    # GENERATE MASTER KEY
    # --------------------------------------------------------

    key_start = time.perf_counter_ns()

    master_key = generate_master_key(
        str(image_path)
    )

    key_generation_ns = (
        time.perf_counter_ns() - key_start
    )

    key_generation_seconds = (
        key_generation_ns / 1_000_000_000
    )

    if len(master_key) != 32:

        raise ValueError(
            f"Invalid master key size: {relative_path}"
        )

    # --------------------------------------------------------
    # INITIALIZE ENCRYPTION CONTEXT
    # --------------------------------------------------------

    context_start = time.perf_counter_ns()

    context = initialize_cipher(master_key)

    context_initialization_ns = (
        time.perf_counter_ns() - context_start
    )

    context_initialization_seconds = (
        context_initialization_ns / 1_000_000_000
    )

    encryption_times = []
    decryption_times = []

    verification_results = []

    final_encrypted = None
    final_decrypted = None

    # --------------------------------------------------------
    # WARM-UP AND INITIAL CORRECTNESS TEST
    # --------------------------------------------------------

    warmup_encrypted = encrypt(
        original,
        context,
        R=R,
        C=C
    )

    warmup_decrypted = decrypt_array(
        warmup_encrypted,
        context
    )

    if not verify_image(
        original,
        warmup_decrypted,
        original_hash
    ):

        raise RuntimeError(
            f"Warm-up verification failed: {relative_path}"
        )

    # --------------------------------------------------------
    # REPEATED TRIALS
    # --------------------------------------------------------

    for trial in range(1, TRIALS + 1):

        # Prepare the decryption input outside timing.
        decryption_input = encrypt(
            original,
            context,
            R=R,
            C=C
        )

        encryption_batch_ns = 0
        decryption_batch_ns = 0

        encrypted_output = None
        decrypted_output = None

        # ----------------------------------------------------
        # MEASURE ENCRYPTION
        # ----------------------------------------------------

        def run_encryption():

            start_ns = time.perf_counter_ns()

            result = encrypt(
                original,
                context,
                R=R,
                C=C
            )

            elapsed_ns = (
                time.perf_counter_ns() - start_ns
            )

            return result, elapsed_ns

        # ----------------------------------------------------
        # MEASURE DECRYPTION
        # ----------------------------------------------------

        def run_decryption():

            start_ns = time.perf_counter_ns()

            result = decrypt_array(
                decryption_input,
                context
            )

            elapsed_ns = (
                time.perf_counter_ns() - start_ns
            )

            return result, elapsed_ns

        # Alternate measurement order.
        if trial % 2 == 1:

            encrypted_output, encryption_batch_ns = (
                run_encryption()
            )

            decrypted_output, decryption_batch_ns = (
                run_decryption()
            )

        else:

            decrypted_output, decryption_batch_ns = (
                run_decryption()
            )

            encrypted_output, encryption_batch_ns = (
                run_encryption()
            )

        # ----------------------------------------------------
        # CALCULATE TIME PER OPERATION
        # ----------------------------------------------------

        encryption_seconds = (
            encryption_batch_ns / 1_000_000_000
        )

        decryption_seconds = (
            decryption_batch_ns / 1_000_000_000
        )

        encryption_times.append(encryption_seconds)
        decryption_times.append(decryption_seconds)

        # ----------------------------------------------------
        # VERIFY OUTSIDE TIMED SECTIONS
        # ----------------------------------------------------

        # Verify encryption output by decrypting it.
        encryption_check = decrypt_array(
            encrypted_output,
            context
        )

        encryption_verified = verify_image(
            original,
            encryption_check,
            original_hash
        )

        # Verify the measured decryption output.
        decryption_verified = verify_image(
            original,
            decrypted_output,
            original_hash
        )

        verified = (
            encryption_verified
            and decryption_verified
        )

        verification_results.append(verified)

        if not verified:

            raise RuntimeError(
                f"Verification failed: "
                f"{relative_path}, trial {trial}"
            )

        final_encrypted = encrypted_output
        final_decrypted = decrypted_output

        # ----------------------------------------------------
        # RECORD TRIAL
        # ----------------------------------------------------

        trial_rows.append({

            "algorithm": ALGORITHM_NAME,

            "filename": str(relative_path),

            "trial": trial,

            "operations_per_trial": 1,

            "original_size_bytes": original_size,

            "encrypted_size_bytes": encrypted_output.nbytes,

            "encryption_batch_time_seconds": (
                encryption_seconds
            ),

            "decryption_batch_time_seconds": (
                decryption_seconds
            ),

            "average_encryption_time_seconds": (
                encryption_seconds
            ),

            "average_decryption_time_seconds": (
                decryption_seconds
            ),

            "encryption_throughput_MB_s": (
                calculate_throughput(
                    original_size,
                    encryption_seconds
                )
            ),

            "decryption_throughput_MB_s": (
                calculate_throughput(
                    original_size,
                    decryption_seconds
                )
            ),

            "verified": verified,

            "original_sha256": original_hash,

            "key_generation_time_seconds": (
                key_generation_seconds
            ),

            "context_initialization_time_seconds": (
                context_initialization_seconds
            )

        })

        overall_enc_times.append(encryption_seconds)
        overall_dec_times.append(decryption_seconds)

        total_enc_seconds += encryption_seconds
        total_dec_seconds += decryption_seconds

        total_bytes += original_size

        total_trials += 1

        if verified:
            verified_trials += 1

    # --------------------------------------------------------
    # SAVE FINAL ENCRYPTED AND DECRYPTED PREVIEWS
    # --------------------------------------------------------

    encrypted_path = (
        ENCRYPTED_DIR / relative_path
    )

    decrypted_path = (
        DECRYPTED_DIR / relative_path
    )

    encrypted_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    decrypted_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not cv2.imwrite(
        str(encrypted_path),
        final_encrypted
    ):

        raise RuntimeError(
            f"Could not save encrypted preview: {encrypted_path}"
        )

    if not cv2.imwrite(
        str(decrypted_path),
        final_decrypted
    ):

        raise RuntimeError(
            f"Could not save decrypted preview: {decrypted_path}"
        )

    # --------------------------------------------------------
    # PER-IMAGE STATISTICS
    # --------------------------------------------------------

    enc_stats = calculate_statistics(encryption_times)
    dec_stats = calculate_statistics(decryption_times)

    all_verified = all(verification_results)

    encrypted_array_size = final_encrypted.nbytes

    encrypted_preview_size = encrypted_path.stat().st_size

    summary_rows.append({

        "algorithm": ALGORITHM_NAME,

        "filename": str(relative_path),

        "original_size_bytes": original_size,

        "encrypted_size_bytes": encrypted_array_size,

        "encryption_overhead_bytes": (
            encrypted_array_size - original_size
        ),

        "encrypted_preview_file_size_bytes": (
            encrypted_preview_size
        ),

        "trials": TRIALS,

        "operations_per_trial": 1,

        "total_operations": TRIALS,

        "mean_encryption_time_seconds": enc_stats["mean"],

        "median_encryption_time_seconds": enc_stats["median"],

        "encryption_time_std_dev_seconds": enc_stats["std_dev"],

        "mean_decryption_time_seconds": dec_stats["mean"],

        "median_decryption_time_seconds": dec_stats["median"],

        "decryption_time_std_dev_seconds": dec_stats["std_dev"],

        "encryption_throughput_MB_s": (
            calculate_throughput(
                original_size,
                enc_stats["mean"]
            )
        ),

        "decryption_throughput_MB_s": (
            calculate_throughput(
                original_size,
                dec_stats["mean"]
            )
        ),

        "verified_trials": sum(verification_results),

        "verification_success": all_verified,

        "tampering_rejected": "N/A - no authentication mechanism",

        "authentication_supported": False,

        "key_generation_time_seconds": key_generation_seconds,

        "context_initialization_time_seconds": (
            context_initialization_seconds
        ),

        "original_sha256": original_hash

    })

    print(
        f"Completed: {relative_path.name} | "
        f"Verified: {sum(verification_results)}/{TRIALS} | "
        f"Mean encryption: {enc_stats['mean']:.6f} s | "
        f"Mean decryption: {dec_stats['mean']:.6f} s"
    )


# ============================================================
# 7. EXPORT TRIAL RESULTS
# ============================================================

with TRIAL_RESULTS.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(trial_rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(trial_rows)


# ============================================================
# 8. EXPORT PER-IMAGE SUMMARY
# ============================================================

with SUMMARY_RESULTS.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(summary_rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(summary_rows)


# ============================================================
# 9. OVERALL RESULTS
# ============================================================

overall_enc_mean = statistics.mean(overall_enc_times)
overall_dec_mean = statistics.mean(overall_dec_times)

print("\n========== FINAL LIGHTWEIGHT RESULTS ==========")

print(f"Images processed: {len(image_files)}")
print(f"Trials per image: {TRIALS}")
print(f"Total encryption operations: {total_trials}")
print(f"Total decryption operations: {total_trials}")

print(
    f"Successful verification trials: "
    f"{verified_trials}/{total_trials}"
)

print(
    f"Overall mean encryption time: "
    f"{overall_enc_mean:.8f} seconds"
)

print(
    f"Overall mean decryption time: "
    f"{overall_dec_mean:.8f} seconds"
)

print(
    f"Aggregate encryption throughput: "
    f"{calculate_throughput(total_bytes, total_enc_seconds):.2f} MB/s"
)

print(
    f"Aggregate decryption throughput: "
    f"{calculate_throughput(total_bytes, total_dec_seconds):.2f} MB/s"
)

print("\n========== OUTPUT FILES ==========")

print(f"Trial results: {TRIAL_RESULTS}")
print(f"Summary results: {SUMMARY_RESULTS}")
print(f"Encrypted previews: {ENCRYPTED_DIR}")
print(f"Decrypted previews: {DECRYPTED_DIR}")


# ============================================================
# 10. FINAL VALIDATION
# ============================================================

if verified_trials != total_trials:

    raise RuntimeError(
        "Some lightweight verification trials failed."
    )

if not all(
    row["verification_success"]
    for row in summary_rows
):

    raise RuntimeError(
        "At least one image failed verification."
    )

print("\nAll lightweight benchmark trials passed verification.")
