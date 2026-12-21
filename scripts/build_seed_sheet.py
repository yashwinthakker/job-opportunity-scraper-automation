"""Write build/job-scan-seed.xlsx from config/seed/*.csv (run from the repo root)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jobscan.sheet import build_seed_workbook  # noqa: E402

if __name__ == "__main__":
    seed = Path("config/seed")
    out = Path("build/job-scan-seed.xlsx")
    build_seed_workbook(seed / "companies.csv", seed / "roles.csv", seed / "never.csv", out)
    print(out)
