import os
import json
import re
import datetime
from pathlib import Path

# Use safe path resolver from recordings_api
try:
    from server.recordings_api import safe_resolve_recording_path, read_jsonl
except (ImportError, ModuleNotFoundError):
    from .recordings_api import safe_resolve_recording_path, read_jsonl

try:
    from server.atwi_he_so import HE_SO_MAC_DINH
except (ImportError, ModuleNotFoundError):
    from .atwi_he_so import HE_SO_MAC_DINH

TASK_INDEX_FILE = Path("FTS Server/data/atwi_task_index.json")


def load_recording_dataset(recording_id: str) -> dict:
    """
    Safely resolves directory for a recording, loads run_metadata.json,
    replay_track.jsonl, event_log.jsonl, command_log.jsonl, conflict_log.jsonl.
    Handles missing files gracefully by adding warning messages.
    """
    warnings = []
    try:
        target_dir = safe_resolve_recording_path(recording_id)
    except ValueError as ve:
        return {"error": str(ve), "warnings": [str(ve)]}

    if not target_dir.exists():
        return {"error": f"Recording directory for ID '{recording_id}' not found.", "warnings": [f"Directory not found."]}

    # 1. Load run_metadata.json
    metadata = {}
    metadata_file = target_dir / "run_metadata.json"
    if metadata_file.exists():
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)
        except Exception as e:
            warnings.append(f"Failed to parse run_metadata.json: {str(e)}")
    else:
        warnings.append("run_metadata.json is missing.")

    # 2. Load replay_track.jsonl
    track_samples = []
    track_file = target_dir / "replay_track.jsonl"
    if track_file.exists():
        try:
            track_samples = read_jsonl(track_file)
        except Exception as e:
            warnings.append(f"Failed to read replay_track.jsonl: {str(e)}")
    else:
        warnings.append("replay_track.jsonl is missing.")

    # 3. Load event_log.jsonl
    events = []
    event_file = target_dir / "event_log.jsonl"
    if event_file.exists():
        try:
            events = read_jsonl(event_file)
        except Exception as e:
            warnings.append(f"Failed to read event_log.jsonl: {str(e)}")
    else:
        warnings.append("event_log.jsonl is missing.")

    # 4. Load command_log.jsonl
    commands = []
    command_file = target_dir / "command_log.jsonl"
    if command_file.exists():
        try:
            commands = read_jsonl(command_file)
        except Exception as e:
            warnings.append(f"Failed to read command_log.jsonl: {str(e)}")
    else:
        # Fallback to look inside event_log for command events
        for ev in events:
            if ev.get("type") in ("command_sent", "command_executed", "ic_command_inserted", "ic_command_sent"):
                cmd_data = ev.get("data") or {}
                cmd_text = cmd_data.get("command") or ev.get("message", "")
                commands.append({
                    "t": ev.get("t", 0.0),
                    "wallClock": ev.get("wallClock"),
                    "command": cmd_text,
                    "source": "event_log_fallback"
                })

    # 5. Load conflict_log.jsonl
    conflicts = []
    conflict_file = target_dir / "conflict_log.jsonl"
    if conflict_file.exists():
        try:
            conflicts = read_jsonl(conflict_file)
        except Exception as e:
            warnings.append(f"Failed to read conflict_log.jsonl: {str(e)}")
    else:
        # Fallback to look inside replay_track.jsonl for conflicts
        active_conflict_aircraft = set()
        for sample in track_samples:
            conflict_status = sample.get("conflictStatus") or sample.get("conflict_status") or "none"
            if conflict_status != "none" and sample.get("callsign"):
                active_conflict_aircraft.add((sample.get("t", 0.0), sample.get("callsign")))
        
        # Group conflicts by t to simulate events
        by_time = {}
        for t, callsign in active_conflict_aircraft:
            rounded_t = round(t, 1)
            if rounded_t not in by_time:
                by_time[rounded_t] = []
            by_time[rounded_t].append(callsign)
        
        for rounded_t, callsigns in sorted(by_time.items()):
            conflicts.append({
                "t": rounded_t,
                "type": "separation_conflict",
                "aircraft": callsigns,
                "message": f"Conflict detected involving: {', '.join(callsigns)}",
                "source": "replay_track_fallback"
            })

    return {
        "metadata": metadata,
        "trackSamples": track_samples,
        "events": events,
        "commands": commands,
        "conflicts": conflicts,
        "warnings": warnings
    }


#: Khoa mac dinh cho muc do boi canh — TAT CA BANG 0.
#: Dac ta v2.1 ghi ro cac yeu to nay la MUC DO 0-3 do CHUYEN GIA danh gia tinh
#: huong, KHONG suy ra duoc tu vet bay. Kich ban sinh tu ke hoach bay khong
#: mang thong tin thoi tiet / hoat dong quan su / mat san / suy giam he thong,
#: nen mac dinh phai la 0 — khong duoc doan.
MUC_DO_BOI_CANH_0 = {
    "weather": 0, "military": 0, "airport": 0, "degraded": 0, "coordination": 0,
}


def muc_do_boi_canh(nguon: dict | None) -> dict:
    """Doc muc do boi canh 0-3 tu metadata, kep ve [0,3], thieu thi 0."""
    ra = dict(MUC_DO_BOI_CANH_0)
    if not nguon:
        return ra
    for k in ra:
        v = nguon.get(k)
        if v is None:
            continue
        try:
            ra[k] = max(0, min(3, int(round(float(v)))))
        except (TypeError, ValueError):
            continue
    return ra


def _he_so(coefficients: dict, khoa: str) -> float:
    """Doc mot he so tu mo hinh, thieu thi nga ve nguon chuan chung."""
    return float(coefficients.get(khoa, HE_SO_MAC_DINH[khoa]))


# ---------------------------------------------------------------------------
# Chia tai theo CHIEU BAY cho phan khu TMC / ARR
# ---------------------------------------------------------------------------
#: Ho so luat phan vai TMC/ARR. DUY NHAT mot nguon — KHONG suy tu ten vi tri.
#: Mot phien truoc da bia luat tu ten (`tmc` -> chi luot cat) o commit `f8a4e92`
#: va tinh THIEU MOT NUA tai cua TMC; chinh tac gia da bao lai.
TEP_LUAT_TMC_ARR = "FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json"

