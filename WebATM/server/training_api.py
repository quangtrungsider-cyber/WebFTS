"""Route cho module huấn luyện kiểm soát viên không lưu (`WebATM/training/`).

Tách hẳn khỏi `routes.py` và `/api/bluesky/*`: không một route nào ở đây chạm
tới `current_app.bluesky_proxy`. Mọi thứ đi qua `TrainingSession`, tức là tới
node engine THỨ HAI ở cổng 1101x. Node huấn luyện hỏng thì nền tảng fast-time
không hề hấn gì.

Quyền truy cập dùng lại đúng bộ quyền đã có, không thêm chuỗi quyền mới (thêm
mới sẽ khiến các phiếu JWT đang lưu hành thiếu quyền đó cho tới khi người dùng
đăng nhập lại):

* `simulation.read`         — soi trạng thái, đọc tàu bay, **hiểu** huấn lệnh
* `simulation.run_ic`       — dựng/huỷ phiên, khởi/dừng node, tạo tàu bay
* `simulation.command_send` — **phát** huấn lệnh đã xác nhận tới engine

Ranh giới giữa hai quyền cuối là cố ý: hiểu một câu nói không phải là điều
khiển mô phỏng, nên bước `parse` chỉ cần quyền đọc. Chỉ bước `confirm` mới thực
sự phát lệnh, và nó đòi đúng quyền mà route huấn lệnh fast-time đòi.
"""

from __future__ import annotations

from typing import Any

from flask import current_app, jsonify, request

from ..training import AircraftSpecError, ScenarioError, TrainingNodeError
from ..training.scenario import load_catalogue
from ..training.session import TrainingSession, get_training_session
from .auth_manager import log_audit_event, require_permission
from .voice_intake import phan_hoi_rong, phien_am_tu_request

#: Trần độ dài câu huấn lệnh, bằng đúng trần của `/api/nlu/parse`.
MAX_CLEARANCE_CHARS = 500


def _session() -> TrainingSession:
    return get_training_session()


def _secret() -> str:
    return str(current_app.config.get("SECRET_KEY", ""))


def _audit(event: str, detail: str) -> None:
    user: dict[str, Any] = getattr(request, "user", {}) or {}
    log_audit_event(
        event,
        user.get("sub", "unknown"),
        user.get("username", "unknown"),
        user.get("role", "unknown"),
        request.remote_addr or "",
        detail,
    )


