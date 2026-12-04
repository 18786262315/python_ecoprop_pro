"""调用 Make_Signature_File API，验证 DOCX 和 PDF 生成结果。"""

import os
import sys
from pathlib import Path

import requests


BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:7777").rstrip("/")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "/project/Make_Signature_File"

TEST_CASES = [
    {
        "name": "单个买方",
        "docPath": "temp/tmp.docx",
        "filepath": "temp/signature_api_test_1.docx",
        "data": {
            "signDate": "03 December 2026",
            "buyerList": [
                {"num": "1.", "buyerName": "ZHANG SAN"},
            ],
            "unitName": "#01-01",
            "buyerName1": "ZHANG SAN",
            "nricPassport1": "S1234567A",
        },
    },
    {
        "name": "多个买方",
        "docPath": "temp/tmp.docx",
        "filepath": "temp/signature_api_test_2.docx",
        "data": {
            "signDate": "03 December 2026",
            "buyerList": [
                {"num": "1.", "buyerName": "ALICE TAN"},
                {"num": "2.", "buyerName": "BENJAMIN LEE"},
            ],
            "unitName": "#08-18",
            "buyerName1": "ALICE TAN",
            "buyerName2": "BENJAMIN LEE",
            "nricPassport1": "S2233445A",
            "nricPassport2": "T5566778B",
        },
    },
    {
        "name": "中文数据",
        "docPath": "temp/tmp.docx",
        "filepath": "temp/signature_api_test_3.docx",
        "data": {
            "signDate": "2026年12月4日",
            "buyerList": [
                {"num": "1.", "buyerName": "张三"},
                {"num": "2.", "buyerName": "李四"},
            ],
            "unitName": "#12-34",
            "buyerName1": "张三",
            "buyerName2": "李四",
            "nricPassport1": "S9876543C",
            "nricPassport2": "S8765432D",
        },
    },
]


def resolve_path(path_value):
    path = Path(path_value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def main():
    failed = 0

    for index, case in enumerate(TEST_CASES, 1):
        docx_path = resolve_path(case["filepath"])
        pdf_path = docx_path.with_suffix(".pdf")
        docx_path.unlink(missing_ok=True)
        pdf_path.unlink(missing_ok=True)

        payload = {
            "docPath": case["docPath"],
            "filepath": case["filepath"],
            "data": case["data"],
        }

        try:
            response = requests.post(
                f"{BASE_URL}{ENDPOINT}",
                json=payload,
                timeout=120,
            )
        except requests.RequestException as exc:
            print(f"[FAIL] {index}. {case['name']}: {exc}")
            failed += 1
            continue

        try:
            body = response.json()
        except ValueError:
            print(
                f"[FAIL] {index}. {case['name']}: "
                f"HTTP={response.status_code}, "
                f"响应正文={response.text[:500]!r}"
            )
            failed += 1
            continue

        docx_ok = docx_path.is_file() and docx_path.stat().st_size > 0
        pdf_ok = pdf_path.is_file() and pdf_path.stat().st_size > 0
        api_ok = response.status_code == 200 and body.get("code") == "0"

        if api_ok and docx_ok and pdf_ok:
            print(
                f"[PASS] {index}. {case['name']}: "
                f"docx={docx_path.stat().st_size} bytes, "
                f"pdf={pdf_path.stat().st_size} bytes"
            )
        else:
            print(
                f"[FAIL] {index}. {case['name']}: "
                f"HTTP={response.status_code}, body={body}, "
                f"docx_ok={docx_ok}, pdf_ok={pdf_ok}"
            )
            failed += 1

    print(f"\n结果: {len(TEST_CASES) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
