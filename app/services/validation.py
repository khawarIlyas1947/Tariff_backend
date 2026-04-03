import hashlib
import io
import re
from typing import List, Dict, Any
import pandas as pd
from openpyxl import load_workbook

MANDATORY_COLUMNS = [
    "LSS ID",
    "Counter Party",
    "Billto Biz Unit ID",
    "Billto And Payto ID",
    "Biz. Type",
    "Service ID",
    "Bill/Pay Ccd",
    "Tariff Start Date",
    "Tariff End Date",
    "Regularity",
    "LCC",
    "Sub LCC",
    "D. S. T.",
    "Contract Curr.",
    "Payment Curr.",
    "Tax Rate",
    "Cal. Method",
    "Ref. Entity",
    "Min Amount",
    "Max Amount",
    "From Zone",
    "To Zone",
    "Zip",
    "To Nation Code",
    "Other Detail Service Tcd",
    "Transport Method Ccd",
    "Tariff Update Reason Desc",
    "Direct Y/N",
]

PRICING_COLUMNS_REQUIRED = ["Criterion1", "Unit Cost1", "Basic Amount1"]

TT_MAPPING_COLUMNS = [
    "Transport Type",
    "Description",
    "LCC",
    "Sub-LCC",
    "Rate Card Sheet",
]


def _normalize_column_name(column_name: Any) -> str:
    normalized = re.sub(r"\s+", " ", str(column_name or "").strip())
    return normalized.lower()


def _get_header_row_from_excel_bytes(excel_bytes: bytes) -> List[str]:
    workbook = load_workbook(io.BytesIO(excel_bytes), read_only=True, data_only=True)
    worksheet = workbook.active
    for row in worksheet.iter_rows(values_only=True):
        if row and any(cell is not None and str(cell).strip() for cell in row):
            return [str(cell).strip() if cell is not None else "" for cell in row]
    return []


def validate_mandatory_columns(template_file: bytes) -> List[str]:
    """Validate that the template Excel file contains all required mandatory columns."""
    header = _get_header_row_from_excel_bytes(template_file)
    if not header:
        return ["Template file does not contain a header row."]

    header_norm = [_normalize_column_name(column) for column in header]
    missing_columns = [
        column for column in MANDATORY_COLUMNS
        if _normalize_column_name(column) not in header_norm
    ]

    pricing_missing = [
        column for column in PRICING_COLUMNS_REQUIRED
        if _normalize_column_name(column) not in header_norm
    ]

    return missing_columns + pricing_missing


def validate_column_sequence(template_file: bytes) -> List[str]:
    """Validate the order of mandatory columns and pricing groups in the template."""
    header = _get_header_row_from_excel_bytes(template_file)
    if not header:
        return ["Template file does not contain a header row."]

    header_norm = [_normalize_column_name(column) for column in header]
    errors: List[str] = []

    last_index = -1
    for required_column in MANDATORY_COLUMNS:
        required_norm = _normalize_column_name(required_column)
        if required_norm in header_norm:
            current_index = header_norm.index(required_norm)
            if current_index <= last_index:
                errors.append(f"Mandatory column '{required_column}' is out of order.")
            last_index = current_index

    pricing_labels = [
        ("criterion", "unit cost", "basic amount"),
    ]

    criterion_indices = {}
    unit_cost_indices = {}
    basic_amount_indices = {}

    for index, column in enumerate(header_norm):
        criterion_match = re.match(r"^criterion(\d+)$", column)
        unit_cost_match = re.match(r"^unit cost(\d+)$", column)
        basic_amount_match = re.match(r"^basic amount(\d+)$", column)

        if criterion_match:
            criterion_indices[int(criterion_match.group(1))] = index
        if unit_cost_match:
            unit_cost_indices[int(unit_cost_match.group(1))] = index
        if basic_amount_match:
            basic_amount_indices[int(basic_amount_match.group(1))] = index

    all_group_numbers = sorted(set(
        list(criterion_indices.keys()) +
        list(unit_cost_indices.keys()) +
        list(basic_amount_indices.keys())
    ))

    if all_group_numbers:
        max_group = max(all_group_numbers)
        missing_groups = [
            str(group)
            for group in range(1, max_group + 1)
            if group not in criterion_indices
        ]
        if missing_groups:
            errors.append(
                f"Missing pricing groups for Criterion numbers: {', '.join(missing_groups)}."
            )

        for group in sorted(criterion_indices.keys()):
            current_index = criterion_indices[group]
            expected_unit_cost = f"unit cost{group}"
            expected_basic_amount = f"basic amount{group}"

            if current_index + 1 >= len(header_norm) or header_norm[current_index + 1] != expected_unit_cost:
                errors.append(
                    f"Pricing group {group} must use the exact order Criterion{group} -> Unit Cost{group} -> Basic Amount{group}."
                )
            if current_index + 2 >= len(header_norm) or header_norm[current_index + 2] != expected_basic_amount:
                errors.append(
                    f"Pricing group {group} must use the exact order Criterion{group} -> Unit Cost{group} -> Basic Amount{group}."
                )

        for group in sorted(set(list(unit_cost_indices.keys()) + list(basic_amount_indices.keys()))):
            if group not in criterion_indices:
                errors.append(
                    f"Pricing group {group} is invalid because Criterion{group} is missing."
                )

    return errors


