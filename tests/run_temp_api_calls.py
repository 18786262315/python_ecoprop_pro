"""调用部署后的 PDF 接口，验证 tmp.docx 模板生成功能。"""

import os
import sys
from pathlib import Path

import requests


BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:7777").rstrip("/")
PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_CASES = [
    {
        "name": "单个买方",
        "tmp_path": "temp/tmp.docx",
        "doc_path": "temp/api_test_1.pdf",
        "data": {
            "signDate": "03 December 2026",
            "buyerList": "1. ZHANG SAN",
            "unitName": "#01-01",
            "buyerName1": "ZHANG SAN",
            "nricPassport1": "S1234567A",
            "img1": "file/test1.jpg",
            "img2": "file/test1.jpg",
        },
    },
    {
        "name": "多个买方",
        "tmp_path": "temp/tmp.docx",
        "doc_path": "temp/api_test_2.pdf",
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
            "img1": "file/test1.jpg",
            "img2": "file/test1.jpg",
        },
    },
    {
        "name": "中文数据",
        "tmp_path": "temp/tmp.docx",
        "doc_path": "temp/api_test_3.pdf",
        "data": {
            "signDate": "2026年12月3日",
            "buyerList": [
                {"num": "1.", "buyerName": "张三"},
                {"num": "2.", "buyerName": "李四"},
            ],
            "unitName": "#12-34",
            "buyerName1": "张三",
            "buyerName2": "李四",
            "nricPassport1": "S9876543C",
            "nricPassport2": "S8765432D",
            "img1": "file/test1.jpg",
            "img2": "file/test1.jpg",
        },
    },
]


def main():
    failed = 0

    for index, case in enumerate(TEST_CASES, 1):
        payload = {
            "tmp_path": case["tmp_path"],
            "doc_path": case["doc_path"],
            "data": case["data"],
        }

        try:
            response = requests.post(
                f"{BASE_URL}/temp/word_to_pdf",
                json=payload,
                timeout=60,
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

        pdf_path = PROJECT_ROOT / case["doc_path"]
        pdf_ok = pdf_path.is_file() and pdf_path.stat().st_size > 0

        if response.status_code == 200 and body.get("code") == 200 and pdf_ok:
            print(
                f"[PASS] {index}. {case['name']}: "
                f"{pdf_path} ({pdf_path.stat().st_size} bytes)"
            )
        else:
            print(
                f"[FAIL] {index}. {case['name']}: "
                f"HTTP={response.status_code}, body={body}, pdf_ok={pdf_ok}"
            )
            failed += 1

    print(f"\n结果: {len(TEST_CASES) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
