#!/usr/bin/env python
from io import BytesIO

import pytest

from docling_parse.pdf_parser import DoclingPdfParser, PdfPasswordError

USER_PASSWORD_PDF = "tests/data/encrypted/user_password_aes256.pdf"
OWNER_ONLY_PDF = "tests/data/encrypted/owner_password_only.pdf"
UNENCRYPTED_PDF = "tests/data/regression/font_01.pdf"

USER_PASSWORD = "secret"
OWNER_PASSWORD = "owner"


def _text(pdf_doc):
    page = pdf_doc.get_page(1)
    return " ".join(cell.text for cell in page.textline_cells)


def _reference_text():
    return _text(DoclingPdfParser().load(UNENCRYPTED_PDF))


def test_user_password_from_path():
    pdf_doc = DoclingPdfParser().load(USER_PASSWORD_PDF, password=USER_PASSWORD)
    assert pdf_doc.number_of_pages() == 1
    assert _text(pdf_doc) == _reference_text()


def test_owner_password_opens_user_protected_file():
    pdf_doc = DoclingPdfParser().load(USER_PASSWORD_PDF, password=OWNER_PASSWORD)
    assert _text(pdf_doc) == _reference_text()


def test_user_password_from_bytesio():
    with open(USER_PASSWORD_PDF, "rb") as fr:
        data = BytesIO(fr.read())

    pdf_doc = DoclingPdfParser().load(data, password=USER_PASSWORD)
    assert _text(pdf_doc) == _reference_text()


@pytest.mark.parametrize("password", [None, "", "wrong"])
def test_missing_or_wrong_password_raises(password):
    parser = DoclingPdfParser()

    with pytest.raises(PdfPasswordError):
        parser.load(USER_PASSWORD_PDF, password=password)

    with open(USER_PASSWORD_PDF, "rb") as fr:
        data = BytesIO(fr.read())
    with pytest.raises(PdfPasswordError):
        parser.load(data, password=password)

    # a failed load must not leave a half-loaded document behind
    assert parser.list_loaded_keys() == []


def test_password_error_is_runtime_error():
    assert issubclass(PdfPasswordError, RuntimeError)


def test_owner_password_only_needs_no_password():
    pdf_doc = DoclingPdfParser().load(OWNER_ONLY_PDF)
    assert _text(pdf_doc) == _reference_text()


def test_password_ignored_for_unencrypted_file():
    pdf_doc = DoclingPdfParser().load(UNENCRYPTED_PDF, password="anything")
    assert _text(pdf_doc) == _reference_text()


def test_unreadable_file_raises_runtime_error(tmp_path):
    bogus = tmp_path / "not_a_pdf.pdf"
    bogus.write_bytes(b"this is not a pdf")

    parser = DoclingPdfParser()
    with pytest.raises(RuntimeError):
        parser.load(bogus)
    assert parser.list_loaded_keys() == []
