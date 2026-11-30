"""Build smoke test: every page exists, every metric carries "Sample data", downloads exist."""

import re
import struct

import pytest

from chc.report import PAGES, build_site, money

METRIC_BLOCK = re.compile(r'<figure class="metric" data-metric="[^"]+">(.*?)</figure>', re.S)


@pytest.fixture(scope="module")
def site(generated, settings, tmp_path_factory):
    """Build the site once from the generated demo data."""
    site_dir = tmp_path_factory.mktemp("site")
    build_site(generated[0], site_dir, settings)
    return site_dir


def test_every_page_is_built(site):
    for href in PAGES:
        html = (site / href).read_text()
        assert "<title>" in html
        assert "Bayline Loop" in html


@pytest.mark.parametrize("href", list(PAGES))
def test_every_metric_has_sample_data_label(site, href):
    html = (site / href).read_text()
    blocks = METRIC_BLOCK.findall(html)
    assert len(blocks) == html.count("data-metric=")
    for block in blocks:
        assert "Sample data" in block


def test_metric_pages_have_metrics(site):
    for href in PAGES:
        if href != "methodology.html":
            assert "data-metric=" in (site / href).read_text(), href


def test_downloads_and_assets_exist(site):
    for name in (
        "fixes.csv",
        "merge_candidates.csv",
        "needs_owner_review.csv",
        "issues.csv",
        "reconciliation.csv",
    ):
        assert (site / "downloads" / name).stat().st_size > 0
    assert (site / "assets" / "style.css").exists()
    assert (site / "assets" / "app.js").exists()


def test_chart_js_is_pinned_with_integrity(site):
    html = (site / "index.html").read_text()
    assert re.search(r'chart\.js@\d+\.\d+\.\d+/dist/chart\.umd\.min\.js" integrity="sha384-', html)


def test_methodology_links_to_every_sql_file(site):
    html = (site / "methodology.html").read_text()
    for path in (
        "checks/h01_duplicate_contacts.sql",
        "checks/h09_utm_governance.sql",
        "pipeline/forecast_by_team.sql",
        "attribution/first_last_touch.sql",
        "recon/reconciliation.sql",
        "macros.sql",
    ):
        assert f"/blob/main/sql/{path}" in html


def test_money_format():
    assert money(1234.5) == "$1,234"
    assert money(-50) == "-$50"
    assert money(None) == "-"


OG_IMAGE = "https://latin-guru.github.io/crm-health-check/assets/og-image.png"
OG_ALT = (
    "CRM Health Check. CRM hygiene, CRM-vs-billing ARR reconciliation, "
    "forecast and attribution for Bayline Loop, a fictional company. "
    "Built by Kevin Gaviria."
)


def _png_ihdr(path):
    """Return width, height and color type from a PNG IHDR chunk."""
    data = path.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert data[12:16] == b"IHDR"
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]


def test_open_graph_preview_is_deployed_with_the_site(site):
    """Link previews need absolute tags plus the 1200x627 image Pages will serve."""
    image = site / "assets" / "og-image.png"
    width, height, color_type = _png_ihdr(image)
    assert (width, height) == (1200, 627)
    assert color_type == 2  # truecolor, no alpha; transparent PNGs preview as a gray box
    assert image.stat().st_size < 300 * 1024

    index = (site / "index.html").read_text()
    assert 'property="og:url" content="https://latin-guru.github.io/crm-health-check/"' in index
    subpage = (site / "data-health.html").read_text()
    assert (
        'property="og:url" content="https://latin-guru.github.io/crm-health-check/data-health.html"'
        in subpage
    )
    for href in PAGES:
        html = (site / href).read_text()
        for snippet in (
            'property="og:type" content="website"',
            'property="og:title" content="CRM Health Check"',
            'property="og:description" content="CRM data health, pipeline, attribution and '
            'CRM-vs-billing reconciliation for Bayline Loop, a fictional company. Sample data."',
            f'property="og:image" content="{OG_IMAGE}"',
            'property="og:image:width" content="1200"',
            'property="og:image:height" content="627"',
            f'property="og:image:alt" content="{OG_ALT}"',
            'name="twitter:card" content="summary_large_image"',
            f'name="twitter:image" content="{OG_IMAGE}"',
        ):
            assert snippet in html, (href, snippet)
