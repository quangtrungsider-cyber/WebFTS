import json
from pathlib import Path
from flask import jsonify, request
from .auth_manager import require_auth, require_permission
from .rate_limit import GIOI_HAN_AI_TEST, rate_limit

_SETTINGS_FILE = Path(__file__).parent.parent.parent / "FTS Server" / "data" / "platform_settings.json"

_DEFAULTS = {
    "aiGeneration": {
        "provider": "rule_based",
        "claudeApiKey": "",
        "geminiApiKey": "",
    }
}


def _load() -> dict:
    if not _SETTINGS_FILE.exists():
        return json.loads(json.dumps(_DEFAULTS))
    try:
        with open(_SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        result = json.loads(json.dumps(_DEFAULTS))
        if "aiGeneration" in saved:
            result["aiGeneration"].update(saved["aiGeneration"])
        return result
    except Exception:
        return json.loads(json.dumps(_DEFAULTS))


def _save(settings: dict) -> None:
    _SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


def _mask(key: str) -> str:
    """Return masked API key — only last 4 chars visible."""
    if not key or len(key) < 8:
        return "****" if key else ""
    return "****" + key[-4:]


def get_raw_ai_config() -> dict:
    """Return unmasked AI config for server-side use."""
    return _load().get("aiGeneration", {})


def register_platform_settings_routes(app):
    @app.route("/api/settings/platform", methods=["GET"])
    @require_auth
    def get_platform_settings():
        settings = _load()
        # Mask keys before sending to frontend
        masked = json.loads(json.dumps(settings))
        ai = masked.get("aiGeneration", {})
        for field in ("claudeApiKey", "geminiApiKey"):
            if ai.get(field):
                ai[field] = _mask(ai[field])
        return jsonify(masked)

    @app.route("/api/settings/platform", methods=["PUT"])
    @require_permission("settings.manage_platform")
    def save_platform_settings():
        data = request.json or {}
        current = _load()

        if "aiGeneration" in data:
            ai_in = data["aiGeneration"]
            ai_cur = current.setdefault("aiGeneration", {})

            if "provider" in ai_in:
                ai_cur["provider"] = ai_in["provider"]

            # Only overwrite key if caller sent a real (unmasked) value
            for field in ("claudeApiKey", "geminiApiKey"):
                val = ai_in.get(field, "")
                if val and not val.startswith("****"):
                    ai_cur[field] = val
                elif not val:
                    # Explicit blank = clear the key
                    ai_cur[field] = ""

        _save(current)
        return jsonify({"success": True})

    @app.route("/api/settings/platform/ai-status", methods=["GET"])
    @require_auth
    def get_ai_status():
        """Return which providers are configured (for UI indicator).

        CHU Y: chi cho biet khoa CO HAY KHONG, khong cho biet khoa con SONG
        hay khong. Muon biet thi goi `ai-test` ben duoi.
        """
        ai = _load().get("aiGeneration", {})
        return jsonify({
            "provider": ai.get("provider", "rule_based"),
            "claudeConfigured": bool(ai.get("claudeApiKey", "")),
            "geminiConfigured": bool(ai.get("geminiApiKey", "")),
        })

    @app.route("/api/settings/platform/ai-test", methods=["POST"])
    @require_permission("settings.manage_platform")
    @rate_limit("ai-test", GIOI_HAN_AI_TEST)
    def test_ai_key():
        """Goi THAT mot lan de kiem khoa API con hoat dong khong.

        Them 24/12 theo yeu cau nguoi dung. Truoc do chi co `ai-status`, ma
        ham do chi kiem chuoi khoa CO RONG HAY KHONG — khoa sai, het han hay
        bi thu hoi deu bao "da cau hinh". Nguoi dung khong co cach nao biet
        cho toi khi sinh kich ban that va that bai.

        Dung `max_tokens` nho nhat nen mot luot kiem chi ton vai chuc token.

        DOI QUYEN `settings.manage_platform`, cung muc voi route GHI cau hinh
        (them 25/12). Hai ly do, ca hai deu la hau qua that chu khong phai
        nguyen tac chung:

        1. **Ton tien.** Moi luot goi la mot yeu cau TINH PHI toi nha cung cap,
           bang chinh khoa dang luu tren may chu. De ngo thi bat ky ai cham
           duoc toi cong 8082 cung bam duoc bao nhieu lan tuy thich.
        2. **May do khoa.** Than yeu cau nhan `apiKey` tuy y, nen route tra loi
           ho cau hoi "khoa nay con song khong". Ke lay trom duoc mot khoa bat
           ky chi can gui vao day la biet no con dung duoc hay khong, ma khong
           de lai dau vet nao ben phia nha cung cap mang ten minh.

        Khong dat muc quyen thap hon (vi du chi can dang nhap): nguoi duy nhat
        can bam nut nay la nguoi dang cau hinh khoa, ma nguoi do von da phai co
        `settings.manage_platform` moi luu duoc khoa.
        """
        body = request.get_json(silent=True) or {}
        ai = _load().get("aiGeneration", {})
        nha = (body.get("provider") or ai.get("provider") or "").lower()
        # Uu tien khoa nguoi dung vua go (chua luu) de ho thu TRUOC khi luu.
        khoa = (body.get("apiKey") or "").strip()

        if nha in ("claude", "anthropic"):
            khoa = khoa or ai.get("claudeApiKey", "")
            if not khoa:
                return jsonify({"ok": False, "ly_do": "Chưa có khoá API Anthropic."}), 400
            try:
                import anthropic
            except ImportError:
                return jsonify({
                    "ok": False,
                    "ly_do": "Chưa cài gói `anthropic` trên máy chủ. "
                             "Chạy: pip install anthropic",
                }), 503
            try:
                r = anthropic.Anthropic(api_key=khoa).messages.create(
                    model="claude-sonnet-5",
                    max_tokens=4,
                    messages=[{"role": "user", "content": "ping"}],
                )
                return jsonify({
                    "ok": True,
                    "nha_cung_cap": "Anthropic",
                    "model": "claude-sonnet-5",
                    "token_da_dung": r.usage.input_tokens + r.usage.output_tokens,
                })
            except Exception as e:
                # Phan biet khoa sai voi su co mang — hai thu xu ly khac nhau.
                ten = type(e).__name__
                if "Authentication" in ten or "PermissionDenied" in ten:
                    ly_do = "Khoá API không hợp lệ hoặc đã bị thu hồi."
                elif "RateLimit" in ten:
                    ly_do = "Khoá hợp lệ nhưng đang bị giới hạn tần suất."
                elif "Connection" in ten or "Timeout" in ten:
                    ly_do = ("Không kết nối được tới api.anthropic.com — "
                             "kiểm tra mạng hoặc tường lửa.")
                else:
                    ly_do = f"{ten}: {e}"
                return jsonify({"ok": False, "ly_do": ly_do, "loai_loi": ten}), 200

        if nha == "gemini":
            khoa = khoa or ai.get("geminiApiKey", "")
            if not khoa:
                return jsonify({"ok": False, "ly_do": "Chưa có khoá API Google."}), 400
            try:
                import google.generativeai as genai
            except ImportError:
                return jsonify({
                    "ok": False,
                    "ly_do": "Chưa cài gói `google-generativeai` trên máy chủ.",
                }), 503
            try:
                genai.configure(api_key=khoa)
                genai.GenerativeModel("gemini-2.5-flash").generate_content("ping")
                return jsonify({"ok": True, "nha_cung_cap": "Google",
                                "model": "gemini-2.5-flash"})
            except Exception as e:
                return jsonify({"ok": False, "ly_do": f"{type(e).__name__}: {e}"}), 200

        return jsonify({
            "ok": True,
            "nha_cung_cap": "Rule-based",
            "ghi_chu": "Sinh tất định từ dữ liệu phương thức, không gọi dịch "
                       "vụ ngoài nên không cần khoá API.",
        })
