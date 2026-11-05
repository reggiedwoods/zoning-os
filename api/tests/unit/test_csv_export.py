import csv
import io

import pytest

from app.ingest.csv_export import CsvExportError, load_csv_export

pytestmark = pytest.mark.unit
URL = "https://library.municode.com/MA/Boston/codes/Redevelopment_Authority?nodeId="


def _csv(
    rows: list[tuple[str, str, str, str]], header: tuple[str, ...] | None = None
) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(header or ("Url", "NodeId", "Title", "Subtitle", "Content"))
    for node, title, subtitle, content in rows:
        writer.writerow((URL + node, node, title, subtitle, content))
    return ("﻿" + out.getvalue()).encode()


def test_csv_export_skips_truncated_and_empty_rows() -> None:
    export = load_csv_export(
        _csv(
            [
                ("ART2", "ARTICLE 2", "DEFINITIONS", ""),
                ("ART2_S2-0", "Section 2-0.", "", "____________"),
                (
                    "ART2_S2-1",
                    "Section 2-1.",
                    "Definitions.",
                    "Content is too large for cell.",
                ),
                ("ART6_S6-2", "Section 6-2.", "Appeal.", "An  appeal\n   is filed."),
            ]
        )
    )
    assert export.skipped_nodes == ["ART2", "ART2_S2-0", "ART2_S2-1"]
    assert [page.text for page in export.pages] == ["An appeal is filed."]
    assert export.pages[0].page_number == 1


@pytest.mark.parametrize(
    ("node", "title", "section_id"),
    [
        ("ART6_S6-2", "Section 6-2.", "6-2"),
        ("ART6_S6-3A", "Section 6-3A.", "6-3A"),
        ("ENABLING_ACTCH665AC1956_S1", "SECTION 1", "EA-1"),
        ("ART39", "ARTICLE 39", "Art. 39"),
        ("SUHITA", "SUPPLEMENT TABLE", None),
    ],
)
def test_csv_section_ids_from_titles(
    node: str, title: str, section_id: str | None
) -> None:
    export = load_csv_export(_csv([(node, title, "Sub", "Body text.")]))
    assert export.pages[0].section_id == section_id


def test_csv_citation_carries_source_url() -> None:
    export = load_csv_export(_csv([("ART6_S6-2", "Section 6-2.", "Appeal.", "Body.")]))
    assert export.pages[0].source_url == URL + "ART6_S6-2"
    assert export.pages[0].label == "Section 6-2. Appeal."


def test_csv_content_kept_as_text() -> None:
    export = load_csv_export(_csv([("ART8", "Section 8-3.", "", "=SUM(A1) +cmd @x")]))
    assert export.pages[0].text == "=SUM(A1) +cmd @x"


def test_csv_export_rejects_bad_header() -> None:
    with pytest.raises(CsvExportError, match="missing columns: Content"):
        load_csv_export(_csv([], header=("Url", "NodeId", "Title", "Subtitle")))


def test_csv_export_rejects_non_utf8() -> None:
    with pytest.raises(CsvExportError, match="UTF-8"):
        load_csv_export(b"\xff\xfe\x00bad")
