
from pathlib import Path
import csv

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from reports import router as reports_router

# ==========================================
# 1. PROJECT PATHS
# ==========================================

# main.py is inside dashboard/backend.
# parents[2] points to DataShield-Research.
PROJECT_DIR = Path(__file__).resolve().parents[2]

SUMMARY_FILE = PROJECT_DIR / "algorithm_comparison.csv"
PER_IMAGE_FILE = PROJECT_DIR / "algorithm_per_image.csv"
DATASET_DIR = PROJECT_DIR / "misc"

TRIAL_FILES = {
    "AES-256-GCM": PROJECT_DIR / "aes_trial_results_improved.csv",
    "ChaCha20-Poly1305": PROJECT_DIR / "chacha_trial_results_improved.csv",
    "ASCON-AEAD128": PROJECT_DIR / "ascon_trial_results_improved.csv",
    "Lightweight-Image-Encryption": PROJECT_DIR / "lightweight_trial_results_improved.csv",
}
# Individual image-level summary CSV files
IMAGE_LEVEL_FILES = {
    "AES-256-GCM": PROJECT_DIR / "aes_summary_results_improved.csv",
    "ChaCha20-Poly1305": PROJECT_DIR / "chacha_summary_results_improved.csv",
    "ASCON-AEAD128": PROJECT_DIR / "ascon_summary_results_improved.csv",
    "Lightweight-Image-Encryption": PROJECT_DIR / "lightweight_summary_results_improved.csv",
}


# ==========================================
# 2. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="DataShield Research API",
    description="API for the DataShield image encryption research dashboard",
    version="1.0.0"
)

# Register PDF report download endpoints
app.include_router(reports_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 3. CSV READING FUNCTIONS
# ==========================================

def convert_value(value):
    """Convert CSV strings into appropriate Python values."""

    if value == "":
        return None

    if value.lower() == "true":
        return True

    if value.lower() == "false":
        return False

    try:
        if "." not in value and "e" not in value.lower():
            return int(value)
        return float(value)
    except ValueError:
        return value


def read_csv_file(file_path):
    """Read a CSV file without modifying it."""

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"CSV file not found: {file_path.name}"
        )

    try:
        with file_path.open(
            mode="r",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            return [
                {
                    key: convert_value(value)
                    for key, value in row.items()
                }
                for row in reader
            ]

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read {file_path.name}: {str(error)}"
        )

# ==========================================
# IMAGE-LEVEL DATA
# ==========================================

def get_image_level_rows():
    """Combine per-image measurements from all four algorithms."""

    all_rows = []

    for algorithm_name, file_path in IMAGE_LEVEL_FILES.items():
        rows = read_csv_file(file_path)

        for row in rows:
            filename = str(row.get("filename", "")).replace("\\", "/")

            row["filename"] = Path(filename).name
            row["algorithm"] = algorithm_name

            if algorithm_name == "Lightweight-Image-Encryption":
                row["benchmark_group"] = "Decoded image pixel arrays"
                row["data_representation"] = "Decoded pixel arrays"
                row["verification_interpretation"] = (
                    "Image reconstruction correctness; not tamper detection"
                )
                row["authentication_supported"] = False
            else:
                row["benchmark_group"] = "Raw TIFF file bytes"
                row["data_representation"] = "Raw TIFF file bytes"
                row["verification_interpretation"] = (
                    "Decryption correctness verification"
                )
                row["authentication_supported"] = True

            all_rows.append(row)

    return all_rows
# ==========================================
# 4. API ENDPOINTS
# ==========================================

@app.get("/")
def home():
    return {
        "message": "DataShield Research API is running",
        "documentation": "/docs"
    }


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "project_directory": str(PROJECT_DIR),
        "summary_file_exists": SUMMARY_FILE.exists(),
        "per_image_file_exists": PER_IMAGE_FILE.exists(),
        "trial_files": {
            algorithm: path.exists()
            for algorithm, path in TRIAL_FILES.items()
        }
    }


@app.get("/api/summary")
def get_summary():
    """Overall comparison of the three algorithms."""

    return read_csv_file(SUMMARY_FILE)


@app.get("/api/per-image")
def get_per_image():
    """Average performance measurements for every image."""

    return read_csv_file(PER_IMAGE_FILE)

@app.get("/api/image-level")
def get_image_level():
    """Individual image measurements for all four algorithms."""

    return get_image_level_rows()


@app.get("/api/trials")
def get_trials(algorithm: str = None):
    """Trial-level measurements from the improved CSV files."""

    all_trials = []

    for algorithm_name, file_path in TRIAL_FILES.items():

        if algorithm and algorithm != algorithm_name:
            continue

        rows = read_csv_file(file_path)
        all_trials.extend(rows)

    return all_trials


@app.get("/api/dataset")
def get_dataset():
    """Unique dataset images and their original file sizes."""

    rows = read_csv_file(PER_IMAGE_FILE)

    unique_images = {}

    for row in rows:
        filename = row["filename"]

        if filename not in unique_images:
            unique_images[filename] = {
                "filename": filename,
                "original_size_bytes": row["original_size_bytes"],
            }

    return {
        "total_images": len(unique_images),
        "images": list(unique_images.values())
    }



@app.get("/api/dataset/download/{filename}")
def download_dataset_image(filename: str):
    """Download an original TIFF image from the research dataset."""

    # Normalize Windows and URL-style path separators.
    safe_filename = Path(
        filename.replace("\\", "/")
    ).name

    if safe_filename in ("", ".", ".."):
        raise HTTPException(
            status_code=400,
            detail="Invalid image filename.",
        )

    if not DATASET_DIR.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset folder not found.",
        )

    matches = [
        path for path in DATASET_DIR.rglob(safe_filename)
        if path.is_file() and path.name == safe_filename
    ]

    if not matches:
        raise HTTPException(
            status_code=404,
            detail=f"Dataset image not found: {safe_filename}",
        )

    if len(matches) > 1:
        raise HTTPException(
            status_code=409,
            detail=f"Multiple dataset images have the filename: {safe_filename}",
        )

    return FileResponse(
        path=matches[0],
        media_type="image/tiff",
        filename=safe_filename,
    )




@app.get("/api/dashboard")
def get_dashboard_data():
    """Combined data for the frontend dashboard."""

    summary = read_csv_file(SUMMARY_FILE)
    per_image = read_csv_file(PER_IMAGE_FILE)
    image_level = get_image_level_rows()

    all_trials = []

    for file_path in TRIAL_FILES.values():
        all_trials.extend(read_csv_file(file_path))

    unique_images = {}

    for row in per_image:
        filename = row["filename"]

        if filename not in unique_images:
            unique_images[filename] = {
                "filename": filename,
                "original_size_bytes": row["original_size_bytes"],
            }

    return {
        "summary": summary,
        "per_image": per_image,
        "image_level": image_level,
        "trials": all_trials,
        "dataset": {
            "total_images": len(unique_images),
            "images": list(unique_images.values())
        }
    }
