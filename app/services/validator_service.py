from typing import List, Dict, Any
import pandas as pd
import numpy as np

class TemplateValidator:
    """
    A service class for validating uploaded templates.
    """

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.errors: List[Dict[str, Any]] = []
        self.frd_columns = [
            'LSS ID', 'Counter Party', 'Billto Biz Unit ID', 'Billto Pay ID', 'Biz Type', 
            'Service ID', 'Bill Pay CCD', 'Tariff Start Date', 'Tariff End Date', 'Regularity', 
            'LCC', 'Sub LCC', 'D.S.T', 'Contract Curr', 'Payment Curr', 'Tax Rate', 
            'Cal Method', 'Ref Entity', 'Min Amount', 'Max Amount', 'To Zone', 
            'Zip Code', 'To Nation Code', 'Other Detail Service TCD', 
            'Transport Method CCD', 'Tariff Update Reason Desc'
        ]
        self.pricing_group_columns = [
            'Criterion1', 'Value1', 'Basic Amount1', 'Unit Cost1',
            'Criterion2', 'Value2', 'Basic Amount2', 'Unit Cost2',
            'Criterion3', 'Value3', 'Basic Amount3', 'Unit Cost3',
            'Criterion4', 'Value4', 'Basic Amount4', 'Unit Cost4',
            'Criterion5', 'Value5', 'Basic Amount5', 'Unit Cost5',
        ]
        self.tt_mapping_columns = [
            "Transport Type", "Description", "LCC", "Sub-LCC", "Rate Card Sheet"
        ]
        
        self.expected_columns = self.frd_columns + self.pricing_group_columns

        try:
            self.df = pd.read_excel(file_path)
        except Exception as e:
            self.errors.append({"row": None, "column": None, "message": f"Failed to read Excel file: {e}"})
            self.df = pd.DataFrame()

    def validate(self) -> bool:
        """
        Runs all validation checks for a standard template.
        """
        if self.df.empty:
            return False
        if not self._validate_columns():
            return False # Stop validation if columns are wrong
        self._validate_mandatory_identifiers()
        self._validate_data_types()
        self._validate_pricing_groups()
        return not self.errors

    def _validate_columns(self) -> bool:
        """
        Validates that the Excel file has the correct columns in the correct order.
        """
        header = [str(col).strip() for col in self.df.columns]
        
        if header != self.expected_columns:
            self.errors.append({
                "row": None,
                "column": None,
                "message": f"Invalid column headers. Expected: {self.expected_columns}, Got: {header}"
            })
            return False
        return True

    def _validate_mandatory_identifiers(self) -> None:
        """
        Checks that 'LSS ID' and 'To Zone' are never empty.
        """
        if self.df['LSS ID'].isnull().any():
            self.errors.append({"row": None, "column": "LSS ID", "message": "LSS ID cannot be empty."})
        if self.df['To Zone'].isnull().any():
            self.errors.append({"row": None, "column": "To Zone", "message": "To Zone cannot be empty."})

    def _validate_data_types(self) -> None:
        """
        Validates that specific columns are strictly numeric.
        """
        numeric_cols = ['Tax Rate', 'Min Amount', 'Max Amount'] + [col for col in self.pricing_group_columns if 'Unit Cost' in col or 'Basic Amount' in col]
        for col in numeric_cols:
            if col in self.df.columns:
                for index, value in self.df[col].items():
                    if pd.notna(value) and not isinstance(value, (int, float, np.number)):
                        self.errors.append({
                            "row": index + 2,
                            "column": col,
                            "message": f"DATA_TYPE_ERROR: Non-numeric value '{value}' found."
                        })

    def _validate_pricing_groups(self) -> None:
        """
        Validates the sequential logic for pricing groups.
        If CriterionN is filled, Unit CostN and Basic AmountN must also be filled.
        If Pricing Group N is empty, Pricing Group N+1 must also be empty.
        """
        for i in range(1, 5):
            criterion_curr = f'Criterion{i}'
            unit_cost_curr = f'Unit Cost{i}'
            basic_amount_curr = f'Basic Amount{i}'
            
            criterion_next = f'Criterion{i+1}'

            for index, row in self.df.iterrows():
                # Dependency check within a group
                if pd.notna(row.get(criterion_curr)) and str(row.get(criterion_curr)).strip():
                    if not (pd.notna(row.get(unit_cost_curr)) and str(row.get(unit_cost_curr)).strip()):
                        self.errors.append({
                            "row": index + 2,
                            "column": unit_cost_curr,
                            "message": f"Missing mandatory value for {unit_cost_curr} when {criterion_curr} is present."
                        })
                    if not (pd.notna(row.get(basic_amount_curr)) and str(row.get(basic_amount_curr)).strip()):
                        self.errors.append({
                            "row": index + 2,
                            "column": basic_amount_curr,
                            "message": f"Missing mandatory value for {basic_amount_curr} when {criterion_curr} is present."
                        })

                # Sequential check between groups
                is_curr_group_empty = pd.isna(row.get(criterion_curr)) or str(row.get(criterion_curr)).strip() == ''
                is_next_group_filled = pd.notna(row.get(criterion_next)) and str(row.get(criterion_next)).strip() != ''

                if is_curr_group_empty and is_next_group_filled:
                    self.errors.append({
                        "row": index + 2,
                        "column": criterion_next,
                        "message": f"Gap in pricing groups. {criterion_curr} is empty but {criterion_next} has a value."
                    })

    def validate_tt_mapping(self) -> bool:
        """
        Validates the tt_mapping_file.
        Checks for exactly 5 columns in a specific order.
        """
        if self.df.empty:
            return False
            
        header = list(self.df.columns)
        if len(header) != len(self.tt_mapping_columns) or header != self.tt_mapping_columns:
            self.errors.append({
                "row": None,
                "column": None,
                "message": f"Invalid column headers for TT Mapping file. Expected: {self.tt_mapping_columns}, Got: {header}"
            })
        return not self.errors

    def get_errors(self) -> List[Dict[str, Any]]:
        """
        Returns the list of validation errors.
        """
        return self.errors

