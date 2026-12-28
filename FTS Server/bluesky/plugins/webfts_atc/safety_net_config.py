"""Tham so bo loc Safety Net — MOT CHO DUY NHAT, khong rai rac trong ma.

Nguoi dung yeu cau 28/12/2026: "Tach toan bo tham so vao mot block/file cau
hinh ro rang (khong hardcode rai rac) de de tinh chinh theo tung kich ban."

Moi hang so o day deu phai noi duoc NO TU DAU RA. Mot con so khong co nguon
goc la mot con so khong ai dam sua sau nay.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CauHinhSafetyNet:
    """Nguong cho bo loc canh bao xung dot tren khong."""

    #: Duoi muc nay (AGL) VA duoi `on_ground_max_gs_kt` thi coi la o MAT DAT.
    #: Hai dieu kien phai DONG THOI dat — chi mot minh do cao thi tau bay dang
    #: bay qua dau duong CHC o 150 ft cung bi coi la mat dat.
    on_ground_max_agl_ft: float = 200.0
    on_ground_max_gs_kt: float = 45.0

    #: Nguong kich hoat STCA tren khong. EUROCONTROL dat moc nay de khong bao
    #: dong o giai doan cat/ha canh, noi duong bay HOI TU la binh thuong.
    stca_min_alt_agl_ft: float = 400.0

    #: Pheu uc che tiep can chot: trong ban kinh nay tinh tu nguong CHC dich VA
    #: duoi do cao nay (AGL) thi khong bao STCA voi tau bay dang chay da / di
    #: chuyen trong khu vuc san bay.
    final_inhibition_dist_nm: float = 2.5
    final_inhibition_max_agl_ft: float = 1000.0

    #: Ngoai le CHC song song. Hai tau bay tiep can on dinh tren HAI duong CHC
    #: song song KHAC NHAU thi khong dung ban kinh 3 NM mac dinh.
    enable_parallel_rwy_exception: bool = True
    #: Lech huong bay so voi tim duong CHC con duoc coi la "on dinh tren truc".
    parallel_max_track_dev_deg: float = 10.0
    #: Lech ngang toi da so voi tim duong CHC. Vuot qua la co nguy co lan sang
    #: vung dem giua hai duong (NTZ) -> KHONG ap dung ngoai le, canh bao binh thuong.
    parallel_max_offset_nm: float = 0.5

    #: Luoi an toan duong CHC (RIMCAS). Ghi rieng, KHONG cong vao bo dem
    #: Conflicts/Intrusions — hai loai nay khac han ve ban chat khai thac.
    enable_runway_incursion_net: bool = True
    runway_incursion_dist_nm: float = 1.5
    runway_incursion_max_agl_ft: float = 500.0
    #: Nua chieu rong hop duong CHC: tau bay trong dai nay quanh tim CHC thi coi
    #: la DANG CHIEM duong. 75 m la nua chieu rong dai bao hiem CHC loai 4
    #: (ICAO Annex 14, dai 150 m) — rong hon mat duong 45 m de bat ca tau bay
    #: dang doi tai diem cho.
    runway_box_half_width_m: float = 75.0

    #: Do dai hop duong CHC tinh tu nguong, theo chieu ha canh. 4 000 m phu het
    #: duong CHC dai nhat trong nuoc (VVTS 07R/25L: 3 828 m).
    runway_box_length_m: float = 4000.0


#: The hien mac dinh. Kich ban muon doi thi dung `dataclasses.replace()`.
MAC_DINH = CauHinhSafetyNet()
