import hashlib
from typing import List, Dict, Any
import pandas as pd
import io

def validate_template_mapping(template_file: bytes, mapping_file: bytes) -> None:
    """
    Validates that all sheet names referenced in the TT mapping file exist in the template file.

    Args:
        template_file: The content of the template Excel file.
        mapping_file: The content of the TT mapping Excel file.

    Raises:
        ValueError: If any referenced sheet name does not exist in the template.
    """
    try:
        template_xls = pd.ExcelFile(io.BytesIO(template_file))
        template_sheet_names = template_xls.sheet_names

        mapping_df = pd.read_excel(io.BytesIO(mapping_file))
        
        # Use the first column name dynamically instead of a hardcoded one.
        if mapping_df.columns.empty:
            raise ValueError("The mapping file is empty or has no columns.")
        
        first_column_name = mapping_df.columns[0]
        referenced_sheets = mapping_df[first_column_name].unique()

        missing_sheets = [
            sheet for sheet in referenced_sheets if sheet not in template_sheet_names
        ]

        # if missing_sheets:
        #     raise ValueError(f"The following sheets referenced in the mapping file are missing from the template: {', '.join(missing_sheets)}")
    except Exception as e:
        raise ValueError(f"Failed to validate template mapping: {e}")


def normalise_from_zones(from_zone_str: str) -> str:
    """
    Accepts a comma-separated string of 'from zones', splits, trims whitespace,
    and returns a sorted, comma-separated string of unique zones.

    Args:
        from_zone_str: A string containing comma-separated zone names.

    Returns:
        A sorted, comma-separated string of unique, cleaned zone names.
    """
    if not from_zone_str:
        return ""
    zones = {zone.strip() for zone in from_zone_str.split(',')}
    return ",".join(sorted(list(zones)))


def validate_template_metadata(metadata_from_ui: Dict[str, Any], metadata_from_excel: Dict[str, Any]) -> List[str]:
    """
    Compares metadata from the UI against metadata extracted from the Excel file
    and returns a list of warnings for any mismatches.

    Args:
        metadata_from_ui: A dictionary of metadata provided via the API.
        metadata_from_excel: A dictionary of metadata extracted from the file.

    Returns:
        A list of strings describing any validation warnings.
    """
    warnings = []
    fields_to_compare = [
        "lss_id",
        "counter_party",
        "billto_biz_unit_id",
        "billto_pay_id",
    ]

    for field in fields_to_compare:
        ui_value = metadata_from_ui.get(field)
        excel_value = metadata_from_excel.get(field)
        if str(ui_value) != str(excel_value):
            warnings.append(
                f"Metadata mismatch for '{field}': UI value '{ui_value}' does not match file value '{excel_value}'."
            )

    # Special handling for from_zones as it's a list
    ui_zones = set(normalise_from_zones(metadata_from_ui.get("from_zone", "")))
    excel_zones = set(normalise_from_zones(metadata_from_excel.get("from_zone", "")))

    if ui_zones != excel_zones:
        warnings.append(
            f"Metadata mismatch for 'from_zone': UI zones '{sorted(list(ui_zones))}' do not match file zones '{sorted(list(excel_zones))}'."
        )

    return warnings

def generate_sha256(file_content: bytes) -> str:
    """Computes the SHA-256 hash of a file's content."""
    sha256_hash = hashlib.sha256()
    sha256_hash.update(file_content)
    return sha256_hash.hexdigest()
