
from pathlib import Path
import csv
import hashlib
import os
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

# Change "misc" if your folder has a different name.
INPUT_DIR = BASE_DIR / "misc"
ENCRYPTED_DIR = BASE_DIR / "encrypted"
DECRYPTED_DIR = BASE_DIR / "decrypted"

KEY_FILE = BASE_DIR / "aes_key.bin"
RESULTS_FILE = BASE_DIR / "aes_results.csv"


# --------------------------------------------------
# 2. CREATE REQUIRED FOLDERS
# --------------------------------------------------

ENCRYPTED_DIR.mkdir(parents=True, exist_ok=True)
DECRYPTED_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 3. GENERATE OR LOAD THE AES KEY
# --------------------------------------------------

if KEY_FILE.exists():
    key = KEY_FILE.read_bytes()

    if len(key) != 32:
        raise ValueError("AES key must contain exactly 32 bytes.")
else:
    key = AESGCM.generate_key(bit_length=256)
    KEY_FILE.write_bytes(key)

aes = AESGCM(key)

print("AES-256-GCM initialized.")


# --------------------------------------------------
# 4. HELPER FUNCTION: SHA-256 CHECKSUM
# --------------------------------------------------

def sha256(data):
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------
# 5. ENCRYPT AND DECRYPT DATASET IMAGES
# --------------------------------------------------

if not INPUT_DIR.is_dir():
    raise FileNotFoundError(
        f"Dataset folder not found: {INPUT_DIR}"
    )

files = sorted(
    path for path in INPUT_DIR.rglob("*")
    if path.is_file()
)

if not files:
    raise FileNotFoundError(
        "No files found in the dataset folder."
    )

results = []

for image_path in files:

    relative_path = image_path.relative_to(INPUT_DIR)

    encrypted_path = (
        ENCRYPTED_DIR / relative_path
    ).with_name(
        relative_path.name + ".aes"
    )

    decrypted_path = DECRYPTED_DIR / relative_path

    encrypted_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    decrypted_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    original_data = image_path.read_bytes()

    # ----------------------------------------------
    # ENCRYPTION
    # ----------------------------------------------

    # AES-GCM requires a unique nonce for each
    # encryption under the same key.
    nonce = os.urandom(12)

    start = time.perf_counter()

    ciphertext = aes.encrypt(
        nonce,
        original_data,
        None
    )

    encryption_time = time.perf_counter() - start

    # File format: 12-byte nonce + ciphertext + tag.
    encrypted_data = nonce + ciphertext

    encrypted_path.write_bytes(encrypted_data)

    # ----------------------------------------------
    # DECRYPTION
    # ----------------------------------------------

    saved_encrypted_data = encrypted_path.read_bytes()

    saved_nonce = saved_encrypted_data[:12]
    saved_ciphertext = saved_encrypted_data[12:]

    start = time.perf_counter()

    recovered_data = aes.decrypt(
        saved_nonce,
        saved_ciphertext,
        None
    )

    decryption_time = time.perf_counter() - start

    decrypted_path.write_bytes(recovered_data)

    # ----------------------------------------------
    # VALIDATE RECOVERED DATA
    # ----------------------------------------------

    original_hash = sha256(original_data)
    recovered_hash = sha256(recovered_data)

    verified = (
        original_data == recovered_data
        and original_hash == recovered_hash
    )

    file_size = len(original_data)
    encrypted_size = len(encrypted_data)

    encryption_throughput = (
        file_size / encryption_time / (1024 * 1024)
        if encryption_time > 0 else 0
    )

    decryption_throughput = (
        file_size / decryption_time / (1024 * 1024)
        if decryption_time > 0 else 0
    )

    results.append({
        "filename": str(relative_path),
        "original_size_bytes": file_size,
        "encrypted_size_bytes": encrypted_size,
        "encryption_time_seconds": encryption_time,
        "decryption_time_seconds": decryption_time,
        "encryption_throughput_MB_s": encryption_throughput,
        "decryption_throughput_MB_s": decryption_throughput,
        "original_sha256": original_hash,
        "recovered_sha256": recovered_hash,
        "verified": verified,
    })

    print(
        f"{relative_path.name}: "
        f"encrypted and decrypted | "
        f"verified={verified}"
    )


# --------------------------------------------------
# 6. SAVE RESULTS TO CSV
# --------------------------------------------------

fieldnames = list(results[0].keys())

with RESULTS_FILE.open(
    "w", newline="", encoding="utf-8"
) as csv_file:

    writer = csv.DictWriter(
        csv_file, fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


# --------------------------------------------------
# 7. DISPLAY SUMMARY
# --------------------------------------------------

passed = sum(row["verified"] for row in results)

print("\n========== AES EXPERIMENT SUMMARY ==========")
print(f"Files processed: {len(results)}")
print(f"Successfully verified: {passed}")
print(f"Failed verification: {len(results) - passed}")
print(f"CSV results: {RESULTS_FILE}")

if passed != len(results):
    raise RuntimeError(
        "Some files failed verification."
    )

print("All files passed AES round-trip verification.")
