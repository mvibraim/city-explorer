import subprocess
import sys
from datetime import date

from pypdf import PdfReader

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Museums",
    "Sunset spots",
    "Bars, parties, concerts and festivals",
    "Neighborhoods",
    "Soccer stadiums",
    "Practical tips",
]


def test_cli_writes_the_guide_pdf(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "city_explorer.cli", "Amsterdam"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    today = date.today()
    pdf = tmp_path / "guides" / f"amsterdam-{today.isoformat()}.pdf"
    assert pdf.exists()
    assert str(pdf.name) in result.stdout
    assert "- Soccer stadiums" in result.stdout

    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert text.lstrip().startswith("Amsterdam")
    assert f"{today.day} {today:%B %Y}" in text
    positions = [text.index(heading) for heading in HEADINGS]
    assert positions == sorted(positions)
    assert text.count("Nothing found for this section.") == len(HEADINGS)
