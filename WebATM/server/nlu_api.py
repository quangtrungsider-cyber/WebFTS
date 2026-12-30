"""Route nguyên mẫu cho lớp huấn lệnh bằng ngôn ngữ tự nhiên (`WebATM/nlu/`).

Ba điểm cuối, tách bạch cố ý:

* `POST /api/nlu/parse`   — hiểu câu **gõ tay**, kiểm chứng, trả readback.
  **Không gửi gì tới engine.** Quyền yêu cầu: `simulation.read`.
* `POST /api/nlu/listen`  — hiểu câu **nói**: phiên âm tại chỗ bằng
  `WebATM/stt/` rồi đổ thẳng văn bản vào đúng `NluPipeline.parse()` ở trên.
  Cũng **không gửi gì tới engine**. Quyền yêu cầu: `simulation.read`.
* `POST /api/nlu/confirm` — gửi lệnh ĐÃ được người dùng đọc lại và xác nhận.
  Quyền yêu cầu: `simulation.command_send`.

Giọng nói cố ý **không** có đường đi riêng: `listen` chỉ thay thao tác gõ bằng
thao tác nói, còn bốn tầng hiểu/kiểm chứng/readback phía sau là cùng một mã với
`parse`. Nghe sai vì thế không thể biến thành huấn lệnh sai — nó rơi vào đúng
lớp kiểm chứng đã có.

Bước `confirm` KHÔNG tin chuỗi lệnh do client gửi lên. Client gửi lại *ý định*
cùng một phiếu ký (HMAC) do `parse`/`listen` cấp; máy chủ ký lại để chắc ý định
đúng là cái đã qua phân tích, rồi chạy lại toàn bộ lớp kiểm chứng trên trạng
thái phiên HIỆN TẠI trước khi dựng chuỗi lệnh. Nhờ vậy một tàu bay biến mất giữa
lúc đọc readback và lúc bấm xác nhận vẫn bị chặn.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any

from flask import current_app, jsonify, request

from ..nlu import AirwayNavigationData, Intent, NluPipeline, Status, TrafficSnapshot
from ..nlu import readback as readback_mod
from ..stt import MAX_AUDIO_BYTES, SttError
from ..stt import availability as stt_availability
from ..stt import transcribe as stt_transcribe
from .auth_manager import log_audit_event, require_permission

#: Thời hạn phiếu xác nhận. Readback là thao tác tức thời trong buồng tập; để
#: lâu hơn thì trạng thái phiên đã khác và lệnh không còn phù hợp.
CONFIRMATION_TTL_SECONDS = 120

#: Tập điểm dẫn đường nạp một lần, dùng lại giữa các request.
_NAVDATA = AirwayNavigationData()


def _secret() -> bytes:
    return str(current_app.config.get("SECRET_KEY", "")).encode("utf-8")


def _canonical(intents: list[dict[str, Any]]) -> str:
    """Dạng chuẩn hoá của danh sách ý định để ký — chỉ gồm các trường quyết
    định nội dung lệnh, bỏ qua phần hiển thị (raw_text, notes...)."""
    reduced = [
        {
            "verb": str(i.get("verb", "")).upper(),
            "callsign": str(i.get("callsign", "")).upper(),
            "params": i.get("params") or {},
        }
        for i in intents
    ]
    return json.dumps(reduced, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sign(intents: list[dict[str, Any]], expires_at: int) -> str:
    payload = f"{expires_at}.{_canonical(intents)}".encode()
    digest = hmac.new(_secret(), payload, hashlib.sha256).hexdigest()
    return f"{expires_at}.{digest}"


def _verify(intents: list[dict[str, Any]], token: str) -> str | None:
    """Trả về None nếu phiếu hợp lệ, ngược lại trả về lý do (tiếng Việt)."""
    if not token or "." not in token:
        return "Thiếu phiếu xác nhận do /api/nlu/parse cấp."
    expires_raw, _, _ = token.partition(".")
    try:
        expires_at = int(expires_raw)
    except ValueError:
        return "Phiếu xác nhận sai định dạng."
    if time.time() > expires_at:
        return (
            "Phiếu xác nhận đã hết hạn"
            f" ({CONFIRMATION_TTL_SECONDS}s); xin phân tích lại câu huấn lệnh."
        )
    if not hmac.compare_digest(_sign(intents, expires_at), token):
        return "Phiếu xác nhận không khớp với ý định được gửi lên."
    return None


def _build_pipeline() -> NluPipeline:
    proxy = getattr(current_app, "bluesky_proxy", None)
    return NluPipeline(
        traffic=TrafficSnapshot.from_proxy(proxy),
        navdata=_NAVDATA,
    )


def _analyse(text: str) -> tuple[dict[str, Any], int]:
    """Chạy đường ống NLU trên `text` và dựng payload JSON kèm phiếu xác nhận.

    Dùng chung cho cả `parse` (gõ tay) lẫn `listen` (nói) — chủ ý để hai lối vào
    không bao giờ lệch nhau về cách hiểu, cách kiểm chứng hay cách cấp phiếu.
    """
    try:
        outcome = _build_pipeline().parse(text)
    except Exception:
        current_app.logger.exception("NLU parse failed")
        return {"error": "Không phân tích được câu huấn lệnh."}, 500

    payload = outcome.to_dict()
    payload["confirmation_token"] = None
    if outcome.status is Status.OK and outcome.commands:
        intents = [c.intent.to_dict() for c in outcome.commands]
        expires_at = int(time.time()) + CONFIRMATION_TTL_SECONDS
        payload["confirmation_token"] = _sign(intents, expires_at)
        payload["expires_at"] = expires_at
    return payload, 200


def _read_audio_bytes() -> tuple[bytes, str]:
    """Lấy dữ liệu âm thanh từ request. Trả `(bytes, tên_nguồn)`.

    Nhận hai kiểu gửi, cố ý không nhận base64 trong JSON: gói âm thanh là nhị
    phân, nhét qua JSON chỉ phình 33% vô ích.

    * `multipart/form-data` với trường `audio` — đường chính của `MediaRecorder`;
    * thân request nhị phân thuần với `Content-Type: audio/...`.
    """
    upload = request.files.get("audio") or request.files.get("file")
    if upload is not None:
        return upload.read(), (upload.filename or "audio")
    return request.get_data(cache=False), request.content_type or "raw"


def register_nlu_routes(app):
    @app.route("/api/nlu/parse", methods=["POST"])
    @require_permission("simulation.read")
    def nlu_parse():
        """Hiểu câu huấn lệnh và trả readback. KHÔNG gửi lệnh tới engine."""
        data = request.json or {}
        text = str(data.get("text", "")).strip()
        if not text:
            return jsonify({"error": "Thiếu trường 'text'."}), 400
        if len(text) > 500:
            return jsonify({"error": "Câu huấn lệnh quá dài (tối đa 500 ký tự)."}), 400

        payload, status = _analyse(text)
        return jsonify(payload), status

    @app.route("/api/nlu/stt-status", methods=["GET"])
    @require_permission("simulation.read")
    def nlu_stt_status():
        """Lớp giọng nói đã sẵn sàng chưa — KHÔNG nạp mô hình, KHÔNG thu âm.

        Giao diện gọi route này để quyết định bật/tắt nút bấm-để-nói và hiện
        đúng câu hướng dẫn khi máy chủ chưa cài thư viện hoặc chưa tải mô hình.
        """
        try:
            return jsonify(stt_availability()), 200
        except Exception:
            current_app.logger.exception("NLU stt-status failed")
            return (
                jsonify(
                    {
                        "available": False,
                        "reason": "Không đọc được trạng thái lớp giọng nói.",
                        "hint": "Xem nhật ký máy chủ.",
                    }
                ),
                200,
            )

    @app.route("/api/nlu/listen", methods=["POST"])
    @require_permission("simulation.read")
    def nlu_listen():
        """Phiên âm tại chỗ rồi hiểu câu nói. KHÔNG gửi lệnh tới engine.

        Trả về **cả ba** thứ người dùng cần thấy: nghe được thành chữ gì
        (`transcript`), hiểu thành huấn lệnh gì (`commands`), và readback kèm
        cảnh báo (`readback`). Muốn lệnh tới engine vẫn phải qua
        `POST /api/nlu/confirm` như lối gõ tay.
        """
        data, source = _read_audio_bytes()
        if not data:
            return (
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
            return (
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
            transcript = stt_transcribe(data)
        except SttError as exc:
            # Thiếu thư viện / thiếu mô hình / âm thanh hỏng — đều là trạng thái
            # hợp lệ, trả lý do đọc được chứ không phải "lỗi hệ thống".
            return jsonify(exc.to_dict()), exc.http_status
        except Exception:
            current_app.logger.exception("NLU listen: transcribe failed (%s)", source)
            return (
                jsonify(
                    {
                        "error": "Phiên âm thất bại; xem nhật ký máy chủ.",
                        "code": "stt_failed",
                    }
                ),
                500,
            )

        text = transcript.text.strip()
        user = getattr(request, "user", {}) or {}
        log_audit_event(
            "nlu_voice_transcribed",
            user.get("sub", "unknown"),
            user.get("username", "unknown"),
            user.get("role", "unknown"),
            request.remote_addr or "",
            f"{text!r} ({transcript.duration_s:.1f}s audio,"
            f" {transcript.latency_s:.2f}s xử lý, tin cậy {transcript.confidence:.2f})",
        )

        if not text:
            return (
                jsonify(
                    {
                        "status": Status.UNPARSED.value,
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
                                "message": "Không nghe được tiếng nói nào trong đoạn"
                                " thu. Kiểm tra micro, nói gần hơn, và giữ nút cho"
                                " tới khi dứt câu.",
                            }
                        ],
                    }
                ),
                200,
            )

        payload, status = _analyse(text[:500])
        payload["transcript"] = transcript.to_dict()
        return jsonify(payload), status

    @app.route("/api/nlu/confirm", methods=["POST"])
    @require_permission("simulation.command_send")
    def nlu_confirm():
        """Gửi lệnh đã được người dùng đọc lại và xác nhận."""
        data = request.json or {}
        if data.get("readback_confirmed") is not True:
            return (
                jsonify(
                    {
                        "error": "Chưa xác nhận readback."
                        " Đặt readback_confirmed = true sau khi người dùng đọc lại."
                    }
                ),
                400,
            )

        raw_intents = data.get("intents")
        if not isinstance(raw_intents, list) or not raw_intents:
            return jsonify({"error": "Thiếu danh sách 'intents'."}), 400

        reason = _verify(raw_intents, str(data.get("confirmation_token", "")))
        if reason:
            return jsonify({"error": reason}), 400

        try:
            intents = [Intent.from_dict(i) for i in raw_intents]
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        # Kiểm chứng LẠI trên trạng thái phiên hiện tại trước khi gửi.
        pipeline = _build_pipeline()
        commands = [pipeline.validate_intent(i) for i in intents]
        blocked = [issue.to_dict() for c in commands for issue in c.errors]
        if blocked:
            return (
                jsonify(
                    {
                        "sent": False,
                        "error": "Lệnh không còn hợp lệ ở thời điểm xác nhận.",
                        "issues": blocked,
                        "commands": [c.to_dict() for c in commands],
                    }
                ),
                409,
            )

        proxy = getattr(current_app, "bluesky_proxy", None)
        if proxy is None:
            return jsonify({"error": "Chưa kết nối Vatm-Engine."}), 503

        user = getattr(request, "user", {}) or {}
        ip_addr = request.remote_addr or ""
        results = []
        for command in commands:
            # Lệnh chỉ GHI NHẬN (chuyển tần số) KHÔNG có chuỗi lệnh engine. Phải
            # tách nhánh ở đây: `command.engine_command or ""` sẽ đẩy một chuỗi
            # rỗng xuống engine, vừa vô nghĩa vừa làm nhật ký kiểm toán nói dối
            # rằng đã có lệnh được phát.
            if command.advisory:
                results.append(
                    {
                        "command": None,
                        "success": True,
                        "advisory": True,
                        "verb": command.intent.verb.value,
                    }
                )
                log_audit_event(
                    "nlu_command_acknowledged",
                    user.get("sub", "unknown"),
                    user.get("username", "unknown"),
                    user.get("role", "unknown"),
                    ip_addr,
                    f"{command.intent.verb.value} {command.intent.callsign}"
                    f" {command.intent.params} (ghi nhận, không gửi engine)",
                )
                continue
            engine_command = command.engine_command or ""
            try:
                success = bool(proxy.send_command(engine_command))
            except Exception:
                current_app.logger.exception("NLU confirm: send_command failed")
                success = False
            results.append(
                {"command": engine_command, "success": success, "advisory": False}
            )
            log_audit_event(
                "nlu_command_sent" if success else "nlu_command_failed",
                user.get("sub", "unknown"),
                user.get("username", "unknown"),
                user.get("role", "unknown"),
                ip_addr,
                f"{engine_command} (nguồn: {command.intent.source.value})",
            )

        return (
            jsonify(
                {
                    "sent": all(r["success"] for r in results),
                    "results": results,
                    "readback": (
                        rb.to_dict()
                        if (rb := readback_mod.build(commands)) is not None
                        else None
                    ),
                }
            ),
            200,
        )
