# DataShield Research – Comparative Analysis of Image Encryption Algorithms

## Overview

DataShield Research is a research-based project that evaluates and compares the performance of different image encryption algorithms. The project focuses on analysing encryption speed, decryption speed, throughput, data overhead, and verification of decrypted images.

The research compares three authenticated encryption algorithms and one lightweight image encryption approach to understand their performance characteristics when applied to image data.

A web-based dashboard is also developed to present the experimental results through interactive charts, tables, and performance comparisons.

## Objectives

The main objectives of this research are:

- To implement and evaluate different image encryption algorithms.
- To compare encryption and decryption execution times.
- To measure encryption and decryption throughput.
- To analyse the additional storage overhead introduced by encryption.
- To verify the correctness of decrypted data.
- To evaluate the performance of authenticated and lightweight encryption approaches.
- To provide a visual representation of experimental results through a web dashboard.

## Encryption Algorithms

Four encryption approaches are evaluated in this research.

### 1. AES-256-GCM

AES (Advanced Encryption Standard) is a symmetric-key block cipher.

AES-256-GCM uses a 256-bit encryption key and Galois/Counter Mode (GCM), which provides both confidentiality and authentication.

**Features:**
- 256-bit encryption key.
- Authenticated encryption.
- Provides confidentiality and integrity verification.
- Suitable for protecting sensitive data.

### 2. ChaCha20-Poly1305

ChaCha20-Poly1305 is an authenticated encryption scheme that combines the ChaCha20 stream cipher with the Poly1305 authentication mechanism.

ChaCha20 encrypts the data, while Poly1305 generates an authentication tag to verify its integrity.

**Features:**
- 256-bit encryption key.
- Stream cipher-based encryption.
- Authenticated encryption.
- Efficient software implementation.

### 3. ASCON-AEAD128

ASCON-AEAD128 is a lightweight authenticated encryption algorithm designed for resource-constrained environments.

In this project, ASCON was integrated into Python using the built-in `ctypes` module to communicate with a compiled C Dynamic Link Library (DLL).

**Implementation details:**
- Algorithm: ASCON-AEAD128.
- Key size: 128 bits.
- Nonce size: 128 bits.
- Authentication tag size: 128 bits.
- Integration: Python `ctypes` and `ascon.dll`.

**Features:**
- Lightweight authenticated encryption.
- Provides confidentiality and integrity.
- Designed for constrained devices and environments.

### 4. Lightweight Image Encryption

A separate lightweight image encryption approach was implemented and evaluated using decoded image pixel arrays.

Unlike the other three approaches, which process raw TIFF file bytes, this approach operates on decoded image data.

Its results are analysed separately because the input representation and processing workload differ from those of the authenticated encryption algorithms.

**Note:** This approach does not provide authenticated encryption or cryptographic tamper detection. Its reconstruction verification checks whether the original image can be correctly reconstructed.

## Dataset

The research uses an image dataset containing 39 TIFF images.

**Dataset characteristics:**
- Number of images: 39.
- Image format: TIFF.
- Image dimensions: 256 × 256 pixels.
- Image channels: 3.
- Data type: uint8.

The same image dataset is used to evaluate the different encryption approaches.

## Research Methodology

The experiments follow a systematic benchmarking approach.

1. Load the images from the dataset.
2. Prepare the image data according to the requirements of each algorithm.
3. Perform encryption and decryption operations.
4. Record execution times.
5. Calculate encryption and decryption throughput.
6. Measure encryption overhead.
7. Verify the decrypted or reconstructed image data.
8. Store experimental measurements in CSV files.
9. Analyse and compare the results.

### Experimental Configuration

- Dataset images: 39.
- Repeated trials per image: 10.
- AES, ChaCha20 and ASCON: 20 batch operations per trial.
- Lightweight image encryption: 1 operation per trial.
- Total trial records per algorithm: 390.

### Performance Metrics

| Metric | Description |
|---|---|
| Encryption Time | Time required to encrypt the input data. |
| Decryption Time | Time required to decrypt the encrypted data. |
| Encryption Throughput | Amount of data encrypted per second. |
| Decryption Throughput | Amount of data decrypted per second. |
| Encryption Overhead | Additional bytes introduced by the encryption representation. |
| Verification Rate | Percentage of measurements that passed the implemented verification check. |

