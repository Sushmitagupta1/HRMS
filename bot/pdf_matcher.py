import re
from pathlib import Path


class SalarySlip:
    def __init__(self, file_path: Path, emp_id: str, original_filename: str):
        self.file_path = file_path
        self.emp_id = emp_id
        self.original_filename = original_filename

    def __repr__(self):
        return f"SalarySlip({self.emp_id}, {self.file_path.name})"


class PDFMatcher:
    FILENAME_PATTERN = re.compile(r"^([A-Za-z0-9]+)[_\-\s]+(.+)\.pdf$", re.IGNORECASE)

    def __init__(self, salary_slips_dir: str):
        self.salary_slips_dir = Path(salary_slips_dir)
        if not self.salary_slips_dir.exists():
            raise FileNotFoundError(f"Salary slips directory not found: {self.salary_slips_dir}")

    def scan_slips(self) -> list[SalarySlip]:
        slips = []
        for pdf_file in sorted(self.salary_slips_dir.glob("*.pdf")):
            match = self.FILENAME_PATTERN.match(pdf_file.name)
            if match:
                emp_id = match.group(1).strip()
                slips.append(SalarySlip(file_path=pdf_file, emp_id=emp_id, original_filename=pdf_file.name))
            else:
                print(f"  [SKIP] Could not parse empcode from: {pdf_file.name}")
        return slips

    def match_slips_to_employees(self, employee_ids: set[str]) -> tuple[list[tuple], list[str], list[str]]:
        slips = self.scan_slips()
        matched = []
        unmatched_slips = []
        missing_slips = []

        slip_ids = {s.emp_id for s in slips}

        for slip in slips:
            if slip.emp_id in employee_ids:
                matched.append((slip.emp_id, slip))
            else:
                unmatched_slips.append(slip.original_filename)

        for emp_id in employee_ids:
            if emp_id not in slip_ids:
                missing_slips.append(emp_id)

        return matched, unmatched_slips, missing_slips