#: Nguong phan loai leo/ha, ft/phut. Bang `--nguong-leo-ha-fpm` cua
#: `tools/tinh_atwi_moi_co_so.py` (mac dinh 300) de hai duong do cung quy uoc.
#: THAM SO, khong phai so do.
NGUONG_LEO_HA_FPM = 300.0

#: Chieu bay cua mot chuyen trong ban ghi.
CHIEU_DEN, CHIEU_DI, CHIEU_QUA = "den", "di", "qua"

#: Vi tri khong khai `phan_khu_atwi`, hoac khai ma ho so luat khong co, thi
#: phu trach CA HAI chieu — dung hanh vi truoc 30/12/2026. Mo rong ve phia an
#: toan: khong cat bot tai cua vi tri ma minh khong co luat.
CA_HAI_CHIEU = frozenset({CHIEU_DEN, CHIEU_DI, CHIEU_QUA})


def nap_luat_tmc_arr(tep: str = TEP_LUAT_TMC_ARR) -> dict:
    """Doc ho so luat chia tai TMC/ARR. Thieu tep -> {} (khong nga)."""
    try:
        with open(tep, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def chieu_phu_trach(phan_khu_atwi: str | None, luat: dict) -> frozenset[str]:
    """Vi tri o phan khu nay phu trach nhung CHIEU BAY nao.

    `phan_khu_atwi` doc thang tu `atwi_positions.json` — khai bao chinh thuc
    cua vi tri, KHONG phai suy tu ten. HAI LUOC DO cung ton tai, va ca hai deu
    CO Y (khoa boi `tests/test_atwi_phan_khu_app.py`, dung 7 vi tri):

        VVTS_TMC / VVTS_ARR            Tan Son Nhat: moi phan khu 1 EC + 1 PLC
        VVNB_TMC_EC / VVNB_ARR_EC      Noi Bai: 2 EC rieng...
        VVNB_APP_PLC                   ...nhung 1 PLC DUNG CHUNG ca hai phan khu

    CACH LAM HIEN TAI: quet CAC doan sau ICAO, lay doan DAU TIEN co mat trong
    ``chia_tai`` cua ho so, bo qua doan vai tro (`EC`/`PLC`). Nho vay Noi Bai
    duoc xu ly DAY DU — do thuc te::

        VVNB_ARR_EC  -> {den}             VVTS_ARR -> {den}
        VVNB_TMC_EC  -> ca hai chieu      VVTS_TMC -> ca hai chieu

    .. warning::
       Doan duoi day mo ta CACH DA BI LOAI BO, khong phai hanh vi hien tai.
       Mot phien khac doc nham doan nay va ket luan "Noi Bai hien KHONG huong
       co che nay" — sai. Neu con gay hieu nham thi XOA han doan nay di.

    Khong tach duoc bang `partition("_")`: lam vay thi `VVNB_ARR_EC` ra phan
    khu ``"ARR_EC"``, khong khop ho so, va CA HAI vi tri EC Noi Bai cung roi ve
    `CA_HAI_CHIEU` — tai lap dung trieu chung dang phai sua. Da thu, da bi
    `tests/test_atwi_chia_tai_theo_chieu.py` bat, da bo.

    `VVNB_APP_PLC` co chu `APP` khong nam trong `chia_tai` -> `CA_HAI_CHIEU`, va
    day la KET QUA DUNG: Noi Bai chi co 01 KSVKL hiep dong dung chung cho ca
    TMC lan ARR, nguoi do nhin ca hai luong.

    Quy tac doc tu ``<ICAO>.chia_tai.<PHAN_KHU>`` cua ho so luat:

    * co ``luong_di_phan_tram`` > 0  -> phu trach luong DI
    * ``luong`` chua ``"den"``       -> phu trach luong DEN
    * TMC con nhan "luong den vong ngoai va bay cho" (nhiem_vu), nen
      ``luong_di_phan_tram = 100`` KHONG co nghia la "chi luot di" —
      `nhan_ca_hai_chieu` trong ho so noi ro dieu do.

    Khong tra loi duoc thi tra :data:`CA_HAI_CHIEU`.
    """
    if not phan_khu_atwi or "_" not in str(phan_khu_atwi):
        return CA_HAI_CHIEU
    doan = str(phan_khu_atwi).upper().split("_")
    chia_tai = (luat.get(doan[0]) or {}).get("chia_tai") or {}
    ct = next((chia_tai[d] for d in doan[1:] if d in chia_tai), None)
    if not ct:
        return CA_HAI_CHIEU
    ra: set[str] = set()
    try:
        if float(ct.get("luong_di_phan_tram") or 0.0) > 0.0:
            ra.add(CHIEU_DI)
    except (TypeError, ValueError):
        pass
    if "den" in str(ct.get("luong") or "").lower():
        ra.add(CHIEU_DEN)
    # TMC: ho so khong dat khoa `luong` ma mo ta luong den trong `nhiem_vu`
    # ("Luong den vong ngoai va bay cho: quan ly tri hoan..."). Doc chuoi do
    # thay vi gia dinh — nhung chi de THEM chieu, khong bao gio bot.
    if CHIEU_DEN not in ra:
        for nv in (ct.get("nhiem_vu") or []):
            if "luong den" in str(nv).lower():
                ra.add(CHIEU_DEN)
                break
    if not ra:
        return CA_HAI_CHIEU
    # Chuyen bay QUA (khong len khong xuong) chi tinh cho vi tri phu trach ca
    # hai chieu: phan khu "chi luong den" khong nhan chuyen bay qua.
    if CHIEU_DEN in ra and CHIEU_DI in ra:
        ra.add(CHIEU_QUA)
    return frozenset(ra)


def chieu_tung_chuyen(track_samples: list[dict]) -> dict[str, str]:
    """Chieu bay cua TUNG callsign, suy tu chinh vet bay cua ban ghi.

    Dem so mau dang LEO va dang HA theo :data:`NGUONG_LEO_HA_FPM`; ben nao
    nhieu hon thi do la chieu cua chuyen. Hoa (hoac khong ben nao vuot nguong)
    -> :data:`CHIEU_QUA`, va chot lai bang chenh lech do cao dau-cuoi.

    VI SAO SUY TU VET CHU KHONG TU KE HOACH BAY: ham nay la ham SAN PHAM, cung
    chay cho ban ghi do chinh ung dung web sinh ra — nhung ban ghi do khong co
    ke hoach bay. Vet bay la thu DUY NHAT chac chan co mat.
    """
    leo: dict[str, int] = {}
    ha: dict[str, int] = {}
    dau: dict[str, float] = {}
    cuoi: dict[str, float] = {}
    for s in track_samples:
        cs = s.get("callsign")
        if not cs:
            continue
        try:
            vs = float(s.get("verticalSpeedFpm") or 0.0)
        except (TypeError, ValueError):
            vs = 0.0
        if vs > NGUONG_LEO_HA_FPM:
            leo[cs] = leo.get(cs, 0) + 1
        elif vs < -NGUONG_LEO_HA_FPM:
            ha[cs] = ha.get(cs, 0) + 1
        try:
            alt = float(s.get("altitudeFt") or 0.0)
        except (TypeError, ValueError):
            continue
        dau.setdefault(cs, alt)
        cuoi[cs] = alt
    ra: dict[str, str] = {}
    for cs in set(dau) | set(leo) | set(ha):
        n_leo, n_ha = leo.get(cs, 0), ha.get(cs, 0)
        if n_ha > n_leo:
            ra[cs] = CHIEU_DEN
        elif n_leo > n_ha:
            ra[cs] = CHIEU_DI
        else:
            chenh = cuoi.get(cs, 0.0) - dau.get(cs, 0.0)
            ra[cs] = (CHIEU_DEN if chenh < -1000.0
                      else CHIEU_DI if chenh > 1000.0 else CHIEU_QUA)
    return ra


def he_so_dia_phuong_hoa(coefficients: dict, levels: dict,
                         complexity_factor: float = 0.0) -> float:
    """He so dia phuong hoa theo DAC TA v2.1.

        Localized = Base x (1 + 0,18 x Weather + 0,22 x Military
                              + 0,14 x Airport_Surface + 0,30 x Degraded)

    Da sua 26/12/2026. TRUOC DO ma nhan he so voi CO NHI PHAN
    `(1.0 if window_counts[...] > 0 else 0.0)` — tuc luon coi moi tinh huong la
    MUC 1 bat ke thuc te la muc 2 hay 3. Voi dong mau W06 cua dac ta (thoi tiet
    3 + quan su 3 + suy giam 2) cach cu cho he so 1,70 thay vi 2,80, tuc THIEU
    39,3 % tai va xep nham tu Critical (103,8 %) xuong Normal (~63 %).

    Hai so hang `coordination` va `complexity` la MO RONG NGOAI dac ta — dac ta
    chi co 4 yeu to. Giu lai de khong lam hong hanh vi san co, nhung goi rieng
    de bao cao duoc ca hai chieu.

    Gia tri du phong lay tu `atwi_he_so.HE_SO_MAC_DINH`, KHONG viet lai o day.
    Truoc 29/12/2026 ham nay tu khai 0,16 / 0,12 trong khi `atwi_models.json`
    ghi 0,12 / 0,15 — xem docstring cua mo-dun do.
    """
    return (
        1.0
        + _he_so(coefficients, "weatherCoeff") * levels["weather"]
        + _he_so(coefficients, "militaryCoeff") * levels["military"]
        + _he_so(coefficients, "airportCoeff") * levels["airport"]
        + _he_so(coefficients, "degradedCoeff") * levels["degraded"]
        + _he_so(coefficients, "coordinationCoeff") * levels["coordination"]
        + _he_so(coefficients, "complexityCoeff") * complexity_factor
    )


#: Tac vu nhan THANG voi so tau bay trong cua so (xem ghi chu dai o cho tinh
#: `window_counts`). Day la cac ma phai tinh lai khi so tau bay cua mot vi tri
#: khac so tau bay cua ca co so.
MA_THEO_SO_TAU_BAY = ("SURV_SCAN", "TRAFFIC_COUNT_MONITOR")


def _tai_vi_tri(task_breakdown: list[dict], task_codes: list[str],
                aircraft_count: int, p_aircraft: int,
                coefficients: dict, context_levels: dict,
                task_definitions: list[dict]) -> float:
    """Tai (giay) cua MOT vi tri truc trong MOT cua so.

    Bang tong `totalSeconds` cua cac tac vu thuoc vi tri do — nhung hai cho
    phai tinh lai theo SO TAU BAY CUA RIENG VI TRI:

    1. :data:`MA_THEO_SO_TAU_BAY` — so lan lam tac vu bang chinh so tau bay.
    2. ``complexity_factor = so_tau_bay / 10`` — he so dia phuong hoa, anh huong
       MOI tac vu cua vi tri do, khong rieng hai ma tren.

    `p_aircraft == aircraft_count` thi ket qua trung khit phep tinh cu, nen moi
    co so khong chia phan khu TMC/ARR deu khong doi so. Da kiem bang bai
    `test_khong_chia_phan_khu_thi_so_khong_doi`.
    """
    if p_aircraft == aircraft_count:
        return sum(tb["totalSeconds"] for tb in task_breakdown
                   if tb["taskCode"] in task_codes)
    he_so = he_so_dia_phuong_hoa(coefficients, context_levels,
                                 min(3.0, p_aircraft / 10.0))
    tong = 0.0
    for tb in task_breakdown:
        if tb["taskCode"] not in task_codes:
            continue
        td = next((t for t in task_definitions
                   if t["code"] == tb["taskCode"]), None)
        if not td:
            continue
        so_lan = (p_aircraft if tb["taskCode"] in MA_THEO_SO_TAU_BAY
                  else tb["count"])
        tong += float(td.get("baseEffortSec", 0.0)) * he_so * so_lan
    return tong


def analyze_recording_atwi(recording_id: str, model_id: str, window_duration_sec: float = 300.0,
                           context_levels: dict | None = None) -> dict:
    """
    Core function that:
    1. Loads dataset using load_recording_dataset.
    2. Determines min/max time 't' across the recording.
    3. Divides simulation runtime into windows of window_duration_sec.
    4. Computes task counts for each window using Derivation Rules.
    5. Computes ATWI index, workload bands, contributors, and timeseries output.
    6. Saves output files: atwi_task_counts.json, atwi_timeseries.jsonl, atwi_result.json.
    """
    # Load model and task definitions
    try:
        from server.atwi_api import read_models, read_task_index, read_positions, clamp_number, get_atwi_band
    except (ImportError, ModuleNotFoundError):
        from .atwi_api import read_models, read_task_index, read_positions, clamp_number, get_atwi_band
    try:
        from server.compliance_airport_detector import detect_airport
    except (ImportError, ModuleNotFoundError):
        from .compliance_airport_detector import detect_airport

    # KHONG nap `he_so_dia_phuong_hoa` tu `atwi_scenario`: ham cung ten o do co
    # THU TU THAM SO NGUOC LAI — `(muc, coefficients, ...)` thay vi
    # `(coefficients, levels, ...)` — va dung bo khoa muc do khac
    # (`airportSurface` thay vi `airport`). Nap vao day se che mat ham o dau tep
    # va lam moi loi goi ben duoi truyen nham dict he so vao cho dict muc do:
    # khong bao loi, chi am tham tra ve `1 + 0,12 x do_phuc_tap` va BO SACH muc
    # do boi canh. Duong "ban ghi" dung ham o dau tep nay; duong "tep kich ban"
    # dung ham trong `atwi_scenario`.

    models = read_models()
    model = next((m for m in models if m["id"] == model_id), None)
    if not model:
        return {"error": f"ATWI model with ID '{model_id}' not found."}

    task_definitions = model.get("taskDefinitions") or read_task_index()
    coefficients = model.get("coefficients") or {}

    dataset = load_recording_dataset(recording_id)
    if "error" in dataset:
        return dataset

    # Muc do boi canh 0-3: uu tien tham so goi ham, roi den metadata cua ban
    # ghi, cuoi cung la model. Khong co o dau thi TAT CA BANG 0 — xem ghi chu
    # cua `MUC_DO_BOI_CANH_0`, day la danh gia cua chuyen gia chu khong suy ra
    # duoc tu vet bay.
    _nguon_muc_boi_canh = (
        context_levels
        or (dataset.get("metadata") or {}).get("contextLevels")
        or model.get("contextLevels"))
    context_levels = muc_do_boi_canh(_nguon_muc_boi_canh)
    #: Bao cao trung thuc nguon cua muc do, de nguoi doc biet con so boi canh la
    #: do CHUYEN GIA nhap hay chi la mac dinh 0. KHONG suy muc do tu so dem su
    #: kien: "co mot su kien thoi tiet" khong noi len do nang nhe cua no.
    context_level_source = ("nguoi_dung_nhap" if _nguon_muc_boi_canh
                            else "mac_dinh_0_khong_co_du_lieu")

    track_samples = dataset["trackSamples"]
    events = dataset["events"]
    commands = dataset["commands"]
    conflicts = dataset["conflicts"]
    warnings = list(dataset.get("warnings", []))

    if not track_samples:
        return {
            "error": "No track samples found in recording. Cannot calculate workload.",
            "warnings": warnings
        }

    # 1. Determine min_t and max_t
    t_vals = [s.get("t") for s in track_samples if s.get("t") is not None]
    t_vals += [e.get("t") for e in events if e.get("t") is not None]
    t_vals += [c.get("t") for c in commands if c.get("t") is not None]
    t_vals += [cf.get("t") for cf in conflicts if cf.get("t") is not None]

    if not t_vals:
        min_t = 0.0
        max_t = 0.0
    else:
        min_t = float(min(t_vals))
        max_t = float(max(t_vals))

    total_duration_sec = max_t - min_t
    if total_duration_sec <= 0:
        total_duration_sec = 60.0 # Default fallback
        max_t = min_t + 60.0

    # 2. Divide simulation time into windows
    num_windows = max(1, int(os.environ.get("FORCE_WINDOWS", 0)) or int(round(total_duration_sec / window_duration_sec)))
    if num_windows == 0:
        num_windows = 1

    # Ensure windows span from min_t to max_t
    windows = []
    for i in range(num_windows):
        w_start = min_t + i * window_duration_sec
        w_end = min_t + (i + 1) * window_duration_sec
        if i == num_windows - 1:
            w_end = max_t  # Extend last window to cover any rounding
        windows.append((w_start, w_end))

    # Helper regex patterns for command parsing
    patterns = {
        "VECTOR_OR_DIRECT": re.compile(r"(HDG|HEADING|DCT|DIRECT|ROUTE|TURN|LNAV)", re.IGNORECASE),
        "ALTITUDE_CHANGE": re.compile(r"(ALT|FL|CLB|DES|CLIMB|DESCEND|LEVEL)", re.IGNORECASE),
        "SPEED_CONTROL": re.compile(r"(SPD|SPEED|MACH|KT)", re.IGNORECASE),
        "HANDOFF_COORD": re.compile(r"(HANDOFF|COORD|CONTACT|FREQ|FREQUENCY|SEC)", re.IGNORECASE),
        "RUNWAY_SEQUENCE": re.compile(r"(RWY|RUNWAY|LAND|ILS|APP|APPROACH)", re.IGNORECASE),
        "WEATHER_DEVIATION": re.compile(r"(WX|WEATHER|DEV|DEVIATION|STORM)", re.IGNORECASE),
        "MILITARY_COORD": re.compile(r"(MIL|MILITARY|SUA|RESTRICTED)", re.IGNORECASE),
        "SYSTEM_DEGRADED": re.compile(r"(DEGRADED|FAIL|FAILURE|OFFLINE)", re.IGNORECASE),
        "AIRPORT_SURFACE_FEEDBACK": re.compile(r"(SURFACE|TAXI|GATE|STAND|PUSHBACK)", re.IGNORECASE),
    }

    # 2b. Detect which real airport this recording belongs to (explicit
    # metadata field, then ICAO prefix in scenario name -- never guessed),
    # and load any real controller positions defined for it. Per-position
    # workload is just the same per-window task totals below, re-summed
    # over whichever taskCodes belong to each position.
    scenario_icao, airport_detection_method = detect_airport(dataset.get("metadata"))
    positions = [p for p in read_positions() if p.get("icao") == scenario_icao] if scenario_icao else []
    position_window_loads = {p["id"]: [] for p in positions}

    # 2c. CHIEU BAY tung chuyen + chieu ma tung vi tri phu trach.
    #
    # VI SAO CAN: `aircraft_count` duoi day tinh MOT LAN cho ca co so, va truoc
    # 30/12/2026 moi vi tri dung chung con so do. Hai phan khu APP (TMC va ARR)
    # mang BO MA TAC VU Y HET NHAU, nen phep loc theo `taskCodes` o buoc tinh
    # tai tung vi tri cho ra hai con so TRUNG KHIT — do duoc trong bao cao
    # thang 11/2026: `pos-vvts-app-arr-ec` va `pos-vvts-app-tmc-ec` deu
    # 50,18 / 223,47. Ma theo ho so luat thi ARR chi nhan LUONG DEN con TMC
    # nhan CA HAI chieu, nen hai con so khong duoc phep bang nhau.
    #
    # KHONG doi gi o co so khong chia phan khu: vi tri khong khai
    # `phan_khu_atwi` (hoac ho so luat khong co phan khu do) nhan
    # `CA_HAI_CHIEU`, tuc dem dung bang `aircraft_count` nhu truoc.
    # BAN GHI DA DUOC CAT THEO PHAN KHU THI KHONG LOC CHIEU NUA — nếu không là
    # LOC HAI LAN. `tinh_atwi_moi_co_so.py --tach-phan-khu-app` tách sẵn mẫu
    # theo HINH HOC phân khu (`loai = "app_phan_khu"`), nên tập mẫu của đơn vị
    # `VVTS_ARR` đã đúng là vùng trách nhiệm ARR rồi. Lọc thêm theo chiều bay ở
    # đó sẽ bỏ nốt những chuyến ĐI bay xuyên vùng ARR — mà KSVKL ARR vẫn phải
    # nhìn chúng trên màn hình: "ARR = chỉ luồng đến" nói về TRÁCH NHIỆM dẫn
    # dắt, không phải về thứ hiện trên màn hình. Đo ngày 01/11: bỏ qua phép
    # chặn này thì `VVTS_ARR` bị trừ thêm 3–14 % (arr-ec 14,66 -> 13,92,
    # arr-plc 10,07 -> 9,22) — đúng phần bị đếm thiếu.
    #
    # Đường "tệp kịch bản"/ứng dụng web không có `coSoFTS`, nên không bị chặn —
    # đó mới là đường CẦN chia theo chiều.
    _co_so_fts = (dataset.get("metadata") or {}).get("coSoFTS") or {}
    da_cat_theo_phan_khu = str(_co_so_fts.get("loai") or "") == "app_phan_khu"
    luat_tmc_arr = nap_luat_tmc_arr()
    chieu_bay = chieu_tung_chuyen(track_samples)
    chieu_cua_vi_tri = {
        p["id"]: (CA_HAI_CHIEU if da_cat_theo_phan_khu
                  else chieu_phu_trach(p.get("phan_khu_atwi"), luat_tmc_arr))
        for p in positions}
    if da_cat_theo_phan_khu:
        warnings.append(
            f"Ban ghi nay la mot PHAN KHU da cat san theo hinh hoc "
            f"({_co_so_fts.get('khoa')}), nen KHONG ap them phep chia tai theo "
            f"chieu bay -- lam vay la loc hai lan.")
    vi_tri_chia_theo_chieu = sorted(
        p["id"] for p in positions
        if chieu_cua_vi_tri[p["id"]] != CA_HAI_CHIEU)
    if vi_tri_chia_theo_chieu and not luat_tmc_arr:
        warnings.append(
            f"Khong doc duoc '{TEP_LUAT_TMC_ARR}' -- moi vi tri tinh theo CA HAI "
            f"chieu bay (hanh vi truoc 30/12/2026).")
    if scenario_icao and not positions:
        warnings.append(f"No controller positions defined for detected airport '{scenario_icao}' -- per-position workload not available.")
    elif not scenario_icao:
        warnings.append("Could not detect the recording's airport (no 'airport' metadata field or ICAO prefix in scenario name) -- per-position workload not available.")

    # 3. Analyze each window
    timeseries_data = []
    overall_task_counts = {}  # Cumulative counts

    for i, (w_start, w_end) in enumerate(windows):
        actual_window_duration = max(1.0, w_end - w_start)
        
        # Filter data for this window
        w_tracks = [s for s in track_samples if w_start <= s.get("t", 0.0) < w_end]
        w_commands = [c for c in commands if w_start <= c.get("t", 0.0) < w_end]
        w_conflicts = [cf for cf in conflicts if w_start <= cf.get("t", 0.0) < w_end]

        # Derivation Logic:
        # A. Unique active aircraft
        active_callsigns = {s.get("callsign") for s in w_tracks if s.get("callsign")}
        aircraft_count = len(active_callsigns)

        # B. Count command types
        command_counts = {code: 0 for code in patterns.keys()}
        for cmd in w_commands:
            text = cmd.get("command") or ""
            matched = False
            for code, regex in patterns.items():
                if regex.search(text):
                    command_counts[code] += 1
                    matched = True
            if not matched:
                # If command is set but doesn't match specific, count as general vector/direct
                command_counts["VECTOR_OR_DIRECT"] += 1

        # C. Counts mapping
        # Let's derive task counts for this window
        #
        # HAI TAC VU GIAM SAT NHAN THEO SO TAU BAY — DAY LA DUNG, DUNG "SUA".
        #
        # Chuyen gia van hanh xac nhan nguyen van 27/12/2026: "chu ky quet man
        # hinh nghia la doi voi moi tau bay thi ksvkl phai nhin man hinh (doi voi
        # app, acc) con doi voi twr ngoai nhin man hinh giam sat phai nhin duong
        # chc". Tuc voi MOI tau bay, KSVKL phai nhin man hinh — nen `SURV_SCAN`
        # va `TRAFFIC_COUNT_MONITOR` nhan voi `aircraft_count` la DUNG BAN CHAT
        # KHAI THAC, khong phai mot so hang bi thoi phong.
        #
        # Cac ban bao cao truoc 27/12/2026 tung ghi day la "khiem khuyet nghiem
        # trong", lap luan rang quet man hinh la hoat dong SONG SONG nen khong
        # duoc nhan voi so muc tieu hien thi, va de xuat ba phuong an hieu chinh.
        # TOAN BO lap luan do da bi bac bo va da duoc go khoi tai lieu. Ai doc
        # lai cac ban cu thi luu y day la cho da duoc dinh chinh.
        #
        # Hau qua DUNG theo chieu nguoc lai: dai kiem soat tai san (TWR) con phai
        # NHIN DUONG CHC ngoai man hinh giam sat, ma bo ma tac vu chua tinh —
        # xem `RUNWAY_VISUAL_SCAN` trong atwi_task_index.json. Ma do da khai bao
        # nhung CHUA co don gia va CHUA co luat suy ra so lan o day, nen moi con
        # so cua TWR hien van la CAN DUOI.
        window_counts = {
            "SURV_SCAN": aircraft_count,
            "TRAFFIC_COUNT_MONITOR": aircraft_count,
            "CONFLICT_CHECK": len(w_conflicts),
            "STCA_RESPONSE": len([c for c in w_conflicts if "stca" in str(c.get("type", "")).lower() or "critical" in str(c.get("message", "")).lower()]),
            "VECTOR_OR_DIRECT": command_counts["VECTOR_OR_DIRECT"],
            "ALTITUDE_CHANGE": command_counts["ALTITUDE_CHANGE"],
            "SPEED_CONTROL": command_counts["SPEED_CONTROL"],
            "HANDOFF_COORD": command_counts["HANDOFF_COORD"],
            "RUNWAY_SEQUENCE": command_counts["RUNWAY_SEQUENCE"],
            "WEATHER_DEVIATION": command_counts["WEATHER_DEVIATION"],
            "MILITARY_COORD": command_counts["MILITARY_COORD"],
            "SYSTEM_DEGRADED": command_counts["SYSTEM_DEGRADED"],
            "AIRPORT_SURFACE_FEEDBACK": command_counts["AIRPORT_SURFACE_FEEDBACK"],
        }

        # Handle STCA fallback: if STCA response is 0 but we have conflicts, count 50% as STCA response
        if window_counts["STCA_RESPONSE"] == 0 and window_counts["CONFLICT_CHECK"] > 0:
            window_counts["STCA_RESPONSE"] = max(1, int(window_counts["CONFLICT_CHECK"] * 0.5))

        # Sap xep thu tu duong CHC: chi bom cho co so THAT SU lam viec nay.
        #
        # SUA 26/12/2026. Chu thich cu cua doan nay la "Add default seed/constant
        # tasks to make results feel real & complete" — tuc tac vu DON CHO DEP SO,
        # khong phai phep do. Va no bom vo dieu kien cho MOI co so co tau bay.
        #
        # Hau qua do duoc: voi phan khu 4 ACC Ha Noi, RUNWAY_SEQUENCE chiem
        # 15,7 % tong tai — trong khi phan khu DUONG DAI khong he sap xep duong
        # CHC. Cau hinh vi tri truc cua ACC dung dan KHONG liet ke ma nay, nhung
        # luat nay chay TRUOC khi loc theo vi tri nen van duoc tinh vao.
        #
        # Nay chi bom khi co it nhat mot vi tri truc cua co so do mang
        # RUNWAY_SEQUENCE — dai san bay (TWR) thi co, phan khu ACC thi khong.
        co_runway_seq = any("RUNWAY_SEQUENCE" in (p.get("taskCodes") or [])
                            for p in positions)
        if (co_runway_seq and window_counts["RUNWAY_SEQUENCE"] == 0
                and aircraft_count > 0):
            window_counts["RUNWAY_SEQUENCE"] = max(1, int(aircraft_count * 0.2))

        # Sum cumulative counts
        for code, cnt in window_counts.items():
            overall_task_counts[code] = overall_task_counts.get(code, 0) + cnt

        # D. Calculate Localized ATWI for this window
        # Available capacity: duration-based normalization
        # Normalization logic: base model capacity is per hour. We scale it linearly for the actual window duration!
        atco_on_pos = max(1, int(model.get("atcoOnPosition", 1)))
        avail_sec_per_hour = max(1, int(model.get("availableSecondsPerAtcoPerHour", 3600)))
        
        # Scaled available capacity: (actual_window_duration / 3600.0) * atco_on_pos * avail_sec_per_hour
        available_capacity_sec = (actual_window_duration / 3600.0) * atco_on_pos * avail_sec_per_hour
        
        # Ensure available capacity is not zero
        if available_capacity_sec <= 0:
            available_capacity_sec = 300.0

        total_localized_load_sec = 0.0
        total_localized_load_dac_ta_sec = 0.0
        task_breakdown = []

        for code, count in window_counts.items():
            task_def = next((t for t in task_definitions if t["code"] == code), None)
            if not task_def:
                continue

            base_effort = float(task_def.get("baseEffortSec", 0.0))

            # Do phuc tap la so hang MO RONG NGOAI dac ta v2.1 (dac ta chi co 4
            # yeu to Weather/Military/Airport_Surface/Degraded). Giu lai vi day
            # la yeu to DUY NHAT suy duoc tu chinh vet bay, nhung tach rieng de
            # bao cao duoc ca hai chieu: co va khong co so hang nay.
            complexity_factor = min(3.0, aircraft_count / 10.0)

            localized_single = base_effort * he_so_dia_phuong_hoa(
                coefficients, context_levels, complexity_factor)
            localized_dac_ta = base_effort * he_so_dia_phuong_hoa(
                coefficients, context_levels, 0.0)

            total_sec = localized_single * count
            total_localized_load_sec += total_sec
            total_localized_load_dac_ta_sec += localized_dac_ta * count

            task_breakdown.append({
                "taskDefinitionId": task_def["id"],
                "taskCode": code,
                "taskName": task_def["name"],
                "category": task_def["category"],
                "count": count,
                "baseEffortSec": base_effort,
                "localizedSingleTaskSec": round(localized_single, 2),
                # Con so theo DUNG dac ta v2.1 (4 yeu to, khong co so hang
                # do phuc tap mo rong) — de bao cao duoc ca hai chieu.
                "localizedSingleTaskSecDacTa": round(localized_dac_ta, 2),
                "totalSeconds": round(total_sec, 2),
                "workloadSharePercent": 0.0
            })

        # Calculate shares
        for tb in task_breakdown:
            if total_localized_load_sec > 0:
                tb["workloadSharePercent"] = round((tb["totalSeconds"] / total_localized_load_sec) * 100, 2)

        atwi_percent = (total_localized_load_sec / available_capacity_sec) * 100
        # KHONG kep tran (bo `min(150.0, ...)` ngay 26/12/2026).
        #
        # ATWI doc theo nghia NHU CAU / NANG LUC — khoi viec luu luong doi hoi
        # so voi khoi viec bien che cung cap duoc — thi khong co tran. Phan
        # vuot 100 % chinh la THIEU HUT NHAN LUC DO DUOC, va do la dai luong
        # nghien cuu dinh bien can. Phep kep cu lam mot phan khu 151 % va mot
        # phan khu 206 % hien ra y het nhau, xoa mat muc do nghiem trong.
        #
        # Chi chan duoi o 0: tai am khong co nghia vat ly.
        #
        # Giao dien khong hong: bieu do o AtwiWorkloadPage.tsx tu kep thang hien
        # thi bang `Math.min(120, bin.atwiPercent)`, va `get_atwi_band` phan
        # muc theo nguong `>= highMax` nen moi gia tri tren 150 van roi dung
        # vao muc Nguy cap.
        atwi_percent = round(max(0.0, atwi_percent), 2)
        # Con so theo DUNG 4 yeu to cua dac ta v2.1, bo so hang do phuc tap mo
        # rong. Bao cao ca hai de nguoi doc thay so hang mo rong dong gop bao
        # nhieu, thay vi phai tin mot con so duy nhat.
        atwi_percent_dac_ta = round(max(0.0,
            (total_localized_load_dac_ta_sec / available_capacity_sec) * 100), 2)

        band = get_atwi_band(atwi_percent, model.get("thresholds", {}))

        # Per-controller-position breakdown for this window: same task
        # totals as above, re-summed over each position's own taskCodes
        # and scaled by that position's own atcoCount -- not a fraction of
        # the single combined "1 ATCO does everything" figure.
        position_results = []
        for p in positions:
            # So tau bay cua RIENG vi tri nay = tau bay trong cua so MA vi tri
            # nay phu trach chieu bay cua no. Vi tri phu trach ca hai chieu thi
            # con so nay bang dung `aircraft_count`, nen co so khong chia phan
            # khu khong doi mot chu.
            p_chieu = chieu_cua_vi_tri[p["id"]]
            p_aircraft = (aircraft_count if p_chieu == CA_HAI_CHIEU else sum(
                1 for c in active_callsigns
                if chieu_bay.get(c, CHIEU_QUA) in p_chieu))
            p_load = _tai_vi_tri(task_breakdown, p["taskCodes"], aircraft_count,
                                 p_aircraft, coefficients, context_levels,
                                 task_definitions)
            p_capacity = (actual_window_duration / 3600.0) * p["atcoCount"] * avail_sec_per_hour
            # Khong kep tran — xem ghi chu tai cho tinh `atwi_percent`.
            p_atwi = round(max(0.0, (p_load / p_capacity) * 100), 2) if p_capacity > 0 else 0.0
            position_window_loads[p["id"]].append(p_load)
            position_results.append({
                "positionId": p["id"],
                "positionName": p["name"],
                "totalSeconds": round(p_load, 2),
                "availableCapacitySec": round(p_capacity, 2),
                "atwiPercent": p_atwi,
                "band": get_atwi_band(p_atwi, model.get("thresholds", {})),
                "hasMappedTasks": len(p["taskCodes"]) > 0,
                # Bao ca hai con so: nguoi doc phai thay duoc vi tri nay nhin
                # bao nhieu tau bay tren tong so cua ca co so, neu khong thi
                # "ARR thap hon TMC" khong phan biet duoc voi loi tinh.
                "activeAircraftCount": p_aircraft,
                "facilityAircraftCount": aircraft_count,
                "flowsHandled": sorted(p_chieu),
            })

        timeseries_data.append({
            "windowIndex": i,
            "startTime": round(w_start, 1),
            "endTime": round(w_end, 1),
            "timestampLabel": f"{int(w_start//60):02d}:{int(w_start%60):02d}",
            "activeAircraftCount": aircraft_count,
            "totalLocalizedLoadSec": round(total_localized_load_sec, 2),
            "totalLocalizedLoadDacTaSec": round(total_localized_load_dac_ta_sec, 2),
            "atwiPercentDacTa": atwi_percent_dac_ta,
            "contextLevels": dict(context_levels),
            "availableCapacitySec": round(available_capacity_sec, 2),
            "atwiPercent": atwi_percent,
            "band": band,
            "taskResults": task_breakdown,
            "positionResults": position_results
        })

    # 4. Save results to recording directory
    # Prepare overall result
    overall_atco_on_pos = max(1, int(model.get("atcoOnPosition", 1)))
    overall_avail_sec_per_hour = max(1, int(model.get("availableSecondsPerAtcoPerHour", 3600)))
    overall_available_capacity_sec = (total_duration_sec / 3600.0) * overall_atco_on_pos * overall_avail_sec_per_hour
    
    overall_load_sec = sum(item["totalLocalizedLoadSec"] for item in timeseries_data)
    overall_atwi = (overall_load_sec / overall_available_capacity_sec) * 100 if overall_available_capacity_sec > 0 else 0.0
    overall_atwi = round(max(0.0, overall_atwi), 2)      # khong kep tran
    overall_band = get_atwi_band(overall_atwi, model.get("thresholds", {}))

    # Overall task breakdown
    overall_breakdown = []
    for code, count in overall_task_counts.items():
        task_def = next((t for t in task_definitions if t["code"] == code), None)
        if not task_def:
            continue
        overall_breakdown.append({
            "taskDefinitionId": task_def["id"],
            "taskCode": code,
            "taskName": task_def["name"],
            "category": task_def["category"],
            "count": count,
            "totalSeconds": round(sum(
                next((tb["totalSeconds"] for tb in wd["taskResults"] if tb["taskCode"] == code), 0.0)
                for wd in timeseries_data
            ), 2),
            "workloadSharePercent": 0.0
        })

    total_shares = sum(ob["totalSeconds"] for ob in overall_breakdown)
    for ob in overall_breakdown:
        if total_shares > 0:
            ob["workloadSharePercent"] = round((ob["totalSeconds"] / total_shares) * 100, 2)

    # Sort breakdown by workload share descending
    overall_breakdown = sorted(overall_breakdown, key=lambda x: x["workloadSharePercent"], reverse=True)

    # Overall (whole-recording) summary per controller position -- the
    # number that actually answers "is THIS specific controller
    # overloaded", which the single combined ATWI% can hide.
    position_summaries = []
    for p in positions:
        p_total_load = sum(position_window_loads.get(p["id"], []))
        p_overall_capacity = (total_duration_sec / 3600.0) * p["atcoCount"] * overall_avail_sec_per_hour
        p_overall_atwi = round(max(0.0, (p_total_load / p_overall_capacity) * 100), 2) if p_overall_capacity > 0 else 0.0
        p_peak_entry = None
        for wd in timeseries_data:
            for pr in wd.get("positionResults", []):
                if pr["positionId"] == p["id"]:
                    if p_peak_entry is None or pr["atwiPercent"] > p_peak_entry["atwiPercent"]:
                        p_peak_entry = {"atwiPercent": pr["atwiPercent"], "timestampLabel": wd["timestampLabel"]}
        position_summaries.append({
            "positionId": p["id"],
            "positionName": p["name"],
            "positionNameEn": p.get("nameEn"),
            "description": p.get("description", ""),
            "atcoCount": p["atcoCount"],
            "taskCodes": p["taskCodes"],
            "hasMappedTasks": len(p["taskCodes"]) > 0,
            "totalLocalizedLoadSec": round(p_total_load, 2),
            "availableCapacitySec": round(p_overall_capacity, 2),
            "overallAtwiPercent": p_overall_atwi,
            "overallBand": get_atwi_band(p_overall_atwi, model.get("thresholds", {})),
            "peakAtwiPercent": p_peak_entry["atwiPercent"] if p_peak_entry else 0.0,
            "peakTimeLabel": p_peak_entry["timestampLabel"] if p_peak_entry else None,
            # Chieu bay vi tri nay phu trach + nguon cua luat do. Phai bao ra:
            # mot con so ARR thap hon TMC thi nguoi doc can biet no thap vi
            # phan vai, khong phai vi tinh thieu.
            "flowsHandled": sorted(chieu_cua_vi_tri[p["id"]]),
            "flowSplitApplied": chieu_cua_vi_tri[p["id"]] != CA_HAI_CHIEU,
            "flowRuleSource": (TEP_LUAT_TMC_ARR
                               if chieu_cua_vi_tri[p["id"]] != CA_HAI_CHIEU
                               else ""),
        })

    disclaimer = (
        "ATWI is a simulation workload indicator for decision-support only. It is not an operational "
        "ATC tool, not a training simulator, not a safety approval, and not for individual controller "
        "performance assessment."
    )

    result = {
        "recordingId": recording_id,
        "modelId": model_id,
        "modelName": model["name"],
        "modelVersion": model["metadata"]["version"],
        "modelStatus": model["metadata"]["status"],
        "approvedForKpi": model["metadata"]["approvedForKpi"],
        "simulationDurationSec": round(total_duration_sec, 2),
        "minT": round(min_t, 2),
        "maxT": round(max_t, 2),
        "windowDurationSec": window_duration_sec,
        "totalLocalizedLoadSec": round(overall_load_sec, 2),
        "availableCapacitySec": round(overall_available_capacity_sec, 2),
        "overallAtwiPercent": overall_atwi,
        "overallBand": overall_band,
        "taskResults": overall_breakdown,
        "timeseries": timeseries_data,
        "generatedAt": datetime.datetime.now().isoformat() + "Z",
        "disclaimer": disclaimer,
        "warnings": warnings,
        "controllerPositionId": "COMBINED_TMA",
        "controllerPositionName": "Combined TSN & LT TMA",
        "calculationMode": "By Controller Position",
        "durationSec": round(total_duration_sec, 2),
        "capacityScalingMethod": "window_duration",
        "scenarioIcao": scenario_icao,
        "airportDetectionMethod": airport_detection_method,
        "positions": position_summaries,
        "contextLevelSource": context_level_source,
        "contextLevels": dict(context_levels),
    }
    if context_level_source != "nguoi_dung_nhap":
        warnings.append(
            "Muc do boi canh (thoi tiet / quan su / mat dat / suy giam he thong) "
            "KHONG duoc cung cap nen tat ca bang 0, tuc he so dia phuong hoa "
            "bang dung 1,0. Vet bay khong chua thong tin de suy ra muc do, va "
            "muc do la danh gia cua chuyen gia. Truyen `contextLevels` neu can "
            "danh gia dung dac ta v2.1.")

    # Write output files to simulation results folder
    target_dir = safe_resolve_recording_path(recording_id)

    # A. atwi_task_counts.json
    try:
        with open(target_dir / "atwi_task_counts.json", "w", encoding="utf-8") as f:
            json.dump(overall_task_counts, f, indent=2, ensure_ascii=False)
    except Exception as e:
        warnings.append(f"Failed to save atwi_task_counts.json: {str(e)}")

    # B. atwi_timeseries.jsonl
    try:
        with open(target_dir / "atwi_timeseries.jsonl", "w", encoding="utf-8") as f:
            for item in timeseries_data:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
    except Exception as e:
        warnings.append(f"Failed to save atwi_timeseries.jsonl: {str(e)}")

    # C. atwi_result.json
    try:
        with open(target_dir / "atwi_result.json", "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
    except Exception as e:
        warnings.append(f"Failed to save atwi_result.json: {str(e)}")

    # Update metadata to show analysis completed
    metadata_file = target_dir / "run_metadata.json"
    if metadata_file.exists():
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            metadata["postRunAnalyticsStatus"] = "completed"
            metadata["atwiAnalysisDate"] = datetime.datetime.now().isoformat() + "Z"
            metadata["atwiModelId"] = model_id
            metadata["overallAtwiPercent"] = overall_atwi
            with open(metadata_file, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
        except Exception as e:
            warnings.append(f"Failed to update run_metadata.json: {str(e)}")

    return result
