import pypdfium2 as pdfium

from app.rag.chunker import PageText


def extract_pages(data: bytes) -> list[PageText]:
    """Text of every page, numbered from 1 as a PDF viewer shows them.

    Synchronous and CPU-bound: callers run it in a worker thread. Each page is closed
    after use, so memory stays bounded by one page.
    """
    document = pdfium.PdfDocument(data)
    try:
        pages = []
        for index in range(len(document)):
            page = document[index]
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_bounded()
            finally:
                textpage.close()
                page.close()
            pages.append(
                PageText(index + 1, text.replace("\r\n", "\n").replace("\r", "\n"))
            )
        return pages
    finally:
        document.close()
