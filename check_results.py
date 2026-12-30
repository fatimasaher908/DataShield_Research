
import pandas as pd

trial = pd.read_csv("aes_trial_results_improved.csv")
summary = pd.read_csv("aes_summary_results_improved.csv")

print("=" * 60)
print("DATASHIELD RESEARCH - AES-256-GCM RESULTS")
print("=" * 60)

# 1. Dataset information
print("\nDATASET INFORMATION")
print("Total trial rows:", len(trial))
print("Unique images:", trial["filename"].nunique())

print("\nTRIALS PER IMAGE")
print(trial.groupby("filename")["trial"].count().value_counts())

# 2. Verification
print("\nVERIFICATION RESULTS")
print(trial["verified"].value_counts(dropna=False))

# 3. Trial-level statistics
columns = [
    "average_encryption_time_seconds",
    "average_decryption_time_seconds",
    "encryption_throughput_MB_s",
    "decryption_throughput_MB_s"
]

print("\nTRIAL-LEVEL STATISTICS")

for col in columns:
    print(f"\n{col}")
    print("Mean:", trial[col].mean())
    print("Median:", trial[col].median())
    print("Std Dev:", trial[col].std())

# 4. Image-level statistics
summary_columns = [
    "mean_encryption_time_seconds",
    "mean_decryption_time_seconds",
    "encryption_throughput_MB_s",
    "decryption_throughput_MB_s"
]

print("\nIMAGE-LEVEL STATISTICS")

for col in summary_columns:
    print(f"\n{col}")
    print("Mean:", summary[col].mean())
    print("Median:", summary[col].median())
    print("Std Dev:", summary[col].std())

# 5. Security verification
print("\nSUMMARY SECURITY RESULTS")
print("Verified trials:", summary["verified_trials"].sum())
print("All image verifications:",
      summary["verification_success"].all())
print("All tampering rejected:",
      summary["tampering_rejected"].all())

print("\nSUMMARY PREVIEW")
print(summary.head().to_string(index=False))

# 6. WEIGHTED OVERALL THROUGHPUT

print("\n" + "=" * 60)
print("WEIGHTED OVERALL THROUGHPUT")
print("=" * 60)

# Total bytes processed across all trial batches
total_bytes = (
    trial["original_size_bytes"] *
    trial["operations_per_trial"]
).sum()

# Convert bytes to MB (decimal MB)
total_MB = total_bytes / 1_000_000

# Total processing time across all batches
total_encryption_time = trial[
    "encryption_batch_time_seconds"
].sum()

total_decryption_time = trial[
    "decryption_batch_time_seconds"
].sum()

# Calculate overall throughput
overall_encryption = total_MB / total_encryption_time
overall_decryption = total_MB / total_decryption_time

print("Total data processed (MB):", total_MB)

print("Total encryption time:",
      total_encryption_time, "seconds")

print("Total decryption time:",
      total_decryption_time, "seconds")

print("Overall encryption throughput:",
      overall_encryption, "MB/s")

print("Overall decryption throughput:",
      overall_decryption, "MB/s")
