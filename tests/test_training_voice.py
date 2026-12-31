"""Bấm-để-nói của buồng Huấn luyện ATC: `POST /api/training/clearance/listen`.

Phần *nghe* (Whisper) đã có `tests/test_stt.py` lo, và nó tự bỏ qua khi chưa
tải mô hình. Tệp này kiểm phần mà bộ kia KHÔNG chạm tới, và cũng là phần dễ sai
nhất:

  * route có tồn tại, có chắn đăng nhập, có đòi đúng quyền;
  * âm thanh thiếu / quá to bị chặn TRƯỚC khi đụng tới mô hình;
  * phiên âm xong thì phân tích bằng **phiên huấn luyện**, không phải bằng
    proxy FTS — đây là chỗ sai thì mọi thứ vẫn "chạy" mà kết quả vô nghĩa;
  * bản phiên âm được đính kèm, để giao diện phân biệt được "máy nghe nhầm"
    với "học viên nói sai".

Mô hình Whisper được thay bằng bản giả, nên bộ test này chạy ở mọi máy.
"""

from __future__ import annotations

import io
import json

import pytest

from tests.test_training import _ACDATA, _auth  # noqa: F401  (dùng lại fixture)
from tests.test_training import client, fake_client, session  # noqa: F401


class _PhienAmGia:
    """Thay cho `TranscriptResult` của `WebATM/stt`."""

    def __init__(self, text: str, confidence: float = 0.93) -> None:
        self.text = text
        self.confidence = confidence
        self.duration_s = 2.4
        self.latency_s = 0.86

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "duration_s": self.duration_s,
            "latency_s": self.latency_s,
        }


def _gui(client, text_nghe_duoc: str | None, monkeypatch, vai: str = "analyst"):
    """Gọi route với một bản phiên âm đã định sẵn."""
    from WebATM.server import voice_intake

    if text_nghe_duoc is not None:
        monkeypatch.setattr(
            voice_intake, "stt_transcribe", lambda data: _PhienAmGia(text_nghe_duoc)
        )
    return client.post(
        "/api/training/clearance/listen",
        data={"audio": (io.BytesIO(b"\x1a\x45\xdf\xa3" + b"0" * 4096), "noi.webm")},
        content_type="multipart/form-data",
        headers=_auth(vai),
    )


def test_route_doi_dang_nhap(client):
    assert client.post("/api/training/clearance/listen").status_code == 401


def test_vai_demo_bi_chan(client):
    """`demo` không có `simulation.read` — chặn trước khi chạm tới micro."""
    response = client.post(
        "/api/training/clearance/listen",
        data={"audio": (io.BytesIO(b"x" * 64), "a.webm")},
        content_type="multipart/form-data",
        headers=_auth("demo"),
    )
    assert response.status_code == 403


def test_thieu_am_thanh_bi_chan_truoc_khi_goi_mo_hinh(client, monkeypatch):
    """Không gửi gì thì trả 400 có MÃ đọc được, không phải 500 trống rỗng.

    Và quan trọng hơn: KHÔNG được gọi tới mô hình. Nạp Whisper mất vài giây và
    vài trăm MB; để một request rỗng kích hoạt nó là tự mở một đường làm nghẽn
    máy chủ.
    """
    from WebATM.server import voice_intake

    da_goi = []
    monkeypatch.setattr(
        voice_intake, "stt_transcribe", lambda data: da_goi.append(1) or _PhienAmGia("")
    )

    response = client.post(
        "/api/training/clearance/listen",
        data={},
        content_type="multipart/form-data",
        headers=_auth("analyst"),
    )
    assert response.status_code == 400
    assert response.get_json()["code"] == "stt_audio_missing"
    assert da_goi == [], "mô hình bị gọi dù không có âm thanh nào"


def test_am_thanh_qua_to_bi_chan(client, monkeypatch):
    from WebATM.server import voice_intake

    da_goi = []
    monkeypatch.setattr(
        voice_intake, "stt_transcribe", lambda data: da_goi.append(1) or _PhienAmGia("")
    )
    qua_to = b"0" * (voice_intake.MAX_AUDIO_BYTES + 1)

    response = client.post(
        "/api/training/clearance/listen",
        data={"audio": (io.BytesIO(qua_to), "to.webm")},
        content_type="multipart/form-data",
        headers=_auth("analyst"),
    )
    assert response.status_code == 413
    assert response.get_json()["code"] == "stt_audio_too_large"
    assert da_goi == []


def test_nghe_duoc_nhung_khong_ra_chu(client, monkeypatch):
    """Thu thành công mà im lặng là KẾT QUẢ HỢP LỆ, không phải lỗi.

    Trả 200 kèm lời khuyên cụ thể. Trả 4xx ở đây sẽ làm giao diện hiện "lỗi hệ
    thống" cho một người chỉ nói hụt hơi.
    """
    response = _gui(client, "   ", monkeypatch)
    assert response.status_code == 200
    body = response.get_json()
    assert body["commands"] == []
    assert body["issues"][0]["code"] == "stt_empty"
    assert body["transcript"]["text"] == "   "


def test_noi_duoc_thi_hieu_bang_PHIEN_HUAN_LUYEN(client, monkeypatch):
    """Mấu chốt: phân tích trên tàu bay của node TẬP, không phải proxy FTS.

    `HVN101` chỉ tồn tại trong phiên huấn luyện giả. Nếu route lỡ đi qua
    `/api/nlu/*` thì phiên âm vẫn đúng nhưng số hiệu sẽ "không tìm thấy" —
    một lỗi im lặng, vì phần nghe hoạt động hoàn hảo.
    """
    response = _gui(client, "HVN101 turn left heading 234", monkeypatch)
    assert response.status_code == 200
    body = response.get_json()
    assert body["commands"], "không hiểu được câu nói trong phiên huấn luyện"
    assert body["commands"][0]["engine_command"] == "HDG HVN101 234"
    assert body["confirmation_token"], "thiếu phiếu xác nhận"


def test_noi_xong_van_CHUA_phat_lenh_nao(client, monkeypatch, fake_client):
    """Giọng nói KHÔNG phải đường tắt: vẫn phải đọc lại rồi bấm xác nhận."""
    truoc = list(fake_client.sent)
    response = _gui(client, "HVN101 turn left heading 234", monkeypatch)
    assert response.status_code == 200
    assert fake_client.sent == truoc, "đã phát lệnh khi mới chỉ NÓI"


def test_ban_phien_am_duoc_dinh_kem(client, monkeypatch):
    """Giao diện phải phân biệt được 'máy nghe nhầm' với 'nói sai cú pháp'."""
    response = _gui(client, "HVN101 turn left heading 234", monkeypatch)
    tr = response.get_json()["transcript"]
    assert tr["text"] == "HVN101 turn left heading 234"
    assert 0.0 <= tr["confidence"] <= 1.0
    assert tr["duration_s"] > 0


def test_cung_mot_cau_thi_noi_va_go_ra_cung_ket_qua(client, monkeypatch):
    """Hai lối nhập chỉ khác ở đầu vào; phần hiểu phải trùng khít.

    Lệch nhau nghĩa là có hai đường phân tích song song, và sớm muộn chúng sẽ
    lệch tiếp.
    """
    cau = "HVN101 descend flight level 200"
    noi = _gui(client, cau, monkeypatch).get_json()
    go = client.post(
        "/api/training/clearance/parse",
        json={"text": cau},
        headers=_auth("analyst"),
    ).get_json()

    bo = lambda d: {k: v for k, v in d.items()
                    if k not in ("transcript", "confirmation_token", "expires_at")}
    assert bo(noi) == bo(go)