def register_training_routes(app):
    """Đăng ký route huấn luyện. Gọi từ `WebATM/app.py`."""

    # ------------------------------------------------------------------
    # Trạng thái & dữ liệu phiên
    # ------------------------------------------------------------------
    @app.route("/api/training/status", methods=["GET"])
    @require_permission("simulation.read")
    def training_status():
        """Node huấn luyện, kết nối và phiên đang ở trạng thái nào."""
        try:
            return jsonify(_session().status()), 200
        except Exception as exc:
            # Cấu hình sai (ví dụ biến môi trường trùng cổng FTS) phải hiện ra
            # thành câu đọc được chứ không phải lỗi 500 trống trơn.
            current_app.logger.exception("Training status failed")
            return jsonify({"error": f"Không đọc được trạng thái huấn luyện: {exc}"}), 500

    @app.route("/api/training/traffic", methods=["GET"])
    @require_permission("simulation.read")
    def training_traffic():
        """Tàu bay đang có trong phiên huấn luyện, dạng gọn cho bản đồ."""
        try:
            return jsonify(_session().traffic()), 200
        except Exception:
            current_app.logger.exception("Training traffic failed")
            return jsonify({"error": "Không đọc được dữ liệu phiên huấn luyện."}), 500

    @app.route("/api/training/scenarios", methods=["GET"])
    @require_permission("simulation.read")
    def training_scenarios():
        """Danh mục bài tập huấn luyện.

        Trả cả `errors`: một tệp bài tập hỏng không được làm trống cả danh sách,
        nhưng cũng không được biến mất lặng lẽ — người vận hành phải thấy là có
        tệp không nạp được và vì sao.
        """
        try:
            scenarios, errors = load_catalogue()
        except Exception:
            current_app.logger.exception("Training scenario catalogue failed")
            return jsonify({"error": "Không đọc được danh mục bài tập."}), 500
        return (
            jsonify(
                {
                    "scenarios": [s.summary_dict() for s in scenarios],
                    "errors": errors,
                }
            ),
            200,
        )

    # ------------------------------------------------------------------
    # Vòng đời phiên
    # ------------------------------------------------------------------
    @app.route("/api/training/session/start", methods=["POST"])
    @require_permission("simulation.run_ic")
    def training_session_start():
        """Khởi node (nếu cần), mở kết nối, dựng kịch bản sạch 1x, tạo tàu bay.

        Thân yêu cầu nhận `scenario` (mã bài tập) **hoặc** `aircraft` (danh sách
        tường minh), không nhận cả hai.
        """
        data = request.json or {}
        aircraft = data.get("aircraft")
        scenario_id = data.get("scenario")
        try:
            result = _session().start(
                aircraft=aircraft,
                scenario_id=str(scenario_id).strip() if scenario_id else None,
            )
        except (AircraftSpecError, ScenarioError) as exc:
            return jsonify({"error": str(exc)}), 400
        except TrainingNodeError as exc:
            return jsonify({"error": str(exc)}), 503
        except Exception as exc:
            current_app.logger.exception("Training session start failed")
            return jsonify({"error": f"Không khởi được phiên huấn luyện: {exc}"}), 500
        session_info = result.get("session", {})
        scenario_info = session_info.get("scenario") or {}
        _audit(
            "training_session_started",
            f"{len(session_info.get('aircraft', []))} tàu bay,"
            f" bài tập={scenario_info.get('id') or '(không)'},"
            f" node_started={result.get('node_started')}",
        )
        return jsonify(result), 200

    @app.route("/api/training/session/stop", methods=["POST"])
    @require_permission("simulation.run_ic")
    def training_session_stop():
        """Dừng phiên. `stop_node=true` thì dừng luôn tiến trình engine."""
        data = request.json or {}
        stop_node = bool(data.get("stop_node"))
        try:
            result = _session().stop(stop_node=stop_node)
        except TrainingNodeError as exc:
            # Bao gồm cả trường hợp cố ý từ chối: cổng có tiến trình mà WebATM
            # không sinh ra thì không dừng hộ.
            return jsonify({"error": str(exc)}), 409
        except Exception as exc:
            current_app.logger.exception("Training session stop failed")
            return jsonify({"error": f"Không dừng được phiên huấn luyện: {exc}"}), 500
        _audit("training_session_stopped", f"stop_node={stop_node}")
        return jsonify(result), 200

    @app.route("/api/training/aircraft", methods=["POST"])
    @require_permission("simulation.run_ic")
    def training_add_aircraft():
        """Thêm tàu bay vào phiên đang chạy (lệnh `CRE` đã kiểm tham số)."""
        data = request.json or {}
        try:
            result = _session().add_aircraft(data.get("aircraft"))
        except AircraftSpecError as exc:
            return jsonify({"error": str(exc)}), 400
        except TrainingNodeError as exc:
            return jsonify({"error": str(exc)}), 503
        except Exception:
            current_app.logger.exception("Training add aircraft failed")
            return jsonify({"error": "Không tạo được tàu bay."}), 500
        _audit(
            "training_aircraft_created",
            ", ".join(r["command"] for r in result.get("results", [])),
        )
        return jsonify(result), 200

    # ------------------------------------------------------------------
    # Huấn lệnh — dùng lại `WebATM/nlu/`
    # ------------------------------------------------------------------
    @app.route("/api/training/clearance/parse", methods=["POST"])
    @require_permission("simulation.read")
    def training_clearance_parse():
        """Hiểu câu huấn lệnh GÕ TAY và trả readback.

        **Không gửi lệnh nào tới engine.** Lệnh chỉ đi khi người dùng đọc lại và
        bấm xác nhận ở `/api/training/clearance/confirm`.
        """
        data = request.json or {}
        text = str(data.get("text", "")).strip()
        if not text:
            return jsonify({"error": "Thiếu trường 'text'."}), 400
        if len(text) > MAX_CLEARANCE_CHARS:
            return (
                jsonify(
                    {
                        "error": "Câu huấn lệnh quá dài"
                        f" (tối đa {MAX_CLEARANCE_CHARS} ký tự)."
                    }
                ),
                400,
            )
        try:
            return jsonify(_session().parse(text, _secret())), 200
        except Exception:
            current_app.logger.exception("Training clearance parse failed")
            return jsonify({"error": "Không phân tích được câu huấn lệnh."}), 500

    @app.route("/api/training/clearance/listen", methods=["POST"])
    @require_permission("simulation.read")
    def training_clearance_listen():
        """Phiên âm tại chỗ rồi hiểu câu NÓI. **Không gửi lệnh nào tới engine.**

        Giống hệt `/parse` ở vế sau, chỉ khác đầu vào là âm thanh thay vì chữ.
        Lệnh vẫn chỉ đi khi học viên đọc lại và bấm xác nhận ở `/confirm`.

        ## Vì sao KHÔNG dùng lại `/api/nlu/listen`

        Hai route nghe giống nhau nhưng hiểu khác nhau. `/api/nlu/listen` dựng
        ảnh chụp tàu bay từ **proxy FTS**; buồng tập chạy trên **node riêng**
        (cổng 1101x) với đàn tàu bay khác hẳn. Gọi nhầm thì phiên âm vẫn đúng
        nhưng mọi số hiệu đều "không tìm thấy tàu bay" — một lỗi rất khó đoán
        vì phần nghe hoạt động hoàn hảo.

        Phần *nghe* thì dùng chung thật, qua `voice_intake`.
        """
        transcript, loi = phien_am_tu_request("training")
        if loi:
            return loi

        text = (transcript.text or "").strip()
        _audit(
            "training_voice_transcribed",
            f"{text!r} ({transcript.duration_s:.1f}s âm thanh,"
            f" {transcript.latency_s:.2f}s xử lý, tin cậy {transcript.confidence:.2f})",
        )
        if not text:
            return jsonify(phan_hoi_rong(transcript)), 200

        try:
            payload = _session().parse(text[:MAX_CLEARANCE_CHARS], _secret())
        except Exception:
            current_app.logger.exception("Training clearance listen: parse failed")
            return jsonify({"error": "Không phân tích được câu huấn lệnh."}), 500

        # Đính kèm bản phiên âm để giao diện hiện ĐƯỢC CÁI MÁY NGHE RA, không
        # chỉ cái máy hiểu ra. Học viên nói sai cú pháp và máy nghe nhầm chữ là
        # hai lỗi khác nhau, mà nhìn vào readback thì không phân biệt được.
        payload["transcript"] = transcript.to_dict()
        return jsonify(payload), 200

    @app.route("/api/training/clearance/confirm", methods=["POST"])
    @require_permission("simulation.command_send")
    def training_clearance_confirm():
        """Phát huấn lệnh đã được người dùng đọc lại và xác nhận."""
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
        try:
            payload, status, results = _session().confirm(
                data.get("intents"),
                str(data.get("confirmation_token", "")),
                _secret(),
            )
        except Exception:
            current_app.logger.exception("Training clearance confirm failed")
            return jsonify({"error": "Không phát được huấn lệnh."}), 500

        for item in results:
            # Lệnh chỉ GHI NHẬN (chuyển tần số) không sinh chuỗi lệnh engine nào;
            # ghi nhật ký là "đã phát" sẽ làm hồ sơ kiểm toán nói sai sự thật.
            if item.get("advisory"):
                _audit(
                    "training_clearance_acknowledged",
                    f"{item.get('verb', 'COM')} (ghi nhận, không gửi engine)",
                )
                continue
            _audit(
                "training_clearance_sent" if item["success"] else "training_clearance_failed",
                f"{item['command']} (nguồn: {item['source']})",
            )
        return jsonify(payload), status
