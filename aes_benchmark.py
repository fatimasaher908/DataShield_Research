
from pathlib import Path
import csv
import hashlib
import os
import statistics
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# ==================================================
# 1. CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "misc"

# Separate folders to preserve previous experiment results
ENCRYPTED_DIR = BASE_DIR / "encrypted_improved"
DECRYPTED_DIR = BASE_DIR / "decrypted_improved"

KEY_FILE = BASE_DIR / "aes_key.bin"

TRIALS = 10

# Number of operations performed in each timed batch
BATCH_OPERATIONS = 20

TRIAL_RESULTS = BASE_DIR / "aes_trial_results_improved.csv"
SUMMARY_RESULTS = BASE_DIR / "aes_summary_results_improved.csv"


# ==================================================
# 2. PREPARE OUTPUT FOLDERS
# ==================================================

ENCRYPTED_DIR.mkdir(parents=True, exist_ok=True)
DECRYPTED_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 3. LOAD THE EXISTING AES KEY
# ==================================================

if not KEY_FILE.exists():
    raise FileNotFoundError(
        "aes_key.bin not found. Run aes_experiment.py first."
    )

key = KEY_FILE.read_bytes()

if len(key) != 32:
    raise ValueError("AES-256 requires a 32-byte key.")

aes = AESGCM(key)

print("AES-256-GCM improved benchmark initialized.")
print(f"Trials per image: {TRIALS}")
print(f"Operations per trial: {BATCH_OPERATIONS}")


# ==================================================
# 4. HELPER FUNCTIONS
# ==================================================

def sha256(data):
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


# ==================================================
# 5. FIND DATASET FILES
# ==================================================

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
        "No TIFF images found in the dataset folder."
    )

print(f"\nDataset images found: {len(image_files)}")


# ==================================================
# 6. RUN EXPERIMENTS
# ==================================================

trial_rows = []
summary_rows = []

