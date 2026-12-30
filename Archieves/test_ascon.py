
from pathlib import Path
import ctypes
import os
import time

# 1. Load ASCON DLL
dll = ctypes.CDLL("./ascon.dll")

# 2. Define C function parameters
BYTE_PTR = ctypes.POINTER(ctypes.c_ubyte)
ULL_PTR = ctypes.POINTER(ctypes.c_ulonglong)

dll.ascon_encrypt.argtypes = [
    BYTE_PTR, ULL_PTR, BYTE_PTR,
    ctypes.c_ulonglong, BYTE_PTR, BYTE_PTR
]
dll.ascon_encrypt.restype = ctypes.c_int

dll.ascon_decrypt.argtypes = [
    BYTE_PTR, ULL_PTR, BYTE_PTR,
    ctypes.c_ulonglong, BYTE_PTR, BYTE_PTR
]
dll.ascon_decrypt.restype = ctypes.c_int


def buffer(data):
    return (ctypes.c_ubyte * len(data)).from_buffer_copy(data)


# 3. Read test image
image_path = Path("misc/misc/4.1.01.tiff")
original = image_path.read_bytes()

print("Original size:", len(original), "bytes")

# 4. Generate ASCON key and nonce
key = buffer(os.urandom(16))
nonce = buffer(os.urandom(16))

# 5. Encrypt
input_data = buffer(original)
encrypted = (ctypes.c_ubyte * (len(original) + 16))()
encrypted_length = ctypes.c_ulonglong(0)

start = time.perf_counter()

enc_result = dll.ascon_encrypt(
    encrypted,
    ctypes.byref(encrypted_length),
    input_data,
    len(original),
    nonce,
    key
)

encryption_time = time.perf_counter() - start

if enc_result != 0:
    raise RuntimeError("ASCON encryption failed")

ciphertext = bytes(encrypted[:encrypted_length.value])

print("\nEncryption successful")
print("Encrypted size:", len(ciphertext), "bytes")
print("Encryption time:", encryption_time, "seconds")

# 6. Decrypt
cipher_input = buffer(ciphertext)
decrypted = (ctypes.c_ubyte * len(original))()
decrypted_length = ctypes.c_ulonglong(0)

start = time.perf_counter()

dec_result = dll.ascon_decrypt(
    decrypted,
    ctypes.byref(decrypted_length),
    cipher_input,
    len(ciphertext),
    nonce,
    key
)

decryption_time = time.perf_counter() - start

if dec_result != 0:
    raise RuntimeError("ASCON decryption/authentication failed")

recovered = bytes(decrypted[:decrypted_length.value])

print("\nDecryption successful")
print("Decrypted size:", len(recovered), "bytes")
print("Decryption time:", decryption_time, "seconds")

# 7. Verify original and decrypted files
if recovered == original:
    print("\nPASS: Original and decrypted files match!")
else:
    raise RuntimeError("Verification failed!")

# 8. Test authentication by modifying ciphertext
tampered = bytearray(ciphertext)
tampered[0] ^= 1

tampered_input = buffer(bytes(tampered))
tampered_output = (ctypes.c_ubyte * len(original))()
tampered_length = ctypes.c_ulonglong(0)

tamper_result = dll.ascon_decrypt(
    tampered_output,
    ctypes.byref(tampered_length),
    tampered_input,
    len(tampered),
    nonce,
    key
)

if tamper_result != 0:
    print("PASS: Tampered ciphertext rejected!")
else:
    raise RuntimeError("Authentication test failed!")

# 9. Save test results
output_dir = Path("ascon_test_output")
output_dir.mkdir(exist_ok=True)

(output_dir / "encrypted.ascon").write_bytes(ciphertext)
(output_dir / "decrypted.tiff").write_bytes(recovered)

print("\nAll ASCON tests passed!")
