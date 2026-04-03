#!/usr/bin/env python
"""Create test files for API testing"""
import openpyxl
import fitz

# Create test_template.xlsx
wb = openpyxl.Workbook()
ws = wb.active
headers = [
    'LSS ID', 'Counter Party', 'Billto Biz Unit ID',
    'Billto And Payto ID', 'Biz. Type', 'Service ID',
    'Bill/Pay Ccd', 'Tariff Start Date', 'Tariff End Date',
    'Regularity', 'LCC', 'Sub LCC', 'D. S. T.',
    'Contract Curr.', 'Payment Curr.', 'Tax Rate',
    'Cal. Method', 'Ref. Entity', 'Min Amount',
    'Max Amount', 'From Zone', 'To Zone', 'Zip',
    'To Nation Code', 'Other Detail Service Tcd',
    'Transport Method Ccd', 'Direct Y/N',
    'Tariff Update Reason Desc',
    'Criterion1', 'Unit Cost1', 'Basic Amount1'
]
for col, h in enumerate(headers, 1):
    ws.cell(row=1, column=col, value=h)
ws.cell(row=2, column=1, value='TEST_DATA')
wb.save('test_template.xlsx')
print('✓ test_template.xlsx created')

# Create test_tt_mapping.xlsx
wb2 = openpyxl.Workbook()
ws2 = wb2.active
ws2.cell(row=1, column=1, value='Transport Type')
ws2.cell(row=1, column=2, value='Description')
ws2.cell(row=1, column=3, value='LCC')
ws2.cell(row=1, column=4, value='Sub-LCC')
ws2.cell(row=1, column=5, value='Rate Card Sheet')
ws2.cell(row=2, column=1, value='U01')
ws2.cell(row=2, column=2, value='UPS Express')
ws2.cell(row=2, column=3, value='1002')
ws2.cell(row=2, column=4, value='701')
ws2.cell(row=2, column=5, value='NL E-Express_PKG')
wb2.save('test_tt_mapping.xlsx')
print('✓ test_tt_mapping.xlsx created')

# Create test_rate_card.pdf
doc = fitz.open()
page = doc.new_page()
page.insert_text((50,50), 'UPS Rate Card Test')
page.insert_text((50,100), 'Netherlands 2025')
doc.save('test_rate_card.pdf')
doc.close()
print('✓ test_rate_card.pdf created')