for index, image_path in enumerate(image_files, start=1):

    relative_path = image_path.relative_to(INPUT_DIR)

    encrypted_path = (
        ENCRYPTED_DIR / relative_path
    ).with_name(relative_path.name + ".aes")

    decrypted_path = DECRYPTED_DIR / relative_path

    encrypted_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    decrypted_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    # Read original image outside the timed section
    original_data = image_path.read_bytes()

    original_hash = sha256(original_data)
    original_size = len(original_data)

    encryption_times = []
    decryption_times = []

    verification_results = []

    final_encrypted_data = None
    final_decrypted_data = None

    # ----------------------------------------------
    # WARM-UP
    # ----------------------------------------------

    warmup_nonce = os.urandom(12)

    warmup_ciphertext = aes.encrypt(
        warmup_nonce,
        original_data,
        None
    )

    aes.decrypt(
        warmup_nonce,
        warmup_ciphertext,
        None
    )

    # ----------------------------------------------
    # AUTHENTICATION TAMPERING TEST
    # ----------------------------------------------

    test_nonce = os.urandom(12)

    test_ciphertext = aes.encrypt(
        test_nonce,
        original_data,
        None
    )

    tampered_ciphertext = bytearray(test_ciphertext)

    # Change one bit in the authentication tag
    tampered_ciphertext[-1] ^= 1

    tampering_rejected = False

    try:

        aes.decrypt(
            test_nonce,
            bytes(tampered_ciphertext),
            None
        )

    except InvalidTag:

        tampering_rejected = True

    if not tampering_rejected:
        raise RuntimeError(
            f"Tampering test failed for {relative_path}"
        )

    # ----------------------------------------------
    # REPEATED BATCH MEASUREMENTS
    # ----------------------------------------------

    for trial in range(1, TRIALS + 1):

        # Prepare independent ciphertexts for the
        # decryption benchmark outside timed sections.
        #
        # Every encryption uses a fresh nonce.

        decryption_inputs = []

        for operation in range(BATCH_OPERATIONS):

            nonce = os.urandom(12)

            ciphertext = aes.encrypt(
                nonce,
                original_data,
                None
            )

            decryption_inputs.append(
                (nonce, ciphertext)
            )

        # Generate fresh nonces for timed encryption.
        encryption_nonces = [
            os.urandom(12)
            for _ in range(BATCH_OPERATIONS)
        ]

        encrypted_outputs = []
        decrypted_outputs = []

        encryption_batch_ns = 0
        decryption_batch_ns = 0

        # ------------------------------------------
        # ENCRYPTION BATCH
        # ------------------------------------------

        def run_encryption_batch():

            nonlocal_placeholder = None

            start_ns = time.perf_counter_ns()

            results = []

            for nonce in encryption_nonces:

                ciphertext = aes.encrypt(
                    nonce,
                    original_data,
                    None
                )

                results.append(
                    (nonce, ciphertext)
                )

            elapsed_ns = (
                time.perf_counter_ns() - start_ns
            )

            return results, elapsed_ns

        # ------------------------------------------
        # DECRYPTION BATCH
        # ------------------------------------------

        def run_decryption_batch():

            start_ns = time.perf_counter_ns()

            results = []

            for nonce, ciphertext in decryption_inputs:

                recovered = aes.decrypt(
                    nonce,
                    ciphertext,
                    None
                )

                results.append(recovered)

            elapsed_ns = (
                time.perf_counter_ns() - start_ns
            )

            return results, elapsed_ns

        # Alternate which operation is measured first.
        # This helps reduce systematic ordering effects.

        if trial % 2 == 1:

            encrypted_outputs, encryption_batch_ns = (
                run_encryption_batch()
            )

            decrypted_outputs, decryption_batch_ns = (
                run_decryption_batch()
            )

        else:

            decrypted_outputs, decryption_batch_ns = (
                run_decryption_batch()
            )

            encrypted_outputs, encryption_batch_ns = (
                run_encryption_batch()
            )

        # ------------------------------------------
        # CALCULATE AVERAGE TIME PER OPERATION
        # ------------------------------------------

        encryption_seconds = (
            encryption_batch_ns
            / 1_000_000_000
            / BATCH_OPERATIONS
        )

        decryption_seconds = (
            decryption_batch_ns
            / 1_000_000_000
            / BATCH_OPERATIONS
        )

        encryption_times.append(encryption_seconds)
        decryption_times.append(decryption_seconds)

        # ------------------------------------------
        # VERIFY BOTH BATCHES OUTSIDE TIMING
        # ------------------------------------------

        encryption_verified = True
        decryption_verified = True

        for nonce, ciphertext in encrypted_outputs:

            recovered = aes.decrypt(
                nonce,
                ciphertext,
                None
            )

            if (
                recovered != original_data
                or sha256(recovered) != original_hash
            ):

                encryption_verified = False

        for recovered in decrypted_outputs:

            if (
                recovered != original_data
                or sha256(recovered) != original_hash
            ):

                decryption_verified = False

        verified = (
            encryption_verified
            and decryption_verified
        )

        verification_results.append(verified)

        # Save the final operation's encrypted bytes
        # in the format: 12-byte nonce + ciphertext/tag

        last_nonce, last_ciphertext = encrypted_outputs[-1]

        encrypted_data = last_nonce + last_ciphertext

        final_encrypted_data = encrypted_data
        final_decrypted_data = decrypted_outputs[-1]

        # ------------------------------------------
        # RECORD TRIAL RESULTS
        # ------------------------------------------

        trial_rows.append({

            "algorithm": "AES-256-GCM",
            "filename": str(relative_path),

            "trial": trial,

            "operations_per_trial": BATCH_OPERATIONS,

            "original_size_bytes": original_size,

            "encrypted_size_bytes": len(encrypted_data),

            "encryption_batch_time_seconds": (
                encryption_batch_ns / 1_000_000_000
            ),

            "decryption_batch_time_seconds": (
                decryption_batch_ns / 1_000_000_000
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

            "original_sha256": original_hash

        })

    # ----------------------------------------------
    # SAVE LAST TRIAL'S FILES
    # ----------------------------------------------

    encrypted_path.write_bytes(final_encrypted_data)
    decrypted_path.write_bytes(final_decrypted_data)

    # ----------------------------------------------
    # CALCULATE PER-IMAGE STATISTICS
    # ----------------------------------------------

    enc_stats = calculate_statistics(encryption_times)
    dec_stats = calculate_statistics(decryption_times)

    all_verified = all(verification_results)

    summary_rows.append({

        "algorithm": "AES-256-GCM",

        "filename": str(relative_path),

        "original_size_bytes": original_size,

        "encrypted_size_bytes": len(final_encrypted_data),

        "encryption_overhead_bytes": (
            len(final_encrypted_data) - original_size
        ),

        "trials": TRIALS,

        "operations_per_trial": BATCH_OPERATIONS,

        "total_operations": TRIALS * BATCH_OPERATIONS,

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

        "tampering_rejected": tampering_rejected,

        "original_sha256": original_hash

    })

    print(
        f"[{index}/{len(image_files)}] "
        f"{relative_path.name} | "
        f"Verified: {sum(verification_results)}/{TRIALS} | "
        f"Tampering rejected: {tampering_rejected} | "
        f"Mean encryption: {enc_stats['mean']:.8f} s"
    )


# ==================================================
# 7. EXPORT TRIAL-LEVEL RESULTS
# ==================================================

with TRIAL_RESULTS.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(trial_rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(trial_rows)


# ==================================================
# 8. EXPORT PER-IMAGE SUMMARY
# ==================================================

with SUMMARY_RESULTS.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(summary_rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(summary_rows)


# ==================================================
# 9. CALCULATE OVERALL PERFORMANCE
# ==================================================

total_files = len(image_files)

total_trials = len(trial_rows)

total_operations = (
    total_trials * BATCH_OPERATIONS
)

verified_trials = sum(
    row["verified"] for row in trial_rows
)

overall_enc_times = [
    row["average_encryption_time_seconds"]
    for row in trial_rows
]

overall_dec_times = [
    row["average_decryption_time_seconds"]
    for row in trial_rows
]

# Total bytes processed by all operations
total_bytes = sum(
    row["original_size_bytes"] * BATCH_OPERATIONS
    for row in trial_rows
)

total_enc_seconds = sum(
    row["encryption_batch_time_seconds"]
    for row in trial_rows
)

total_dec_seconds = sum(
    row["decryption_batch_time_seconds"]
    for row in trial_rows
)

overall_enc_mean = statistics.mean(overall_enc_times)
overall_dec_mean = statistics.mean(overall_dec_times)


# ==================================================
# 10. PRINT FINAL RESULTS
# ==================================================

print("\n========== IMPROVED AES BENCHMARK ==========")

print(f"Images processed: {total_files}")

print(f"Trials per image: {TRIALS}")

print(f"Operations per trial: {BATCH_OPERATIONS}")

print(f"Total operations: {total_operations}")

print(
    f"Successful verification batches: "
    f"{verified_trials}/{total_trials}"
)

print(
    f"Failed verification batches: "
    f"{total_trials - verified_trials}"
)

print(
    f"Overall mean encryption time: "
    f"{overall_enc_mean:.8f} seconds per operation"
)

print(
    f"Overall median encryption time: "
    f"{statistics.median(overall_enc_times):.8f} seconds"
)

print(
    f"Overall encryption standard deviation: "
    f"{statistics.stdev(overall_enc_times):.8f} seconds"
    if len(overall_enc_times) > 1
    else "Overall encryption standard deviation: 0"
)

print(
    f"Overall mean decryption time: "
    f"{overall_dec_mean:.8f} seconds per operation"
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

print(f"Encrypted files: {ENCRYPTED_DIR}")

print(f"Decrypted files: {DECRYPTED_DIR}")


# ==================================================
# 11. FINAL VALIDATION
# ==================================================

if verified_trials != total_trials:

    raise RuntimeError(
        "Some benchmark verification batches failed."
    )

if not all(
    row["tampering_rejected"]
    for row in summary_rows
):

    raise RuntimeError(
        "An authentication tampering test failed."
    )

print("\nAll AES benchmark trials passed verification.")

print("All AES-GCM tampering tests passed.")
