import pandas as pd
from pathlib import Path


class Employee:
    def __init__(self, emp_id: str, name: str, mobile: str, email: str = "", department: str = ""):
        self.emp_id = str(emp_id).strip()
        self.name = str(name).strip() if pd.notna(name) else ""
        self.mobile = str(mobile).strip() if pd.notna(mobile) else ""
        self.email = str(email).strip() if pd.notna(email) else ""
        self.department = str(department).strip() if pd.notna(department) else ""

    def __repr__(self):
        return f"Employee({self.emp_id}, {self.name}, {self.mobile})"


class ExcelReader:
    ID_COLUMN_CANDIDATES = ["Id", "ID", "Emp Id", "Emp ID", "Employee Id", "Employee ID", "Employee Code", "EMPCODE", "EmpCode"]
    NAME_COLUMN_CANDIDATES = ["Name", "Employee Name", "Emp Name"]
    MOBILE_COLUMN_CANDIDATES = ["Mobile", "Phone", "Phone Number", "Mobile No", "Mobile Number", "Contact No", "Contact"]
    EMAIL_COLUMN_CANDIDATES = ["Email", "E-mail", "Email Id", "Email ID"]
    DEPT_COLUMN_CANDIDATES = ["Department", "Dept", "Dept."]

    def __init__(self, excel_path: str):
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {self.excel_path}")

    def _find_column(self, columns: list, candidates: list) -> str | None:
        for candidate in candidates:
            if candidate in columns:
                return candidate
        return None

    def read_employees(self) -> list[Employee]:
        df = pd.read_excel(self.excel_path, dtype=str)
        df = df.where(pd.notna(df), None)

        columns = list(df.columns)

        id_col = self._find_column(columns, self.ID_COLUMN_CANDIDATES)
        name_col = self._find_column(columns, self.NAME_COLUMN_CANDIDATES)
        mobile_col = self._find_column(columns, self.MOBILE_COLUMN_CANDIDATES)
        email_col = self._find_column(columns, self.EMAIL_COLUMN_CANDIDATES)
        dept_col = self._find_column(columns, self.DEPT_COLUMN_CANDIDATES)

        if not id_col:
            raise ValueError(f"Could not find ID column. Available columns: {columns}")
        if not mobile_col:
            raise ValueError(f"Could not find Mobile column. Available columns: {columns}")

        employees = []
        for _, row in df.iterrows():
            emp_id = row.get(id_col)
            if pd.isna(emp_id) or emp_id is None:
                continue

            employee = Employee(
                emp_id=emp_id,
                name=row.get(name_col, ""),
                mobile=row.get(mobile_col, ""),
                email=row.get(email_col, ""),
                department=row.get(dept_col, ""),
            )

            if employee.mobile:
                employees.append(employee)

        return employees

    def get_employee_by_id(self, emp_id: str) -> Employee | None:
        employees = self.read_employees()
        for emp in employees:
            if emp.emp_id == emp_id:
                return emp
        return None
