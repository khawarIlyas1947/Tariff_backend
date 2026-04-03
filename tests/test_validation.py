import pandas as pd
import pytest
from app.services.validation import validate_mandatory_columns, validate_column_sequence
import io

def create_excel_file(headers):
    """Helper function to create an in-memory Excel file from a list of headers."""
    df = pd.DataFrame(columns=headers)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
    output.seek(0)
    return output.getvalue()

def test_valid_header_passes():
    """
    Tests that a file with the correct mandatory headers passes validation.
    """
    # Create a file with all mandatory columns plus pricing columns
    headers = [
        'LSS ID', 'Counter Party', 'Billto Biz Unit ID', 'Billto And Payto ID', 'Biz. Type',
        'Service ID', 'Bill/Pay Ccd', 'Tariff Start Date', 'Tariff End Date', 'Regularity',
        'LCC', 'Sub LCC', 'D. S. T.', 'Contract Curr.', 'Payment Curr.', 'Tax Rate',
        'Cal. Method', 'Ref. Entity', 'Min Amount', 'Max Amount', 'From Zone', 'To Zone',
        'Zip', 'To Nation Code', 'Other Detail Service Tcd', 'Transport Method Ccd',
        'Tariff Update Reason Desc', 'Direct Y/N', 'Criterion1', 'Unit Cost1', 'Basic Amount1', 'Optional Column'
    ]
    
    excel_file = create_excel_file(headers)
    
    # validate_mandatory_columns should return empty list (no missing columns)
    missing = validate_mandatory_columns(excel_file)
    assert len(missing) == 0, f"Valid header should have no missing columns, but got: {missing}"

def test_invalid_header_fails():
    """
    Tests that a file missing mandatory headers returns error list.
    """
    # Create file with missing mandatory columns
    incomplete_headers = [
        'LSS ID', 'Counter Party', 'Billto Biz Unit ID', 'Billto And Payto ID', 'Biz. Type',
        'Service ID', 'Bill/Pay Ccd', 'Tariff Start Date', 'Tariff End Date', 'Regularity',
        'LCC', 'Sub LCC', 'D. S. T.', 'Contract Curr.', 'Payment Curr.', 'Tax Rate'
        # Missing Cal. Method, Ref. Entity, Min Amount, Max Amount, From Zone, To Zone, etc.
    ]

    excel_file = create_excel_file(incomplete_headers)

    # Should return a list of missing columns
    missing = validate_mandatory_columns(excel_file)
    assert len(missing) > 0, "Should detect missing mandatory columns"
    assert any('Cal. Method' in str(m) or 'From Zone' in str(m) for m in missing), \
        f"Should report missing key columns, got: {missing}"

def test_incomplete_header_fails():
    """
    Tests that a file missing multiple mandatory headers is detected.
    """
    incomplete_headers = [
        'LSS ID', 'Biz. Type', 'Service ID', 'Bill/Pay Ccd', 'Tariff Start Date',
        'Tariff End Date', 'Counter Party'
        # Missing many mandatory columns
    ]

    excel_file = create_excel_file(incomplete_headers)

    missing = validate_mandatory_columns(excel_file)
    assert len(missing) > 0, "Should detect missing columns"
    # Check that it reports missing mandatory columns like From Zone, To Zone
    missing_str = str(missing)
    assert any(col in missing_str for col in ['From Zone', 'To Zone', 'Regularity']), \
        f"Should report missing From Zone, To Zone, or Regularity, got: {missing}"

def test_out_of_order_mandatory_headers_fail():
    """
    Tests that validate_column_sequence detects out-of-order mandatory headers.
    """
    # Create headers in wrong order: LSS ID should be first
    out_of_order_headers = [
        'Counter Party', 'LSS ID', 'Billto Biz Unit ID', 'Billto And Payto ID', 'Biz. Type',
        'Service ID', 'Bill/Pay Ccd', 'Tariff Start Date', 'Tariff End Date', 'Regularity',
        'LCC', 'Sub LCC', 'D. S. T.', 'Contract Curr.', 'Payment Curr.', 'Tax Rate',
        'Cal. Method', 'Ref. Entity', 'Min Amount', 'Max Amount', 'From Zone', 'To Zone',
        'Zip', 'To Nation Code', 'Other Detail Service Tcd', 'Transport Method Ccd',
        'Tariff Update Reason Desc', 'Criterion1', 'Unit Cost1', 'Basic Amount1'
    ]

    excel_file = create_excel_file(out_of_order_headers)

    # validate_column_sequence should return errors for out-of-order columns
    errors = validate_column_sequence(excel_file)
    assert len(errors) > 0, "Should detect out-of-order columns"
    assert any("out of order" in error.lower() for error in errors), \
        f"Should report out-of-order error, got: {errors}"

import pytest
from app.services.validation import (
    validate_template_mapping,
    validate_mandatory_columns,
    validate_column_sequence,
    validate_tt_mapping_structure
)
import pandas as pd
from io import BytesIO

