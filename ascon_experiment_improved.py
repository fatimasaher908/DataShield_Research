
from pathlib import Path
import ctypes
from ctypes import (
    c_ubyte,
    c_ulonglong,
    c_int,
    POINTER,
    byref,
)
import csv
import hashlib
import os
import statistics
import time


# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "misc"
DLL_PATH = BASE_DIR / "ascon.dll"
KEY_PATH = BASE_DIR / "ascon_key.bin"

ENCRYPTED_DIR = BASE_DIR / "encrypted_ascon_improved"
DECRYPTED_DIR = BASE_DIR / "decrypted_ascon_improved"

TRIAL_CSV = BASE_DIR / "ascon_trial_results_improved.csv"
SUMMARY_CSV = BASE_DIR / "ascon_summary_results_improved.csv"

ALGORITHM = "ASCON-AEAD128"

KEY_SIZE = 16
NONCE_SIZE = 16
TAG_SIZE = 16

TRIALS = 10
OPERATIONS_PER_TRIAL = 20

# Binary megabytes, matching the usual 1024*1024 calculation.
MB = 1024 * 1024


# =====================================================
# 2. CHECK FILES AND LOAD DLL
# =====================================================

if not INPUT_DIR.exists():
    raise FileNotFoundError(f"Input folder not found: {INPUT_DIR}")

if not DLL_PATH.exists():
    raise FileNotFoundError(f"ASCON DLL not found: {DLL_PATH}")

dll = ctypes.CDLL(str(DLL_PATH))

BytePointer = POINTER(c_ubyte)

dll.ascon_encrypt.argtypes = [
    BytePointer,
    POINTER(c_ulonglong),
    BytePointer,
    c_ulonglong,
    BytePointer,
    BytePointer,
]
dll.ascon_encrypt.restype = c_int

dll.ascon_decrypt.argtypes = [
    BytePointer,
    POINTER(c_ulonglong),
    BytePointer,
    c_ulonglong,
    BytePointer,
    BytePointer,
]
dll.ascon_decrypt.restype = c_int


# =====================================================
# 3. LOAD OR CREATE ASCON KEY
# =====================================================

if KEY_PATH.exists():
    key = KEY_PATH.read_bytes()
    print("Existing ASCON key loaded.")
else:
    key = os.urandom(KEY_SIZE)
    KEY_PATH.write_bytes(key)
    print("New ASCON key generated.")

if len(key) != KEY_SIZE:
    raise ValueError("ASCON key must be exactly 16 bytes.")

key_buffer = (c_ubyte * KEY_SIZE).from_buffer_copy(key)


# =====================================================
# 4. HELPER FUNCTIONS
# =====================================================

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def encrypt_data(plaintext, nonce):
    """Encrypt plaintext using ASCON-AEAD128."""

    input_buffer = (
        c_ubyte * len(plaintext)
    ).from_buffer_copy(plaintext)

    nonce_buffer = (
        c_ubyte * NONCE_SIZE
    ).from_buffer_copy(nonce)

    output_buffer = (c_ubyte * (len(plaintext) + TAG_SIZE))()
    output_length = c_ulonglong()

    result = dll.ascon_encrypt(
        output_buffer,
        byref(output_length),
        input_buffer,
        c_ulonglong(len(plaintext)),
        nonce_buffer,
        key_buffer,
    )

    if result != 0:
        raise RuntimeError("ASCON encryption failed.")

    return bytes(output_buffer[:output_length.value])


def decrypt_data(ciphertext, nonce):
    """Decrypt and authenticate ASCON ciphertext."""

    if len(ciphertext) < TAG_SIZE:
        raise ValueError("Ciphertext is too short.")

    input_buffer = (
        c_ubyte * len(ciphertext)
    ).from_buffer_copy(ciphertext)

    nonce_buffer = (
        c_ubyte * NONCE_SIZE
    ).from_buffer_copy(nonce)

    output_buffer = (c_ubyte * (len(ciphertext) - TAG_SIZE))()
    output_length = c_ulonglong()

    result = dll.ascon_decrypt(
        output_buffer,
        byref(output_length),
        input_buffer,
        c_ulonglong(len(ciphertext)),
        nonce_buffer,
        key_buffer,
    )

    if result != 0:
        raise RuntimeError("ASCON decryption/authentication failed.")

    return bytes(output_buffer[:output_length.value])


