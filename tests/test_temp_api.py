"""模块 Temp 的接口测试。

请求体参数：
- tmp_path: 模板文件路径
- doc_path: 输出文件路径
- excluded_fields: 不替换的模板字段，可选
- data: 模板填充数据，可选（但 Word 转 PDF 接口要求不能为空）
"""

from unittest.mock import Mock

import pytest
from docx import Document
from docx.shared import RGBColor
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from modules import Temp
from modules.Temp.comm import TemplateLoopProcessor


app = FastAPI()
app.include_router(Temp.router)
client = TestClient(app)


class FakeWordTemplateFiller:
    """记录接口传给 WordTemplateFiller 的参数和调用顺序。"""

    fill = Mock()
    save = Mock()
    save_pdf = Mock()

    def __init__(self, template_path):
        self.template_path = template_path


@pytest.fixture(autouse=True)
def reset_fake_filler():
    FakeWordTemplateFiller.fill.reset_mock()
    FakeWordTemplateFiller.save.reset_mock()
    FakeWordTemplateFiller.save_pdf.reset_mock()


def test_person_model_has_optional_defaults():
    person = Temp.Person(tmp_path="template.docx", doc_path="output.docx")

    assert person.excluded_fields == []
    assert person.data == {}


@pytest.mark.parametrize(
    ("payload", "expected_message"),
    [
        (
            {
                "tmp_path": "",
                "doc_path": "output.pdf",
                "data": {"name": "张三"},
            },
            "请上传模板文件",
        ),
        (
            {
                "tmp_path": "template.docx",
                "doc_path": "",
                "data": {"name": "张三"},
            },
            "请上传生成文件路径",
        ),
        (
            {
                "tmp_path": "template.docx",
                "doc_path": "output.pdf",
                "data": {},
            },
            "请上传填充数据",
        ),
    ],
)
def test_word_to_pdf_rejects_empty_required_values(payload, expected_message):
    response = client.post("/temp/word_to_pdf", json=payload)

    assert response.status_code == 200
    assert response.json() == {"code": 400, "msg": expected_message}


def test_word_to_pdf_fills_document_and_saves_pdf(monkeypatch):
    monkeypatch.setattr(Temp, "WordTemplateFiller", FakeWordTemplateFiller)
    payload = {
        "tmp_path": "template.docx",
        "doc_path": "output.pdf",
        "excluded_fields": ["signature"],
        "data": {"name": "张三", "signature": "保留占位符"},
    }

    response = client.post("/temp/word_to_pdf", json=payload)

    assert response.status_code == 200
    assert response.json() == {
        "code": 200,
        "msg": "Word模板填充完成,并成功转换PDF",
        "data": "output.pdf",
    }
    FakeWordTemplateFiller.fill.assert_called_once_with(
        {"name": "张三", "signature": "保留占位符"},
        ["signature"],
    )
    FakeWordTemplateFiller.save_pdf.assert_called_once_with("output.pdf")
    FakeWordTemplateFiller.save.assert_not_called()


def test_word_to_word_fills_document_and_saves_docx(monkeypatch):
    monkeypatch.setattr(Temp, "WordTemplateFiller", FakeWordTemplateFiller)
    payload = {
        "tmp_path": "template.docx",
        "doc_path": "output.docx",
        "data": {"company": "示例公司"},
    }

    response = client.post("/temp/word_to_word", json=payload)

    assert response.status_code == 200
    assert response.json() == "word_to_pdf"
    FakeWordTemplateFiller.fill.assert_called_once_with(
        {"company": "示例公司"},
        [],
    )
    FakeWordTemplateFiller.save.assert_called_once_with("output.docx")
    FakeWordTemplateFiller.save_pdf.assert_not_called()


def test_html_to_pdf_uses_jinja2_and_saves_pdf(monkeypatch):
    html_filler = Mock()
    html_filler_class = Mock(return_value=html_filler)
    monkeypatch.setattr(Temp, "HtmlTemplateFiller", html_filler_class)
    payload = {
        "tmp_path": "template.html",
        "doc_path": "output.pdf",
        "excluded_fields": ["footer"],
        "data": {"title": "测试报告", "footer": "不替换"},
    }

    response = client.post("/temp/html_to_pdf", json=payload)

    assert response.status_code == 200
    assert response.json() == "word_to_pdf"
    html_filler_class.assert_called_once_with("template.html", use_jinja2=True)
    html_filler.fill.assert_called_once_with(
        {"title": "测试报告", "footer": "不替换"},
        ["footer"],
    )
    html_filler.save_pdf.assert_called_once_with("output.pdf")


def test_template_processor_formats_buyer_list():
    document = Document()
    paragraph = document.add_paragraph("{{buyerList}}")

    TemplateLoopProcessor().process(
        paragraph,
        {
            "buyerList": [
                {"num": "1.", "buyerName": "ZHANG SAN"},
                {"num": "2.", "buyerName": "LI SI"},
            ]
        },
    )

    assert paragraph.text == "1. ZHANG SAN\n2. LI SI"


def test_template_processor_preserves_paragraph_without_placeholders():
    document = Document()
    paragraph = document.add_paragraph()
    run = paragraph.add_run("原有格式内容")
    run.bold = True

    TemplateLoopProcessor().process(paragraph, {"name": "张三"})

    assert paragraph.text == "原有格式内容"
    assert paragraph.runs[0].bold is True


def test_template_processor_inserts_legacy_image_placeholder(tmp_path):
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (120, 80), "white").save(image_path)
    document = Document()
    paragraph = document.add_paragraph("{{img1}}")

    TemplateLoopProcessor().process(paragraph, {"img1": str(image_path)})

    assert paragraph.text == ""
    assert len(document.inline_shapes) == 1


def test_template_processor_writes_sign_placeholder_as_white_text():
    document = Document()
    paragraph = document.add_paragraph("{{Sign\u00a0Buyer1}}")

    TemplateLoopProcessor().process(paragraph, {})

    assert paragraph.text == "{{Sign\u00a0Buyer1}}"
    assert paragraph.runs[0].font.color.rgb == RGBColor(255, 255, 255)
