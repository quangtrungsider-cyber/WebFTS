"""Nhận âm thanh từ request rồi phiên âm — dùng chung cho mọi đường thoại.

Có HAI nơi cần đúng một việc này: trang Mô phỏng trực tiếp (`/api/nlu/listen`)
và buồng Huấn luyện ATC (`/api/training/clearance/listen`). Phần *nghe* giống
hệt nhau; chỉ phần *hiểu* là khác, vì hai nơi soi vào hai đàn tàu bay khác nhau
trên hai node khác nhau.

Tách ra đây thay vì để `training_api` nhập hàm `_`-riêng tư của `nlu_api`: khi
một mô-đun phải thò tay vào phần riêng tư của mô-đun khác, ranh giới giữa chúng
đã sai rồi, và bản sao thứ hai của mã đọc âm thanh sẽ lệch khỏi bản đầu ngay lần
sửa kế tiếp.

**Không** nhận base64 trong JSON. Gói âm thanh là nhị phân; nhét qua JSON chỉ
phình 33 % vô ích.
"""

from __future__ import annotations

from typing import Any

from flask import current_app, jsonify, request

from ..stt import MAX_AUDIO_BYTES, SttError
from ..stt import transcribe as stt_transcribe


def doc_am_thanh() -> tuple[bytes, str]:
    """Lấy dữ liệu âm thanh từ request. Trả `(bytes, tên_nguồn)`.

    Nhận hai kiểu gửi:

    * `multipart/form-data` với trường `audio` — đường chính của `MediaRecorder`;
    * thân request nhị phân thuần với `Content-Type: audio/...`.
    """
    upload = request.files.get("audio") or request.files.get("file")
    if upload is not None:
        return upload.read(), (upload.filename or "audio")
    return request.get_data(cache=False), request.content_type or "raw"


def phien_am_tu_request(nhat_ky_nhan: str) -> tuple[Any, tuple[Any, int] | None]:
    """Đọc âm thanh rồi phiên âm. Trả `(transcript, phản_hồi_lỗi)`.

    Đúng một trong hai vế có giá trị. Bên gọi chỉ cần::

        transcript, loi = phien_am_tu_request("training")
        if loi:
            return loi

    `nhat_ky_nhan` chỉ đi vào nhật ký máy chủ để phân biệt hai đường gọi khi đọc
    log, không ảnh hưởng kết quả.

    Thiếu thư viện, thiếu mô hình, âm thanh hỏng — ĐỀU là trạng thái hợp lệ và
    trả về lý do đọc được (`SttError.to_dict()`), không phải "lỗi hệ thống".
    Người dùng chưa tải mô hình Whisper cần thấy đúng câu đó chứ không phải một
    mã 500 trống rỗng.
    """
    data, source = doc_am_thanh()
    if not data:
        return None, (
            jsonify(
                {
                    "error": "Không nhận được dữ liệu âm thanh."
                    " Gửi multipart trường 'audio' hoặc thân request nhị phân.",
                    "code": "stt_audio_missing",
                }
            ),
            400,
        )
    if len(data) > MAX_AUDIO_BYTES:
        return None, (
            jsonify(
                {
                    "error": f"Gói âm thanh {len(data) / 1e6:.1f} MB vượt trần"
                    f" {MAX_AUDIO_BYTES / 1e6:.0f} MB.",
                    "code": "stt_audio_too_large",
                }
            ),
            413,
        )

    try:
        return stt_transcribe(data), None
    except SttError as exc:
        return None, (jsonify(exc.to_dict()), exc.http_status)
    except Exception:
        current_app.logger.exception(
            "Phiên âm thất bại (%s, nguồn %s)", nhat_ky_nhan, source
        )
        return None, (
            jsonify(
                {
                    "error": "Phiên âm thất bại; xem nhật ký máy chủ.",
                    "code": "stt_failed",
                }
            ),
            500,
        )


#: Phản hồi khi nghe được nhưng KHÔNG ra chữ nào.
#:
#: Trả 200 chứ không phải lỗi: thu âm thành công, mô hình chạy xong, chỉ là
#: không có tiếng nói. Đó là kết quả hợp lệ và người dùng cần lời khuyên cụ thể
#: ("giữ nút cho tới khi dứt câu") chứ không phải một thông báo lỗi.
def phan_hoi_rong(transcript: Any) -> dict[str, Any]:
    return {
        "status": "unparsed",
        "text": "",
        "transcript": transcript.to_dict(),
        "requires_confirmation": False,
        "commands": [],
        "readback": None,
        "confirmation_token": None,
        "issues": [
            {
                "code": "stt_empty",
                "severity": "error",
                "field": None,
                "message": "Không nghe được tiếng nói nào trong đoạn thu."
                " Kiểm tra micro, nói gần hơn, và giữ nút cho tới khi dứt câu.",
            }
        ],
    }