def validate_tt_mapping_structure(mapping_file: bytes) -> List[str]:
    """Validate the TT mapping file contains exactly the required mapping columns."""
    header = _get_header_row_from_excel_bytes(mapping_file)
    if not header:
        return ["TT mapping file does not contain a header row."]

    header_norm = [_normalize_column_name(column) for column in header]
    required_norm = [_normalize_column_name(column) for column in TT_MAPPING_COLUMNS]
    required_norm_map = { _normalize_column_name(column): column for column in TT_MAPPING_COLUMNS }

    missing_columns = [
        required_norm_map[required]
        for required in required_norm
        if required not in header_norm
    ]
    extra_columns = [
        column for column in header
        if _normalize_column_name(column) not in required_norm_map
    ]

    errors: List[str] = []
    if missing_columns:
        errors.append(f"Missing mapping columns: {', '.join(missing_columns)}")
    if extra_columns:
        errors.append(f"Unexpected mapping columns: {', '.join(extra_columns)}")

    return errors


def validate_template_mapping(template_file: bytes, mapping_file: bytes) -> None:
    """
    Validates template and mapping files for required structure and mappings.

    Args:
        template_file: The content of the template Excel file.
        mapping_file: The content of the TT mapping Excel file.

    Raises:
        ValueError: If any validation step fails.
    """
    errors: List[str] = []

    mandatory_column_errors = validate_mandatory_columns(template_file)
    if mandatory_column_errors:
        errors.append(f"Missing mandatory columns: {', '.join(mandatory_column_errors)}")

    sequence_errors = validate_column_sequence(template_file)
    if sequence_errors:
        errors.extend(sequence_errors)

    tt_mapping_errors = validate_tt_mapping_structure(mapping_file)
    if tt_mapping_errors:
        errors.extend(tt_mapping_errors)

    try:
        template_xls = pd.ExcelFile(io.BytesIO(template_file))
        template_sheet_names = template_xls.sheet_names

        mapping_df = pd.read_excel(io.BytesIO(mapping_file))

        if mapping_df.columns.empty:
            errors.append("The mapping file is empty or has no columns.")
        else:
            first_column_name = mapping_df.columns[0]
            referenced_sheets = mapping_df[first_column_name].unique()
            missing_sheets = [
                sheet for sheet in referenced_sheets if sheet not in template_sheet_names
            ]
            if missing_sheets:
                errors.append(
                    f"The following sheets referenced in the mapping file are missing from the template: {', '.join(missing_sheets)}"
                )
    except Exception as e:
        errors.append(f"Failed to validate template mapping: {e}")

    if errors:
        raise ValueError("; ".join(errors))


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
        "email_address",
    ]

    for field in fields_to_compare:
        ui_value = metadata_from_ui.get(field)
        excel_value = metadata_from_excel.get(field)
        if str(ui_value) != str(excel_value):
            warnings.append(
                f"Metadata mismatch for '{field}': UI value '{ui_value}' does not match file value '{excel_value}'."
            )

    # Special handling for from_zones as it's a list
    ui_zones = set([zone.strip() for zone in normalise_from_zones(metadata_from_ui.get("from_zone", "")).split(",") if zone.strip()])
    excel_zones = set([zone.strip() for zone in normalise_from_zones(metadata_from_excel.get("from_zone", "")).split(",") if zone.strip()])

    if ui_zones != excel_zones:
        warnings.append(
            f"Metadata mismatch for 'from_zone': UI zones '{sorted(list(ui_zones))}' do not match file zones '{sorted(list(excel_zones))}'."
        )

    return warnings


def extract_template_metadata_from_excel(template_file: bytes) -> Dict[str, Any]:
    """Extracts UI-relevant metadata from the first data row of a template Excel file."""
    workbook = load_workbook(io.BytesIO(template_file), read_only=True, data_only=True)
    worksheet = workbook.active
    rows = list(worksheet.iter_rows(values_only=True))
    if len(rows) < 2:
        return {}

    header = [str(value).strip() if value is not None else "" for value in rows[0]]
    values = rows[1]
    header_norm = [_normalize_column_name(column) for column in header]

    field_map = {
        "lss_id": ["LSS ID"],
        "counter_party": ["Counter Party"],
        "billto_biz_unit_id": ["Billto Biz Unit ID", "Bill to Biz Unit ID"],
        "billto_pay_id": ["Billto And Payto ID", "Bill to Pay ID"],
        "from_zone": ["From Zone"],
        "email_address": ["Email", "Email Address"],
    }
    metadata: Dict[str, Any] = {}

    for row in worksheet.iter_rows(max_row=20, values_only=True):
        if not row or not any(cell is not None and str(cell).strip() for cell in row):
            continue

        row_values = [str(cell).strip() if cell is not None else "" for cell in row]
        row_norm = [_normalize_column_name(value) for value in row_values]

        for field, labels in field_map.items():
            if field in metadata:
                continue
            for label in labels:
                label_norm = _normalize_column_name(label)
                if label_norm in row_norm:
                    index = row_norm.index(label_norm)
                    value = None
                    for candidate in row_values[index + 1:]:
                        if candidate:
                            value = candidate
                            break
                    if value is not None:
                        metadata[field] = value
                        break
            if field in metadata:
                continue

    return metadata


def generate_sha256(file_content: bytes) -> str:
    """Computes the SHA-256 hash of a file's content."""
    sha256_hash = hashlib.sha256()
    sha256_hash.update(file_content)
    return sha256_hash.hexdigest()
