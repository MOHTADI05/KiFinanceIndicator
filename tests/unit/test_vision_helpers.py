import io

from PIL import Image

from app.schemas.vision import AxisLabel, LevelCandidate, VisionChartResult
from app.services.axis_calibration import calibrate_levels, needs_confirmation
from app.services.image_ops import detect_mime, prepare_upload


def test_prepare_png() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), color=(10, 20, 30)).save(buf, format="PNG")
    data = buf.getvalue()
    assert detect_mime(data) == "image/png"
    prepared = prepare_upload(data, max_bytes=1_000_000)
    assert prepared.width == 40
    assert prepared.mime in {"image/png", "image/jpeg"}


def test_reject_bad_magic() -> None:
    try:
        prepare_upload(b"not-an-image", max_bytes=1000)
        assert False
    except ValueError as exc:
        assert "unsupported" in str(exc)


def test_calibrate_and_confirm() -> None:
    vision = VisionChartResult(
        symbol="BTCUSDT",
        symbol_confidence=0.9,
        timeframe="1h",
        timeframe_confidence=0.4,
        price_axis_labels=[
            AxisLabel(text="100", price=100, pixel_y=0),
            AxisLabel(text="200", price=200, pixel_y=100),
        ],
        level_candidates=[LevelCandidate(kind="support", pixel_y=50)],
        requires_confirmation=False,
    )
    levels = calibrate_levels(vision)
    assert levels[0].status == "ok"
    assert abs(levels[0].price - 150) < 1e-6
    assert needs_confirmation(vision) is True  # low timeframe confidence