def test_tampering(ciphertext, nonce):
    """Confirm that modifying the authentication tag is rejected."""

    modified = bytearray(ciphertext)
    modified[-1] ^= 0x01

    input_buffer = (
        c_ubyte * len(modified)
    ).from_buffer_copy(modified)

    nonce_buffer = (
        c_ubyte * NONCE_SIZE
    ).from_buffer_copy(nonce)

    output_buffer = (c_ubyte * (len(modified) - TAG_SIZE))()
    output_length = c_ulonglong()

    result = dll.ascon_decrypt(
        output_buffer,
        byref(output_length),
        input_buffer,
        c_ulonglong(len(modified)),
        nonce_buffer,
        key_buffer,
    )

    return result != 0


def write_csv(path, rows):
    if not rows:
        return

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)


# =====================================================
# 5. FIND DATASET IMAGES
# =====================================================

image_files = sorted(
    [
        path
        for path in INPUT_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() == ".tiff"
    ]
)

if not image_files:
    raise RuntimeError("No TIFF images found in the misc folder.")

print("\nASCON-AEAD128 IMPROVED EXPERIMENT")
print("--------------------------------")
print(f"Images: {len(image_files)}")
print(f"Trials per image: {TRIALS}")
print(f"Operations per trial: {OPERATIONS_PER_TRIAL}")
print(f"Total operations per image: {TRIALS * OPERATIONS_PER_TRIAL}")


# =====================================================
# 6. PREPARE OUTPUT FOLDERS
# =====================================================

ENCRYPTED_DIR.mkdir(exist_ok=True)
DECRYPTED_DIR.mkdir(exist_ok=True)

trial_rows = []
summary_rows = []

total_verified = 0
total_operations = 0


# =====================================================
# 7. RUN EXPERIMENT
# =====================================================

