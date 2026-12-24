"""Nhà cung cấp Claude — gọi API Anthropic bằng THƯ VIỆN CHUẨN.

VÌ SAO KHÔNG DÙNG SDK: venv của dự án KHÔNG có `pip`, nên không cài thêm gói
được. Đã kiểm: `anthropic` và `httpx` đều vắng mặt. Dùng `urllib.request` của
thư viện chuẩn thì chạy được ở mọi bản cài, kể cả máy khai thác chưa chuẩn bị
gì. Đánh đổi: phải tự dựng thân yêu cầu và tự đọc phần `usage`.

BA ĐIỀU BẮT BUỘC CỦA LỚP NÀY

1. **Prompt caching.** Khối system chứa toàn bộ quy tắc V4.1 rất dài và LẶP LẠI
   y hệt ở mọi lần gọi. Gắn `cache_control: {"type": "ephemeral"}` cho khối đó
   để các lần gọi sau đọc từ cache. Phần `usage` trả về có
   `cache_creation_input_tokens` và `cache_read_input_tokens` — lớp này đọc cả
   hai và báo lên để kiểm chứng cache có thật sự ăn không.

2. **Structured output, không parse văn bản tự do.** Ép mô hình gọi đúng một
   công cụ có JSON schema (`LUOC_DO_KE_HOACH`) bằng `tool_choice`. Lý do: lớp
   NLU của dự án đã đo được mô hình trả lời nghe rất hợp lý mà sai cấu trúc;
   parse văn bản là tự rước lỗi.

3. **Không bao giờ lộ khoá.** Khoá chỉ xuất hiện ở header của yêu cầu. Mọi
   thông báo lỗi đều đi qua `_che_khoa()` trước khi nổi lên — `urllib` có thói
   quen nhét URL và đôi khi cả header vào chuỗi ngoại lệ.

MÔ HÌNH ĐỌC TỪ `.env`, KHÔNG HARDCODE. Thiếu biến thì báo lỗi nói rõ tên biến
cần đặt — đoán tên model là cách chắc chắn nhất để nhận lỗi 404 khó hiểu.
"""

import json
import time
import urllib.error
import urllib.request
from typing import Any

from .. import config as cfg
from .base_ai import (
    LUOC_DO_KE_HOACH,
    KeHoachAi,
    LoiAiKhongKhaDung,
    PhuongAn,
    TinhHuong,
)

URL_API = "https://api.anthropic.com/v1/messages"
PHIEN_BAN_API_MAC_DINH = "2023-06-01"
TIMEOUT_S = 8.0
MAX_TOKENS = 1024
TEN_CONG_CU = "chon_phuong_an"


def _che_khoa(txt: str, khoa: str) -> str:
    """Thay khoá bằng dấu che. Gọi trước MỌI lần đưa chuỗi ra ngoài."""
    if not khoa:
        return txt
    return txt.replace(khoa, "<KHOA_API_DA_CHE>")


