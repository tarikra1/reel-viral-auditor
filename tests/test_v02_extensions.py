from reel_viral_auditor.v2_extensions import score_retention_telemetry


def test_retention_rubric_scoring():
    strong = score_retention_telemetry(speech_start_ms=120, dead_air_sec=0.0, duration_sec=18.0, cut_count=8, integrated_lufs=-14.2)
    assert strong["viralReadiness"] >= 90
    assert strong["verdict"] == "READY TO POST"

    weak = score_retention_telemetry(speech_start_ms=950, dead_air_sec=2.4, duration_sec=24.0, cut_count=1, integrated_lufs=-22.0)
    assert weak["viralReadiness"] < 60
    assert len(weak["topFixes"]) >= 3
