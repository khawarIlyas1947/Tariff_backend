import pandas as pd
import pytest
from app.services.validator_service import validate_excel_header
import io

@pytest.fixture
def temp_dir(tmpdir):
    return tmpdir

def create_excel_file(headers):
    df = pd.DataFrame(columns=headers)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
    output.seek(0)
    return output

def test_valid_header_passes(temp_dir):
    """
    Tests that a file with the correct mandatory headers passes validation.
    """
    correct_headers = [
        'LSS ID', 'Biz. Type', 'Service Type', 'Rate Type', 'Tariff Ref', 
        'Tariff Start date', 'Tariff End Date', 'Counter Party', 'Leg Type', 
        'From Geo', 'To Geo', 'From Port', 'To Port', 'From Zone', 'To Zone', 
        'Bill to Biz Unit ID', 'Bill to Pay ID'
    ]
    
    # Add some optional and triplet columns to simulate a real file
    full_headers = correct_headers + ['Criterion1', 'Unit Cost1', 'Basic Amount1', 'Optional Column']
    
    excel_file = create_excel_file(full_headers)
    
    # Save to a temporary file path
    file_path = temp_dir.join("valid_template.xlsx")
    with open(file_path, 'wb') as f:
        f.write(excel_file.read())

    # validate_excel_header should not raise an exception
    try:
        validate_excel_header(str(file_path))
    except ValueError as e:
        pytest.fail(f"Validation failed unexpectedly for a valid header: {e}")

def test_invalid_header_fails(temp_dir):
    """
    Tests that a file with an incorrect header name fails validation.
    """
    # 'Bill to Pay ID' is wrong, it should be 'Bill to Pay ID'
    incorrect_headers = [
        'LSS ID', 'Biz. Type', 'Service Type', 'Rate Type', 'Tariff Ref', 
        'Tariff Start date', 'Tariff End Date', 'Counter Party', 'Leg Type', 
        'From Geo', 'To Geo', 'From Port', 'To Port', 'From Zone', 'To Zone', 
        'Bill to Biz Unit ID', 'Billto And Payto ID' 
    ]

    excel_file = create_excel_file(incorrect_headers)

    # Save to a temporary file path
    file_path = temp_dir.join("invalid_template.xlsx")
    with open(file_path, 'wb') as f:
        f.write(excel_file.read())

    # Expect a ValueError because of the incorrect header
    with pytest.raises(ValueError) as excinfo:
        validate_excel_header(str(file_path))
    
    assert "Missing mandatory columns" in str(excinfo.value)
    assert "'Bill to Pay ID'" in str(excinfo.value)
    assert "'Billto And Payto ID'" not in str(excinfo.value)

def test_incomplete_header_fails(temp_dir):
    """
    Tests that a file missing some of the mandatory headers fails validation.
    """
    incomplete_headers = [
        'LSS ID', 'Biz. Type', 'Service Type', 'Rate Type', 'Tariff Ref', 
        'Tariff Start date', 'Tariff End Date', 'Counter Party', 'Leg Type'
        # Missing the last 8 mandatory columns
    ]

    excel_file = create_excel_file(incomplete_headers)

    file_path = temp_dir.join("incomplete_template.xlsx")
    with open(file_path, 'wb') as f:
        f.write(excel_file.read())

    with pytest.raises(ValueError) as excinfo:
        validate_excel_header(str(file_path))
        
    assert "Missing mandatory columns" in str(excinfo.value)
    assert "'From Geo'" in str(excinfo.value)
    assert "'Bill to Pay ID'" in str(excinfo.value)

def test_out_of_order_mandatory_headers_fail(temp_dir):
    """
    Tests that a file with mandatory headers in the wrong order fails validation.
    """
    out_of_order_headers = [
        'Biz. Type', 'LSS ID', 'Service Type', 'Rate Type', 'Tariff Ref', 
        'Tariff Start date', 'Tariff End Date', 'Counter Party', 'Leg Type', 
        'From Geo', 'To Geo', 'From Port', 'To Port', 'From Zone', 'To Zone', 
        'Bill to Biz Unit ID', 'Bill to Pay ID'
    ]

    excel_file = create_excel_file(out_of_order_headers)

    file_path = temp_dir.join("out_of_order_template.xlsx")
    with open(file_path, 'wb') as f:
        f.write(excel_file.read())

    with pytest.raises(ValueError) as excinfo:
        validate_excel_header(str(file_path))
        
    assert "The first 17 columns must be the mandatory columns in the correct order." in str(excinfo.value)

import pytest
from app.services.validation import validate_template_mapping
import pandas as pd
from io import BytesIO

def create_excel_file(sheet_data: dict) -> bytes:
    """Helper function to create an in-memory Excel file."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        for sheet_name, df_data in sheet_data.items():
            pd.DataFrame(df_data).to_excel(writer, sheet_name=sheet_name, index=False)
    return output.getvalue()

def test_validate_template_mapping_success():
    """
    Tests that validation succeeds when all referenced sheets exist.
    """
    template_file = create_excel_file({
        "Sheet1": {"col1": [1, 2]},
        "Sheet2": {"col1": [3, 4]},
    })
    
    mapping_data = {"Rate Card Sheet": ["Sheet1", "Sheet2"]}
    mapping_file = create_excel_file({"mapping": mapping_data})

    # Should not raise any exception
    validate_template_mapping(template_file, mapping_file)

def test_validate_template_mapping_failure():
    """
    Tests that validation fails when a referenced sheet is missing.
    """
    template_file = create_excel_file({
        "Sheet1": {"col1": [1, 2]},
    })
    
    mapping_data = {"Rate Card Sheet": ["Sheet1", "Sheet2"]} # Sheet2 is missing
    mapping_file = create_excel_file({"mapping": mapping_data})

    with pytest.raises(ValueError) as excinfo:
        validate_template_mapping(template_file, mapping_file)
    
    assert "missing from the template: Sheet2" in str(excinfo.value)
