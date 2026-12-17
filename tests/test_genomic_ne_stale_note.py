"""The "Ne from an earlier BEAST run" caveat must follow the backend's flag.

The backend marks a stale Ne curve with ``products["ne_stale"] = True``
(common/data_sources.py, _attach_ne_products). renderNePanel used to test a
``ne_stale_note`` key that nothing produces, so the note was always hidden,
and it cleared the text engine.js translates from
``data-i18n="ui.genomic.ne_stale_note"``. These guards read the files as
text, like the other asset checks.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GENOMIC = REPO / "Scripts" / "assets" / "genomic.js"
DATA_SOURCES = REPO / "Scripts" / "common" / "data_sources.py"


def _render_ne_panel() -> str:
    js = GENOMIC.read_text(encoding="utf-8")
    start = js.index("function renderNePanel(genomic)")
    end = js.index("var sg = genomic.skygrid", start)
    return js[start:end]


def test_backend_sets_the_flag_the_page_reads():
    backend = DATA_SOURCES.read_text(encoding="utf-8")
    assert 'products["ne_stale"] = True' in backend
    panel = _render_ne_panel()
    assert re.search(r"genomic\.ne_stale\b(?!_)", panel), (
        "renderNePanel must show the note from genomic.ne_stale, the key "
        "_attach_ne_products sets"
    )
    assert "ne_stale_note" not in panel, (
        "genomic.ne_stale_note is never produced; reading it hides the note"
    )


def test_note_keeps_its_translated_text():
    # engine.js fills the element from its data-i18n key on every language
    # switch; writing textContent here would blank it or pin one language.
    assert "noteEl.textContent" not in _render_ne_panel()
