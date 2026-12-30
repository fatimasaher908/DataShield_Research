
from pathlib import Path
import ctypes
import csv
import hashlib
import os
import time


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "misc"
ENCRYPTED_DIR = BASE_DIR / "encrypted_ascon"
DECRYPTED_DIR = BASE_DIR / "decrypted_ascon"

KEY_FILE = BASE_DIR / "ascon_key.bin"
DLL_FILE = BASE_DIR / "ascon.dll"
RESULTS_FILE = BASE_DIR / "ascon_results.csv"


# --------------------------------------------------
# 2. LOAD ASCON DLL
# --------------------------------------------------

if not DLL_FILE.exists():
    raise FileNotFoundError(f"ASCON DLL not found: {DLL_FILE}")

dll = ctypes.CDLL(str(DLL_FILE))

BYTE_PTR = ctypes.POINTER(ctypes.c_ubyte)
ULL_PTR = ctypes.POINTER(ctypes.c_ulonglong)

# Define encryption function
dll.ascon_encrypt.argtypes = [
    BYTE_PTR,
    ULL_PTR,
    BYTE_PTR,
    ctypes.c_ulonglong,
    BYTE_PTR,
    BYTE_PTR
]
dll.ascon_encrypt.restype = ctypes.c_int

# Define decryption function
dll.ascon_decrypt.argtypes = [
    BYTE_PTR,
    ULL_PTR,
    BYTE_PTR,
    ctypes.c_ulonglong,
    BYTE_PTR,
    BYTE_PTR
]
dll.ascon_decrypt.restype = ctypes.c_int

print("ASCON-AEAD128 DLL loaded successfully.")


# --------------------------------------------------
# 3. CREATE REQUIRED FOLDERS
# --------------------------------------------------

ENCRYPTED_DIR.mkdir(parents=True, exist_ok=True)
DECRYPTED_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 4. GENERATE OR LOAD ASCON KEY
# --------------------------------------------------

if KEY_FILE.exists():

    key_data = KEY_FILE.read_bytes()

    if len(key_data) != 16:
        raise ValueError(
            "ASCON key must contain exactly 16 bytes."
        )

else:

    key_data = os.urandom(16)
    KEY_FILE.write_bytes(key_data)

key = (ctypes.c_ubyte * 16).from_buffer_copy(key_data)

print("ASCON-AEAD128 initialized.")


# --------------------------------------------------
# 5. HELPER FUNCTIONS
# --------------------------------------------------

def make_buffer(data):
    return (
        ctypes.c_ubyte * len(data)
    ).from_buffer_copy(data)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------
# 6. ENCRYPT AND DECRYPT DATASET IMAGES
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
        relative_path.name + ".ascon"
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

    # ASCON-AEAD128 uses a 16-byte nonce.
    # Generate a fresh nonce for every encryption.
    nonce_data = os.urandom(16)
    nonce = make_buffer(nonce_data)

    input_buffer = make_buffer(original_data)

    # ASCON adds a 16-byte authentication tag.
    encrypted_output = (
        ctypes.c_ubyte * (len(original_data) + 16)
    )()

    encrypted_length = ctypes.c_ulonglong(0)

    start = time.perf_counter()

    enc_result = dll.ascon_encrypt(
        encrypted_output,
        ctypes.byref(encrypted_length),
        input_buffer,
        len(original_data),
        nonce,
        key
    )

    encryption_time = time.perf_counter() - start

    if enc_result != 0:
        raise RuntimeError(
            f"ASCON encryption failed: {relative_path}"
        )

    ciphertext = bytes(
        encrypted_output[:encrypted_length.value]
    )

    # Save nonce + ciphertext + authentication tag.
    encrypted_data = nonce_data + ciphertext

    encrypted_path.write_bytes(encrypted_data)

    # ----------------------------------------------
    # DECRYPTION
    # ----------------------------------------------

    saved_encrypted_data = encrypted_path.read_bytes()

    if len(saved_encrypted_data) < 32:
        raise ValueError(
            f"Invalid ASCON encrypted file: {encrypted_path}"
        )

    saved_nonce_data = saved_encrypted_data[:16]
    saved_ciphertext = saved_encrypted_data[16:]

    saved_nonce = make_buffer(saved_nonce_data)
    cipher_buffer = make_buffer(saved_ciphertext)

    # Ciphertext length minus 16-byte tag = plaintext length.
    expected_plaintext_length = len(saved_ciphertext) - 16

    decrypted_output = (
        ctypes.c_ubyte * expected_plaintext_length
    )()

    decrypted_length = ctypes.c_ulonglong(0)

    start = time.perf_counter()

    dec_result = dll.ascon_decrypt(
        decrypted_output,
        ctypes.byref(decrypted_length),
        cipher_buffer,
        len(saved_ciphertext),
        saved_nonce,
        key
    )

    decryption_time = time.perf_counter() - start

    if dec_result != 0:
        raise RuntimeError(
            f"ASCON decryption/authentication failed: {relative_path}"
        )

    recovered_data = bytes(
        decrypted_output[:decrypted_length.value]
    )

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

    if not verified:
        raise RuntimeError(
            f"Verification failed: {relative_path}"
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
# 7. SAVE RESULTS TO CSV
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
# 8. DISPLAY SUMMARY
# --------------------------------------------------

passed = sum(row["verified"] for row in results)

print("\n========== ASCON EXPERIMENT SUMMARY ==========")

print(f"Files processed: {len(results)}")
print(f"Successfully verified: {passed}")
print(f"Failed verification: {len(results) - passed}")

print(f"CSV results: {RESULTS_FILE}")

if passed != len(results):
    raise RuntimeError(
        "Some files failed ASCON verification."
    )

print("All files passed ASCON round-trip verification.")