**Important benchmarking consideration:** AES-256-GCM, ChaCha20-Poly1305 and ASCON-AEAD128 process raw TIFF file bytes, whereas the lightweight approach processes decoded pixel arrays. Therefore, their measurements should not be interpreted as a completely equal, direct performance comparison.

## Project Structure

The project is organised into research implementation, experimental results, and dashboard components.

```text
DataShield-Research/
│
├── misc/
│   └── Dataset images (.tiff)
│
├── dashboard/
│   ├── backend/
│   │   ├── main.py
│   │   └── reports.py
│   │
│   └── frontend/
│       ├── src/
│       ├── public/
│       ├── package.json
│       └── index.html
│
├── aes_summary_results_improved.csv
├── chacha_summary_results_improved.csv
├── ascon_summary_results_improved.csv
├── lightweight_summary_results_improved.csv
│
├── aes_trial_results_improved.csv
├── chacha_trial_results_improved.csv
├── ascon_trial_results_improved.csv
├── lightweight_trial_results_improved.csv
│
├── algorithm_comparison.csv
├── algorithm_per_image.csv
│
└── README.md
```

*The structure above highlights the main project components and result files.*

## Technologies and Libraries

### Research Implementation

- Python – Main programming language for research implementation and benchmarking.
- Cryptography – AES-GCM and ChaCha20-Poly1305 implementations.
- ctypes – Integration of the compiled ASCON C DLL with Python.
- OpenCV – Image loading and image processing.
- NumPy – Numerical and image-array operations.
- CSV – Storage of experimental measurements.

### Dashboard Backend

- Python
- FastAPI
- Uvicorn
- CSV module

### Dashboard Frontend

- React.js
- Vite
- JavaScript
- CSS
- Recharts
- Lucide React

## Running the Research Dashboard

The dashboard consists of a FastAPI backend and a React frontend.

### 1. Start the Backend

Open PowerShell in the main project directory:

```powershell
cd "C:\Users\fatim\OneDrive\Desktop\Programming\DataShield-Research"
```

Start the FastAPI server:

```powershell
uvicorn main:app --reload --app-dir .\dashboard\backend
```

The backend will run at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

Dashboard API:

```text
http://127.0.0.1:8000/api/dashboard
```

### 2. Start the Frontend

Open a second PowerShell terminal:

```powershell
cd "C:\Users\fatim\OneDrive\Desktop\Programming\DataShield-Research\dashboard\frontend"
```

Install dependencies if they have not already been installed:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

Open the local URL displayed by Vite in the terminal. It will usually be:

```text
http://localhost:5173/
```

If Vite selects another port because the default port is already occupied, use the URL displayed in the terminal.

## Dashboard Features

The research dashboard provides different sections for analysing experimental results.

- **Overview:** Displays the main research performance indicators.
- **Algorithm Comparison:** Compares the encryption algorithms using experimental measurements.
- **Performance Analysis:** Presents encryption and decryption timing and throughput.
- **Dataset Analysis:** Provides information about the image dataset.
- **Security Verification:** Displays verification results and security-related measurements.
- **Methodology:** Explains the research methodology and experimental configuration.
- **Reports:** Provides access to research report generation and downloads.

## Research Considerations

- All algorithms are evaluated using the same underlying collection of 39 TIFF images.
- Ten trials are conducted per image.
- AES, ChaCha20 and ASCON use raw TIFF file bytes.
- Lightweight image encryption uses decoded pixel arrays.
- Authenticated encryption algorithms provide integrity verification through authentication.
- Image reconstruction verification in the lightweight approach should not be interpreted as cryptographic authentication.
- Performance results depend on the implementation, execution environment, and data representation.

## Conclusion

DataShield Research provides an experimental comparison of AES-256-GCM, ChaCha20-Poly1305, ASCON-AEAD128, and a lightweight image encryption approach.

By measuring execution time, throughput, encryption overhead, and verification results, the research provides insight into the performance and security characteristics of different image encryption techniques.

The accompanying interactive dashboard makes the experimental findings easier to explore, interpret, and present.

---

**Project:** DataShield Research  
**Domain:** Cybersecurity and Cryptography  
**Focus:** Image Encryption and Performance Evaluation