for image_number, image_path in enumerate(image_files, start=1):

    print(
        f"\n[{image_number}/{len(image_files)}] "
        f"Processing: {image_path.name}"
    )

    plaintext = image_path.read_bytes()

    original_size = len(plaintext)
    original_hash = sha256(plaintext)

    encryption_times = []
    decryption_times = []

    encryption_throughputs = []
    decryption_throughputs = []

    verified_trials = 0

    last_encrypted_file = None
    last_decrypted_file = None

    for trial in range(1, TRIALS + 1):

        encrypted_records = []

        # ---------------------------------------------
        # ENCRYPTION BENCHMARK
        # ---------------------------------------------

        start = time.perf_counter()

        for operation in range(OPERATIONS_PER_TRIAL):

            # Every encryption gets a fresh nonce.
            nonce = os.urandom(NONCE_SIZE)

            ciphertext = encrypt_data(plaintext, nonce)

            encrypted_records.append((nonce, ciphertext))

        encryption_batch_time = time.perf_counter() - start

        average_encryption_time = (
            encryption_batch_time / OPERATIONS_PER_TRIAL
        )

        encryption_throughput = (
            original_size * OPERATIONS_PER_TRIAL
        ) / encryption_batch_time / MB

        # ---------------------------------------------
        # DECRYPTION BENCHMARK
        # ---------------------------------------------

        start = time.perf_counter()

        recovered_records = []

        for nonce, ciphertext in encrypted_records:

            recovered = decrypt_data(ciphertext, nonce)
            recovered_records.append(recovered)

        decryption_batch_time = time.perf_counter() - start

        average_decryption_time = (
            decryption_batch_time / OPERATIONS_PER_TRIAL
        )

        decryption_throughput = (
            original_size * OPERATIONS_PER_TRIAL
        ) / decryption_batch_time / MB

        # ---------------------------------------------
        # VERIFY RESULTS
        # ---------------------------------------------

        verified = all(
            recovered == plaintext
            for recovered in recovered_records
        )

        if not verified:
            raise RuntimeError(
                f"Verification failed: {image_path.name}, "
                f"trial {trial}"
            )

        verified_trials += 1
        total_verified += OPERATIONS_PER_TRIAL

        encryption_times.append(average_encryption_time)
        decryption_times.append(average_decryption_time)

        encryption_throughputs.append(encryption_throughput)
        decryption_throughputs.append(decryption_throughput)

        total_operations += OPERATIONS_PER_TRIAL

        # Keep the final trial's encrypted and decrypted data.
        last_encrypted_file = (
            encrypted_records[-1][0] +
            encrypted_records[-1][1]
        )

        last_decrypted_file = recovered_records[-1]

        # ---------------------------------------------
        # SAVE INDIVIDUAL TRIAL
        # ---------------------------------------------

        encrypted_size = (
            original_size + NONCE_SIZE + TAG_SIZE
        )

        trial_rows.append({
            "algorithm": ALGORITHM,
            "filename": str(
                image_path.relative_to(INPUT_DIR)
            ).replace("/", "\\"),
            "trial": trial,
            "operations_per_trial": OPERATIONS_PER_TRIAL,
            "original_size_bytes": original_size,
            "encrypted_size_bytes": encrypted_size,
            "encryption_batch_time_seconds": encryption_batch_time,
            "decryption_batch_time_seconds": decryption_batch_time,
            "average_encryption_time_seconds": average_encryption_time,
            "average_decryption_time_seconds": average_decryption_time,
            "encryption_throughput_MB_s": encryption_throughput,
            "decryption_throughput_MB_s": decryption_throughput,
            "verified": verified,
            "original_sha256": original_hash,
        })

    # =================================================
    # 8. TAMPERING TEST
    # =================================================

    # Use the final trial's nonce and ciphertext.
    tampering_rejected = test_tampering(
        encrypted_records[-1][1],
        encrypted_records[-1][0]
    )

    if not tampering_rejected:
        raise RuntimeError(
            f"Tampering test failed: {image_path.name}"
        )

    # =================================================
    # 9. SAVE FINAL ENCRYPTED/DECRYPTED FILES
    # =================================================

    relative_path = image_path.relative_to(INPUT_DIR)

    encrypted_path = (
        ENCRYPTED_DIR / (str(relative_path) + ".ascon")
    )
    decrypted_path = DECRYPTED_DIR / relative_path

    encrypted_path.parent.mkdir(parents=True, exist_ok=True)
    decrypted_path.parent.mkdir(parents=True, exist_ok=True)

    encrypted_path.write_bytes(last_encrypted_file)
    decrypted_path.write_bytes(last_decrypted_file)

    # =================================================
    # 10. CALCULATE SUMMARY STATISTICS
    # =================================================

    summary_rows.append({
        "algorithm": ALGORITHM,
        "filename": str(relative_path).replace("/", "\\"),
        "original_size_bytes": original_size,
        "encrypted_size_bytes": encrypted_size,
        "encryption_overhead_bytes": encrypted_size - original_size,
        "trials": TRIALS,
        "operations_per_trial": OPERATIONS_PER_TRIAL,
        "total_operations": TRIALS * OPERATIONS_PER_TRIAL,
        "mean_encryption_time_seconds": statistics.mean(encryption_times),
        "median_encryption_time_seconds": statistics.median(encryption_times),
        "encryption_time_std_dev_seconds": statistics.stdev(encryption_times),
        "mean_decryption_time_seconds": statistics.mean(decryption_times),
        "median_decryption_time_seconds": statistics.median(decryption_times),
        "decryption_time_std_dev_seconds": statistics.stdev(decryption_times),
        "encryption_throughput_MB_s": statistics.mean(encryption_throughputs),
        "decryption_throughput_MB_s": statistics.mean(decryption_throughputs),
        "verified_trials": verified_trials,
        "verification_success": verified_trials == TRIALS,
        "tampering_rejected": tampering_rejected,
        "original_sha256": original_hash,
    })

    print(
        f"  Encryption: {statistics.mean(encryption_times):.8f} sec"
    )
    print(
        f"  Decryption: {statistics.mean(decryption_times):.8f} sec"
    )
    print(f"  Verification: {verified_trials}/{TRIALS}")
    print(f"  Tampering rejected: {tampering_rejected}")


# =====================================================
# 11. SAVE CSV FILES
# =====================================================

write_csv(TRIAL_CSV, trial_rows)
write_csv(SUMMARY_CSV, summary_rows)


# =====================================================
# 12. FINAL REPORT
# =====================================================

print("\n========================================")
print("ASCON IMPROVED EXPERIMENT COMPLETED")
print("========================================")

print(f"Images processed: {len(image_files)}")
print(f"Trials per image: {TRIALS}")
print(f"Operations per trial: {OPERATIONS_PER_TRIAL}")
print(f"Total encryption operations: {total_operations}")
print(f"Total decryption operations: {total_operations}")
print(f"Verified encryption/decryption pairs: {total_verified}")

print(
    f"Verification rate: "
    f"{total_verified / total_operations * 100:.2f}%"
)

print("\nGenerated files:")
print(TRIAL_CSV.name)
print(SUMMARY_CSV.name)

print("\nOriginal ASCON results were not modified.")
