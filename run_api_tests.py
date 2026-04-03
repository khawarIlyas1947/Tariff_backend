#!/usr/bin/env python
"""Comprehensive API Testing Suite - UPDATED"""
import requests
import json
from tabulate import tabulate

BASE_URL = "http://localhost:8000"
results = []

print("=" * 100)
print("API TESTING SUITE - STARTING".center(100))
print("=" * 100)

# TEST 1: Health Check
print("\n[TEST 1] Health Check")
try:
    r = requests.get(f"{BASE_URL}/health", timeout=5)
    status = "✓ PASS" if r.status_code == 200 else "✗ FAIL"
    results.append(["TEST 1", "Health Check", r.status_code, status, ""])
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()}")
except Exception as e:
    results.append(["TEST 1", "Health Check", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 2: Upload Template
print("\n[TEST 2] Upload Template")
try:
    with open('test_template.xlsx', 'rb') as tf, open('test_tt_mapping.xlsx', 'rb') as ttf:
        url = f"{BASE_URL}/api/v1/templates/"
        data = {
            'template_name': 'UPS NL Template',
            'email_address': 'test@samsung.com',
            'lss_id': 'LSS001',
            'counter_party': 'UPS01',
            'from_zone': 'NL-A',
            'direction': 'outbound',
            'billto_biz_unit_id': 'BIZ001',
            'billto_pay_id': 'PAY001',
            'overwrite_confirmed': False
        }
        files = {
            'template_file': tf,
            'tt_mapping_file': ttf
        }
        r = requests.post(url, data=data, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 201 else "✗ FAIL"
        resp_json = r.json()
        template_id = resp_json.get('template_id', 'N/A')
        results.append(["TEST 2", "Upload Template", r.status_code, status, f"id: {str(template_id)[:20]}"])
        print(f"Status: {r.status_code}")
        print(f"Template ID: {template_id}")
        if r.status_code == 201:
            print(f"✓ Created successfully")
        else:
            print(f"Error details: {resp_json}")
except Exception as e:
    results.append(["TEST 2", "Upload Template", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 3: List Templates
print("\n[TEST 3] List Templates")
try:
    r = requests.get(f"{BASE_URL}/api/v1/templates/", timeout=5)
    status = "✓ PASS" if r.status_code == 200 else "✗ FAIL"
    templates = r.json() if r.text else []
    count = len(templates) if isinstance(templates, list) else 0
    results.append(["TEST 3", "List Templates", r.status_code, status, f"Count: {count}"])
    print(f"Status: {r.status_code}")
    print(f"Templates count: {count}")
    if templates and isinstance(templates, list):
        print(f"✓ Returned list of {count} templates")
except Exception as e:
    results.append(["TEST 3", "List Templates", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 4: Duplicate Template (409 test)
print("\n[TEST 4] Duplicate Template (409 conflict)")
try:
    with open('test_template.xlsx', 'rb') as tf:
        url = f"{BASE_URL}/api/v1/templates/"
        data = {
            'template_name': 'UPS NL Template v2',
            'email_address': 'test@samsung.com',
            'lss_id': 'LSS001',
            'counter_party': 'UPS01',
            'from_zone': 'NL-A',
            'direction': 'outbound',
            'billto_biz_unit_id': 'BIZ001',
            'billto_pay_id': 'PAY001',
            'overwrite_confirmed': False
        }
        files = {
            'template_file': tf
        }
        r = requests.post(url, data=data, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 409 else "✗ FAIL"
        results.append(["TEST 4", "Duplicate Conflict", r.status_code, status, "Expected 409"])
        print(f"Status: {r.status_code}")
        if r.status_code == 409:
            print(f"✓ Correctly rejected duplicate")
        print(f"Response: {r.json()}")
except Exception as e:
    results.append(["TEST 4", "Duplicate Conflict", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 5: Vision Extract (PDF to Image)
print("\n[TEST 5] Vision Extract")
try:
    with open('test_rate_card.pdf', 'rb') as pf:
        url = f"{BASE_URL}/api/v1/vision/extract"
        files = {'file': pf}
        r = requests.post(url, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 200 else "✗ FAIL"
        resp_json = r.json()
        results.append(["TEST 5", "Vision Extract", r.status_code, status, f"pages: {resp_json.get('total_pages')}"])
        print(f"Status: {r.status_code}")
        print(f"✓ Response: {json.dumps(resp_json, indent=2)}")
except Exception as e:
    results.append(["TEST 5", "Vision Extract", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 6: Transform (Create Job)
print("\n[TEST 6] Transform (Create Job)")
job_id_saved = None
try:
    with open('test_rate_card.pdf', 'rb') as pf:
        url = f"{BASE_URL}/api/v1/transform/"
        data = {
            'lss_id': 'LSS002',
            'counter_party': 'FDX01',
            'from_zone': 'US-CA',
            'billto_biz_unit_id': 'BIZ002',
            'billto_pay_id': 'PAY002',
            'direction': 'inbound',
            'biz_type': 'EX',
            'service_id': 'ROAD',
            'bill_pay_ccd': 'AP',
            'email_address': 'test@fedex.com',
            'transport_type': 'TRUCK'
        }
        files = {'rate_card_file': pf}
        r = requests.post(url, data=data, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 202 else "✗ FAIL"
        resp_json = r.json() if r.text else {}
        job_id = resp_json.get('job_id', None)
        job_id_saved = job_id
        results.append(["TEST 6", "Transform/Job", r.status_code, status, f"job_id: {str(job_id)[:20] if job_id else 'N/A'}"])
        print(f"Status: {r.status_code}")
        if r.status_code == 202:
            print(f"✓ Job created: {job_id}")
            # Save job_id for TEST 7
            with open('.test_job_id', 'w') as f:
                f.write(str(job_id))
        else:
            print(f"Error: {resp_json}")
except Exception as e:
    results.append(["TEST 6", "Transform/Job", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 7: Job Polling
print("\n[TEST 7] Job Polling")
try:
    if not job_id_saved:
        with open('.test_job_id', 'r') as f:
            job_id = f.read().strip()
    else:
        job_id = job_id_saved
    
    if job_id and job_id != 'None':
        r = requests.get(f"{BASE_URL}/api/v1/jobs/{job_id}", timeout=5)
        status = "✓ PASS" if r.status_code == 200 else "✗ FAIL"
        resp_json = r.json() if r.text else {}
        results.append(["TEST 7", "Job Polling", r.status_code, status, f"status: {resp_json.get('status')}"])
        print(f"Status: {r.status_code}")
        print(f"✓ Job Status: {resp_json.get('status')}")
    else:
        print("Skipped: No valid job_id from TEST 6")
        results.append(["TEST 7", "Job Polling", "SKIP", "⊘ SKIP", "No job_id available"])
except Exception as e:
    results.append(["TEST 7", "Job Polling", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 8A: Validation Error - counter_party length
print("\n[TEST 8A] Validation Error - counter_party too long")
try:
    with open('test_template.xlsx', 'rb') as tf:
        url = f"{BASE_URL}/api/v1/templates/"
        data = {
            'template_name': 'Test',
            'email_address': 'test@samsung.com',
            'lss_id': 'LSS999',
            'counter_party': 'TOOLONGVALUE',
            'from_zone': 'ZZ-Z',
            'direction': 'outbound',
            'billto_biz_unit_id': 'BIZ001',
            'billto_pay_id': 'PAY001',
        }
        files = {'template_file': tf}
        r = requests.post(url, data=data, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 422 else "✗ FAIL"
        results.append(["TEST 8A", "Validation counter_party", r.status_code, status, "Expected 422"])
        print(f"Status: {r.status_code}")
        if r.status_code == 422:
            print(f"✓ Validation error caught correctly")
except Exception as e:
    results.append(["TEST 8A", "Validation counter_party", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# TEST 8B: Validation Error - invalid biz_type
print("\n[TEST 8B] Validation Error - invalid biz_type")
try:
    with open('test_rate_card.pdf', 'rb') as pf:
        url = f"{BASE_URL}/api/v1/transform/"
        data = {
            'lss_id': 'LSS999',
            'counter_party': 'TEST',
            'from_zone': 'ZZ-Z',
            'billto_biz_unit_id': 'BIZ001',
            'billto_pay_id': 'PAY001',
            'direction': 'outbound',
            'biz_type': 'INVALID',
            'service_id': 'ROAD',
            'bill_pay_ccd': 'AP',
            'email_address': 'test@test.com',
            'transport_type': 'TRUCK'
        }
        files = {'rate_card_file': pf}
        r = requests.post(url, data=data, files=files, timeout=10)
        status = "✓ PASS" if r.status_code == 422 else "✗ FAIL"
        results.append(["TEST 8B", "Validation biz_type", r.status_code, status, "Expected 422"])
        print(f"Status: {r.status_code}")
        if r.status_code == 422:
            print(f"✓ Validation error caught correctly") 
except Exception as e:
    results.append(["TEST 8B", "Validation biz_type", "ERROR", "✗ FAIL", str(e)[:50]])
    print(f"Error: {e}")

# Summary Report
print("\n" + "=" * 100)
print("TEST SUMMARY REPORT".center(100))
print("=" * 100)
table_data = results
headers = ["Test #", "Endpoint", "Status Code", "Result", "Details"]
print(tabulate(table_data, headers=headers, tablefmt="grid"))

# Count passed/failed
passed = sum(1 for r in results if "✓" in r[3])
failed = sum(1 for r in results if "✗" in r[3])
skipped = sum(1 for r in results if "⊘" in r[3])
print(f"\nTotal: {len(results)} | Passed: {passed} | Failed: {failed} | Skipped: {skipped}")
print("=" * 100)