def create_excel_file_advanced(sheet_data: dict) -> bytes:
    """Helper function to create an in-memory Excel file from sheet data."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        for sheet_name, df_data in sheet_data.items():
            pd.DataFrame(df_data).to_excel(writer, sheet_name=sheet_name, index=False)
    return output.getvalue()

def test_validate_template_mapping_success():
    """
    Tests that validation succeeds when all required columns and sheets exist.
    """
    # Create template with all mandatory columns
    template_data = {
        "Sheet1": {
            "LSS ID": [1], "Counter Party": ["A"], "Billto Biz Unit ID": ["B"],
            "Billto And Payto ID": ["C"], "Biz. Type": ["D"], "Service ID": ["E"],
            "Bill/Pay Ccd": ["F"], "Tariff Start Date": ["2026-01-01"],
            "Tariff End Date": ["2026-01-02"], "Regularity": ["R"], "LCC": ["L"],
            "Sub LCC": ["S"], "D. S. T.": ["T"], "Contract Curr.": ["USD"],
            "Payment Curr.": ["USD"], "Tax Rate": [0.0], "Cal. Method": ["M"],
            "Ref. Entity": ["X"], "Min Amount": [0], "Max Amount": [100],
            "From Zone": ["Z"], "To Zone": ["Z"], "Zip": ["12345"],
            "To Nation Code": ["NN"], "Other Detail Service Tcd": ["OD"],
            "Transport Method Ccd": ["TR"], "Tariff Update Reason Desc": ["R"],
            "Direct Y/N": ["Y"], "Criterion1": [1.0], "Unit Cost1": [10.0], "Basic Amount1": [100.0]
        },
        "Sheet2": {"col1": [3, 4]},
    }
    template_file = create_excel_file_advanced(template_data)
    
    # Create mapping file with all required mapping columns
    # First column MUST contain sheet references (Sheet1, Sheet2)
    mapping_data = {
        "mapping": {
            "Rate Card Sheet": ["Sheet1", "Sheet2"],
            "Transport Type": ["Type1", "Type2"],
            "Description": ["Desc1", "Desc2"],
            "LCC": ["LCC1", "LCC2"],
            "Sub-LCC": ["Sub1", "Sub2"]
        }
    }
    mapping_file = create_excel_file_advanced(mapping_data)

    # Should not raise any exception
    validate_template_mapping(template_file, mapping_file)

def test_validate_template_mapping_failure():
    """
    Tests that validation fails when a referenced sheet is missing.
    """
    template_file = create_excel_file_advanced({
        "Sheet1": {"col1": [1, 2]},
    })
    
    mapping_data = {"Rate Card Sheet": ["Sheet1", "Sheet2"]} # Sheet2 is missing
    mapping_file = create_excel_file_advanced({"mapping": mapping_data})

    with pytest.raises(ValueError) as excinfo:
        validate_template_mapping(template_file, mapping_file)
    
    assert "missing from the template: Sheet2" in str(excinfo.value)


def test_validate_mandatory_columns_missing_pricing_group():
    """Test that missing pricing columns are detected."""
    template_file = create_excel_file_advanced({
        "Sheet1": {
            "LSS ID": [1], "Counter Party": ["A"], "Billto Biz Unit ID": ["B"], 
            "Billto And Payto ID": ["C"], "Biz. Type": ["D"], "Service ID": ["E"], 
            "Bill/Pay Ccd": ["F"], "Tariff Start Date": ["2026-01-01"], 
            "Tariff End Date": ["2026-01-02"], "Regularity": ["R"], "LCC": ["L"], 
            "Sub LCC": ["S"], "D. S. T.": ["T"], "Contract Curr.": ["USD"], 
            "Payment Curr.": ["USD"], "Tax Rate": [0.0], "Cal. Method": ["M"], 
            "Ref. Entity": ["X"], "Min Amount": [0], "Max Amount": [100], 
            "From Zone": ["Z"], "To Zone": ["Z"], "Zip": ["12345"], 
            "To Nation Code": ["NN"], "Other Detail Service Tcd": ["OD"], 
            "Transport Method Ccd": ["TR"], "Tariff Update Reason Desc": ["R"],
            "Direct Y/N": ["Y"],
        }
    })
    missing = validate_mandatory_columns(template_file)
    assert "Criterion1" in missing or "Criterion1" in str(missing)
    assert "Unit Cost1" in missing or "Unit Cost1" in str(missing)
    assert "Basic Amount1" in missing or "Basic Amount1" in str(missing)


def test_validate_column_sequence_flags_out_of_order():
    """Test that out-of-order columns are detected."""
    headers = [
        'Counter Party', 'LSS ID', 'Billto Biz Unit ID', 'Billto And Payto ID', 'Biz. Type',
        'Service ID', 'Bill/Pay Ccd', 'Tariff Start Date', 'Tariff End Date', 'Regularity',
        'LCC', 'Sub LCC', 'D. S. T.', 'Contract Curr.', 'Payment Curr.', 'Tax Rate',
        'Cal. Method', 'Ref. Entity', 'Min Amount', 'Max Amount', 'From Zone', 'To Zone',
        'Zip', 'To Nation Code', 'Other Detail Service Tcd', 'Transport Method Ccd',
        'Tariff Update Reason Desc', 'Direct Y/N', 'Criterion1', 'Unit Cost1', 'Basic Amount1'
    ]
    template_file = create_excel_file_advanced({"Sheet1": {header: [None] for header in headers}})
    errors = validate_column_sequence(template_file)
    assert len(errors) > 0
    assert any("out of order" in error.lower() for error in errors)


def test_validate_tt_mapping_structure_detects_missing_and_extra_columns():
    """Test that TT mapping structure validation detects missing and extra columns."""
    mapping_file = create_excel_file_advanced({
        "mapping": {
            "Transport Type": ["A"],
            "Description": ["B"],
            "LCC": ["C"],
            "Extra Column": ["X"],
        }
    })
    errors = validate_tt_mapping_structure(mapping_file)
    assert len(errors) > 0
    assert any("Missing mapping columns" in error for error in errors)
    assert any("Unexpected mapping columns" in error for error in errors)
