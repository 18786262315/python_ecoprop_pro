"""Project Word 转 PDF 的转换结果校验测试。"""

from pathlib import Path
from types import SimpleNamespace

import modules.Project as Project


def test_convert_word_to_pdf_uses_temp_output_and_checks_result(
    tmp_path, monkeypatch
):
    input_path = tmp_path / "sample.docx"
    input_path.write_bytes(b"test docx")

    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        output_dir = Path(command[command.index("--outdir") + 1])
        generated = output_dir / f"{Path(command[-1]).stem}.pdf"
        generated.write_bytes(b"%PDF-test")
        return SimpleNamespace(returncode=0, stdout="converted", stderr="")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        Project.shutil,
        "which",
        lambda executable: (
            "/usr/bin/soffice" if executable == "soffice" else None
        ),
    )
    monkeypatch.setattr(Project.subprocess, "run", fake_run)

    result = Project.convert_word_to_pdf("sample.docx")

    assert result == str(tmp_path / "sample.pdf")
    assert Path(result).read_bytes() == b"%PDF-test"
    assert command_has_unique_profile(commands[0])


def test_convert_word_to_pdf_returns_none_when_pdf_is_not_created(
    tmp_path, monkeypatch
):
    input_path = tmp_path / "sample.docx"
    input_path.write_bytes(b"test docx")

    monkeypatch.setattr(
        Project.shutil,
        "which",
        lambda executable: (
            "/usr/bin/soffice" if executable == "soffice" else None
        ),
    )
    monkeypatch.setattr(
        Project.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="no output",
            stderr="",
        ),
    )

    result = Project.convert_word_to_pdf(str(input_path))

    assert result is None
    assert not (tmp_path / "sample.pdf").exists()


def command_has_unique_profile(command):
    return any(
        argument.startswith("-env:UserInstallation=file:")
        for argument in command
    )
