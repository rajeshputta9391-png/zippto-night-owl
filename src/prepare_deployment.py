
import sys
import shutil
import zipfile
import subprocess
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data"
PROCESSED = DATA / "processed"

DATA.mkdir(exist_ok=True)
PROCESSED.mkdir(exist_ok=True)

DATASET_URL = (
    "https://github.com/neeraj0786/"
    "aiopen-r2-datasets/releases/download/"
    "v1/zippto_night_owl_v1.zip"
)

REQUIRED_FILES = [
    "orders.csv",
    "customers.csv",
    "experiment_assignment.csv",
    "riders.csv",
    "stores.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json"
]


def prepare_data():

    output = PROCESSED / "order_economics.csv"

    if output.exists() and output.stat().st_size > 0:
        print("Processed dataset already available.")
        return

    missing = [
        name for name in REQUIRED_FILES
        if not (DATA / name).exists()
    ]

    if missing:

        print("Downloading official Zippto dataset...")

        with tempfile.TemporaryDirectory() as temp:

            zip_path = Path(temp) / "dataset.zip"

            request = urllib.request.Request(
                DATASET_URL,
                headers={"User-Agent": "Zippto-Night-Owl"}
            )

            with urllib.request.urlopen(
                request, timeout=120
            ) as response:
                with open(zip_path, "wb") as file:
                    shutil.copyfileobj(response, file)

            print("Download completed.")

            with zipfile.ZipFile(zip_path) as archive:

                for member in archive.infolist():

                    filename = Path(member.filename).name

                    if filename in REQUIRED_FILES:

                        with archive.open(member) as source:
                            with open(
                                DATA / filename, "wb"
                            ) as destination:

                                shutil.copyfileobj(
                                    source, destination
                                )

    for name in REQUIRED_FILES:

        if not (DATA / name).exists():
            raise FileNotFoundError(
                f"Required dataset missing: {name}"
            )

    print("Running data cleaning...")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "src/data_cleaning.py")
        ],
        cwd=ROOT,
        check=True
    )

    print("Calculating unit economics...")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "src/unit_economics.py")
        ],
        cwd=ROOT,
        check=True
    )

    if not output.exists():
        raise FileNotFoundError(
            "Processed dataset was not generated."
        )

    print("Deployment data is ready.")


if __name__ == "__main__":
    prepare_data()
