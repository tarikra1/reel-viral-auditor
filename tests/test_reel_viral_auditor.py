import json
from reel_viral_auditor import __version__
from reel_viral_auditor.cli import main as cli_main


def test_cli_info_json(capsys):
    rc = cli_main(["--info-json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["package"] == "reel-viral-auditor"
    assert payload["version"] == __version__

from pathlib import Path
from reel_viral_auditor.scorecard import render_card


def test_render_diagnostic_scorecard_png(tmp_path: Path):
    out = tmp_path / "card.png"
    render_card({"viralReadiness": 88, "hookScore": 84, "verdict": "READY TO POST"}, out)
    assert out.is_file()
    assert out.stat().st_size > 8000