class ClaudeProvider:
    """Hai tầng model: nhanh để lọc phương án, chiến lược cho sự kiện lớn."""

    ten = "anthropic"

    def __init__(
        self,
        khoa: str = "",
        model_nhanh: str = "",
        model_chien_luoc: str = "",
        phien_ban_api: str = "",
        quy_tac_v41: str = "",
        timeout_s: float = TIMEOUT_S,
    ) -> None:
        env = {}
        try:
            env = cfg.doc_env()
        except Exception:
            env = {}
        self.khoa = khoa or env.get("ANTHROPIC_API_KEY", "")
        self.model_nhanh = model_nhanh or env.get("CLAUDE_FAST_MODEL", "")
        self.model_chien_luoc = model_chien_luoc or env.get(
            "CLAUDE_STRATEGIC_MODEL", ""
        )
        self.phien_ban_api = (
            phien_ban_api
            or env.get("ANTHROPIC_API_VERSION", "")
            or PHIEN_BAN_API_MAC_DINH
        )
        self.quy_tac_v41 = quy_tac_v41
        self.timeout_s = float(timeout_s)
        self.lan_goi = 0

    # ------------------------------------------------------------------

    def kha_dung(self) -> bool:
        """Không được ném lỗi — người gọi dùng hàm này để quyết định fallback."""
        return bool(self.khoa) and bool(self.model_nhanh or self.model_chien_luoc)

    def _model(self, chien_luoc: bool) -> str:
        m = self.model_chien_luoc if chien_luoc else self.model_nhanh
        m = m or self.model_nhanh or self.model_chien_luoc
        if not m:
            raise LoiAiKhongKhaDung(
                "Chưa đặt tên model. Thêm CLAUDE_FAST_MODEL và "
                "CLAUDE_STRATEGIC_MODEL vào .env — lớp này KHÔNG đoán tên model."
            )
        return m

    # ------------------------------------------------------------------
    # dựng yêu cầu
    # ------------------------------------------------------------------

    def _than_yeu_cau(
        self,
        tinh_huong: TinhHuong,
        phuong_an: tuple[PhuongAn, ...],
        chien_luoc: bool,
    ) -> dict[str, Any]:
        # Khối system LẶP LẠI y hệt mọi lần gọi -> đánh dấu cache ở đây.
        he_thong = [
            {
                "type": "text",
                "text": (
                    "Bạn là giám sát viên của hệ thống KSVKL ảo WebFTS, cụm "
                    "Long Thành – Tân Sơn Nhất, theo ConOps V4.1.\n\n"
                    "NHIỆM VỤ DUY NHẤT: chọn MỘT phương án trong danh sách đã "
                    "cho và giải thích ngắn gọn bằng tiếng Việt.\n\n"
                    "BẠN KHÔNG ĐƯỢC sinh huấn lệnh mới, không được sửa nội dung "
                    "phương án, không được đề xuất lệnh ngoài danh sách. Mọi "
                    "phương án đưa vào đều đã được kiểm an toàn; việc của bạn "
                    "là xếp hạng theo chính sách khai thác.\n\n"
                    + (self.quy_tac_v41 or "")
                ),
                "cache_control": {"type": "ephemeral"},
            }
        ]
        ds = [
            {
                "id": p.id,
                "mo_ta": p.mo_ta,
                "do_tre_them_s": p.do_tre_them_s,
                "phan_cach_du_bao_nm": p.phan_cach_du_bao_nm,
            }
            for p in phuong_an
        ]
        noi_dung = (
            f"Tình huống: {tinh_huong.loai} — {tinh_huong.mo_ta}\n"
            f"Thời điểm mô phỏng: {tinh_huong.t_sim_s:.0f} s\n"
            f"Tàu bay liên quan: {json.dumps(list(tinh_huong.tau_bay), ensure_ascii=False)}\n"
            f"Chính sách của kiểm soát viên: {tinh_huong.chinh_sach or '(không có)'}\n\n"
            f"Các phương án an toàn:\n{json.dumps(ds, ensure_ascii=False, indent=1)}"
        )
        return {
            "model": self._model(chien_luoc),
            "max_tokens": MAX_TOKENS,
            "system": he_thong,
            "messages": [{"role": "user", "content": noi_dung}],
            "tools": [
                {
                    "name": TEN_CONG_CU,
                    "description": "Chọn một phương án an toàn đã cho.",
                    "input_schema": LUOC_DO_KE_HOACH,
                }
            ],
            # Ép gọi đúng công cụ này — không cho trả lời tự do.
            "tool_choice": {"type": "tool", "name": TEN_CONG_CU},
        }

    # ------------------------------------------------------------------

    def _goi_http(self, than: dict[str, Any]) -> dict[str, Any]:
        du_lieu = json.dumps(than).encode("utf-8")
        req = urllib.request.Request(
            URL_API,
            data=du_lieu,
            headers={
                "x-api-key": self.khoa,
                "anthropic-version": self.phien_ban_api,
                "content-type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            chi_tiet = ""
            try:
                chi_tiet = e.read().decode("utf-8")[:400]
            except Exception:
                pass
            raise LoiAiKhongKhaDung(
                _che_khoa(f"HTTP {e.code}: {chi_tiet}", self.khoa)
            ) from None
        except Exception as e:                       # mạng, DNS, TLS, timeout
            raise LoiAiKhongKhaDung(
                _che_khoa(f"{type(e).__name__}: {e}", self.khoa)
            ) from None

    # ------------------------------------------------------------------

    def chon_phuong_an(
        self,
        tinh_huong: TinhHuong,
        phuong_an: tuple[PhuongAn, ...],
        chien_luoc: bool = False,
    ) -> KeHoachAi:
        if not self.kha_dung():
            raise LoiAiKhongKhaDung(
                "Thiếu ANTHROPIC_API_KEY hoặc tên model trong .env."
            )
        if not phuong_an:
            raise LoiAiKhongKhaDung("Không có phương án nào để chọn.")

        t0 = time.monotonic()
        kq = self._goi_http(self._than_yeu_cau(tinh_huong, phuong_an, chien_luoc))
        dt = time.monotonic() - t0
        self.lan_goi += 1

        tham_so = None
        for khoi in kq.get("content", []) or []:
            if khoi.get("type") == "tool_use" and khoi.get("name") == TEN_CONG_CU:
                tham_so = khoi.get("input") or {}
                break
        if not isinstance(tham_so, dict) or not tham_so.get("selected_candidate_id"):
            raise LoiAiKhongKhaDung(
                "Phản hồi không chứa lời gọi công cụ hợp lệ — từ chối parse "
                "văn bản tự do."
            )

        # Mô hình có thể bịa id. Người gọi vẫn phải tra lại trong tập phương án;
        # ở đây chỉ chặn sớm cho lý do dễ đọc.
        hop_le = {p.id for p in phuong_an}
        chon = str(tham_so["selected_candidate_id"])
        if chon not in hop_le:
            raise LoiAiKhongKhaDung(
                f"Model chọn id {chon!r} không có trong danh sách {sorted(hop_le)}"
            )

        u = kq.get("usage", {}) or {}
        return KeHoachAi(
            selected_candidate_id=chon,
            action_plan=tuple(str(x) for x in (tham_so.get("action_plan") or ())),
            cutoff_aircraft=tuple(
                str(x) for x in (tham_so.get("cutoff_aircraft") or ())
            ),
            reasoning_vi=str(tham_so.get("reasoning_vi") or ""),
            nguon=f"{self.ten}/{kq.get('model', '?')}",
            token_vao=int(u.get("input_tokens") or 0),
            token_ra=int(u.get("output_tokens") or 0),
            token_cache_hit=int(u.get("cache_read_input_tokens") or 0),
            thoi_gian_s=dt,
        )
