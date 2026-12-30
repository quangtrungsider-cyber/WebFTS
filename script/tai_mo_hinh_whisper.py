#!/usr/bin/env python
"""Tải mô hình Whisper về máy cho lớp nhận dạng giọng nói (chạy TẠI CHỖ).

Chạy **một lần** sau khi cài đặt, trước khi dùng nút bấm-để-nói:

    .venv/Scripts/python.exe script/tai_mo_hinh_whisper.py

Mặc định tải `small` (~500 MB) về `models/whisper/small/`. Thư mục này nằm
trong `.gitignore` — trọng số mô hình **không bao giờ được commit**.

Vì sao phải tải chủ động thay vì để máy chủ tự tải lần đầu: máy chạy WebFTS
cũng là máy production, một cú tải 500 MB bất ngờ giữa ca trực là điều không ai
muốn. Máy chủ cố ý từ chối tự tải (xem `SttConfig.allow_download`).

Tuỳ chọn:
    --model small|base|medium|…   kích cỡ mô hình (mặc định: small)
    --dir  <đường dẫn>            thư mục gốc chứa mô hình
    --kiem-tra                    chỉ báo trạng thái, không tải
    --tai-lai                     xoá bản cũ rồi tải lại (dùng khi tải dở dang)
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

# Console Windows mặc định là cp1252 nên in tiếng Việt sẽ ném UnicodeEncodeError
# và che mất lỗi thật. Ép UTF-8 trước khi in bất cứ thứ gì.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):  # stream bị thay bằng thứ khác
        pass

# Cho phép chạy thẳng từ gốc repo mà không cần cài gói.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from WebATM.stt.config import DEFAULT_MODEL_SIZE, SttConfig, default_model_dir  # noqa: E402


def _thu_muc_dung_luong(path: Path) -> float:
    """Tổng dung lượng thư mục, đơn vị MB."""
    if not path.is_dir():
        return 0.0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


def _bao_trang_thai(config: SttConfig) -> bool:
    path = config.model_path
    if config.is_downloaded():
        print(f"[OK]   Mô hình `{config.model_size}` đã có tại: {path}")
        print(f"       Dung lượng: {_thu_muc_dung_luong(path):.1f} MB")
        return True
    print(f"[THIẾU] Chưa có mô hình `{config.model_size}` tại: {path}")
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tải mô hình Whisper cho lớp giọng nói WebFTS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--model", default=DEFAULT_MODEL_SIZE, help="Kích cỡ mô hình")
    parser.add_argument("--dir", default=None, help="Thư mục gốc chứa mô hình")
    parser.add_argument(
        "--kiem-tra", action="store_true", help="Chỉ kiểm tra, không tải"
    )
    parser.add_argument("--tai-lai", action="store_true", help="Xoá rồi tải lại")
    args = parser.parse_args(argv)

    base_dir = Path(args.dir).expanduser() if args.dir else default_model_dir()
    config = SttConfig(model_size=args.model, model_dir=base_dir)

    try:
        from faster_whisper.utils import download_model
    except ImportError:
        print("[LỖI]  Chưa cài `faster-whisper`.")
        print("       Chạy: .venv/Scripts/python.exe -m pip install faster-whisper")
        print("       (hoặc: uv pip install faster-whisper)")
        return 2

    if args.kiem_tra:
        return 0 if _bao_trang_thai(config) else 1

    target = config.model_path
    if args.tai_lai and target.exists():
        print(f"[XOÁ]  {target}")
        shutil.rmtree(target)

    if config.is_downloaded():
        _bao_trang_thai(config)
        print("       Dùng --tai-lai nếu muốn tải lại từ đầu.")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"[TẢI]  Mô hình `{args.model}` → {target}")
    print("       Lần đầu có thể mất vài phút (~500 MB với `small`). Cứ để chạy.")
    started = time.perf_counter()
    try:
        download_model(args.model, output_dir=str(target))
    except Exception as exc:  # mạng hỏng, hết đĩa, repo đổi tên…
        print(f"[LỖI]  Tải thất bại: {type(exc).__name__}: {exc}")
        print("       Kiểm tra kết nối mạng rồi chạy lại với --tai-lai.")
        return 3
    elapsed = time.perf_counter() - started

    if not config.is_downloaded():
        print(f"[LỖI]  Tải xong nhưng không thấy `model.bin` trong {target}.")
        return 4

    print(f"[XONG] {_thu_muc_dung_luong(target):.1f} MB trong {elapsed:.1f}s")
    print("       Khởi động lại WebFTS để máy chủ nạp mô hình.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
