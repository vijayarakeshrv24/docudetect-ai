
from pypdf import PdfReader
from io import BytesIO


def extract_pdf_text(file_content: bytes):
    """
    Extract text from a PDF page by page.
    """

    pdf = PdfReader(BytesIO(file_content))

    extracted_pages = []

    for page_number, page in enumerate(pdf.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            extracted_pages.append({
                "page_number": page_number,
                "text": text.strip()
            })

    return extracted_pages
