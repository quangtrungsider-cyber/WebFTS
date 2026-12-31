# Khoi dong lai toan bo he WebFTS: WebATM (cong 8082) + Vatm-Engine (11000/11001).
#
# VI SAO KHONG DUNG Stop-ScheduledTask
# ------------------------------------
# Ca he nam trong MOT cay tien trinh duoi goc conhost.exe --headless:
#
#   conhost.exe
#     powershell.exe  (script/start_webfts.ps1)
#       python WebATM.py
#         python WebATM.py        <- giu cong 8082
#           python BlueSky.py
#             python BlueSky.py   <- giu cong 11000/11001
#
# Stop-ScheduledTask dung TAC VU chu khong giet CAY. The hien cu van song, nen
# moi lan chay lai task deu tra LastTaskResult 2147946720 ("da co the hien dang
# chay") va KHONG lam gi ca. Nhin "State: Running" rat de tuong da khoi dong
# lai -- do dung la chuyen xay ra ngay 30/12/2026.
#
# Cach dung: taskkill /F /T vao PID conhost GOC, roi Start-ScheduledTask.
#
# /F LA BAT BUOC. Taskkill khong /F gui su kien console; ca cay chung mot
# console nen moi tien trinh cung chet mang 0xC000013A (STATUS_CONTROL_C_EXIT)
# khong traceback. Day cung la ly do dong mot cua so console giet ca he.
#
# Chay:
#   powershell -NoProfile -ExecutionPolicy Bypass -File "script\khoi_dong_lai_webfts.ps1"

# KHONG dat $ErrorActionPreference = 'Stop'.
#
# Voi 'Stop', mot loi KHONG DUNG cua bat ky cmdlet nao cung lam script chet
# ngang. Nang hon: PowerShell 5.1 bien stderr cua chuong trinh ngoai (taskkill)
# thanh NativeCommandError, nen chinh buoc quan trong nhat co the vang ra loi
# vi mot dong canh bao vo hai. Script tu kiem tung buoc va tu quyet dinh.
$ErrorActionPreference = 'Continue'

# Nhat ky. Lan chay 30/12/2026 that bai ma KHONG DE LAI DAU VET NAO, nen khong
# ai biet no dung o buoc nao. Duong dan log phai THUAN ASCII: thu muc du an co
# dau va o day KHONG sinh duoc ten ngan 8.3 (da do), nen ghi log vao do la tu
# chuoc lay dung van de dang tranh.
$NHAT_KY = Join-Path $env:USERPROFILE 'khoi_dong_lai_webfts.log'
try { Start-Transcript -Path $NHAT_KY -Append -Force | Out-Null } catch { }
Write-Host "Nhat ky ghi vao: $NHAT_KY"
Write-Host ""

# Moi loi ra deu phai dong nhat ky, neu khong tep log se cut giua chung va
# chinh cho that bai lai la cho khong duoc ghi.
function Ket-Thuc($ma) {
    Write-Host ""
    Write-Host "(nhat ky day du: $NHAT_KY)"
    try { Stop-Transcript | Out-Null } catch { }
    exit $ma
}
$TEN_TAC_VU = 'WebFTS - tu khoi dong'
$CHO_CHET_S = 20
$CHO_SONG_S = 90

function Cong-PID($cong) {
    $c = Get-NetTCPConnection -LocalPort $cong -State Listen -ErrorAction SilentlyContinue |
         Select-Object -First 1
    if ($c) { return [int]$c.OwningProcess }
    return $null
}

Write-Host "Tai khoan dang chay: $([Security.Principal.WindowsIdentity]::GetCurrent().Name)"
Write-Host ""

# --- 1. Ghi lai hien trang TRUOC ----------------------------------------
$truoc = @{}
foreach ($c in 8082, 11000, 11001) { $truoc[$c] = Cong-PID $c }
Write-Host "=== Truoc khi dung ==="
foreach ($c in 8082, 11000, 11001) {
    if ($truoc[$c]) { Write-Host ("  cong {0} -> PID {1}" -f $c, $truoc[$c]) }
    else            { Write-Host ("  cong {0} -> khong ai giu" -f $c) }
}

if (-not $truoc[8082]) {
    Write-Host ""
    Write-Host "Khong ai giu cong 8082 -- dich vu dang TAT. Bo qua buoc giet, chi khoi dong."
    $goc = $null
} else {
    # --- 2. Lan nguoc len conhost goc -----------------------------------
    # Tra lai moi lan chay, KHONG ghi cung PID: PID doi sau moi lan khoi dong.
    Write-Host ""
    Write-Host "=== Lan nguoc cay tu cong 8082 ==="
    $cur = $truoc[8082]
    $goc = $null
    for ($i = 0; $i -lt 12; $i++) {
        $p = Get-CimInstance Win32_Process -Filter "ProcessId = $cur" -ErrorAction SilentlyContinue
        if (-not $p) { break }
        Write-Host ("  PID {0,-6} {1,-16} cha: {2}" -f $p.ProcessId, $p.Name, $p.ParentProcessId)
        if ($p.Name -eq 'conhost.exe') { $goc = [int]$p.ProcessId; break }
        $cur = [int]$p.ParentProcessId
        if (-not $cur -or $cur -eq 0) { break }
    }

    if (-not $goc) {
        Write-Host ""
        Write-Host "DUNG LAI: khong tim thay conhost goc."
        Write-Host "Giet mo co the bo sot engine hoac giet nham thu khac. Bao lai Claude."
        Ket-Thuc 1
    }

    # --- 3. Giet ca cay -------------------------------------------------
    Write-Host ""
    Write-Host "=== Giet cay tu goc conhost PID $goc ==="
    & taskkill.exe /F /T /PID $goc
    $ma = $LASTEXITCODE
    Write-Host "  taskkill tra ma: $ma"
    if ($ma -ne 0) {
        Write-Host ""
        Write-Host "DUNG LAI: taskkill that bai."
        Write-Host "Thuong gap: dang o tai khoan khac chu tien trinh (VATM\trunglq) -> Access Denied."
        Write-Host "Mo PowerShell bang dung tai khoan do, hoac chay voi quyen quan tri."
        Ket-Thuc 1
    }

    # --- 4. Cho cong duoc tra lai --------------------------------------
    Write-Host ""
    Write-Host "=== Cho cong duoc giai phong (toi da $CHO_CHET_S giay) ==="
    $het = (Get-Date).AddSeconds($CHO_CHET_S)
    while ((Get-Date) -lt $het) {
        if (-not (Cong-PID 8082) -and -not (Cong-PID 11000) -and -not (Cong-PID 11001)) { break }
        Start-Sleep -Milliseconds 500
    }
    $con = @(8082, 11000, 11001) | Where-Object { Cong-PID $_ }
    if ($con) {
        Write-Host "DUNG LAI: cong $($con -join ', ') VAN con bi giu sau $CHO_CHET_S giay."
        Write-Host "Khong khoi dong tiep -- khoi dong luc nay se dung cong va hong lang."
        Ket-Thuc 1
    }
    Write-Host "  ca ba cong da duoc tra lai"
}

# --- 5. Khoi dong lai ----------------------------------------------------
Write-Host ""
Write-Host "=== Khoi dong tac vu ==="
Start-ScheduledTask -TaskName $TEN_TAC_VU
Write-Host "  da goi Start-ScheduledTask"

# --- 6. Cho song lai, va KIEM CHUNG thay vi tin ------------------------
Write-Host ""
Write-Host "=== Cho dich vu song lai (toi da $CHO_SONG_S giay) ==="
$het = (Get-Date).AddSeconds($CHO_SONG_S)
while ((Get-Date) -lt $het) {
    if ((Cong-PID 8082) -and (Cong-PID 11000)) { break }
    Start-Sleep -Seconds 2
}

Write-Host ""
Write-Host "=== Sau khi khoi dong ==="
$ok = $true
foreach ($c in 8082, 11000, 11001) {
    $moi = Cong-PID $c
    if (-not $moi) {
        Write-Host ("  cong {0} -> CHUA AI GIU   <<< CHUA LEN" -f $c)
        $ok = $false
    } elseif ($truoc[$c] -and $moi -eq $truoc[$c]) {
        # Day la cai bay chinh: PID khong doi nghia la tien trinh CU van song,
        # tuc chua he khoi dong lai, du moi buoc tren deu bao thanh cong.
        Write-Host ("  cong {0} -> PID {1} (Y HET truoc)   <<< CHUA KHOI DONG LAI" -f $c, $moi)
        $ok = $false
    } else {
        Write-Host ("  cong {0} -> PID {1} (truoc: {2})   OK" -f $c, $moi, $truoc[$c])
    }
}

# Ma ket qua cua tac vu: 2147946720 nghia la lenh khoi dong bi tu choi vi the
# hien cu con song -- dung thu can doc khi moi thu khac trong nhu da chay.
$info = Get-ScheduledTaskInfo -TaskName $TEN_TAC_VU -ErrorAction SilentlyContinue
if ($info) {
    Write-Host ""
    Write-Host "  tac vu chay luc : $($info.LastRunTime)"
    Write-Host "  ma ket qua      : $($info.LastTaskResult)"
    if ($info.LastTaskResult -eq 2147946720) {
        Write-Host "  (2147946720 = bi tu choi vi the hien cu con chay)"
        $ok = $false
    }
}

Write-Host ""
if ($ok) {
    Write-Host "XONG: dich vu da khoi dong lai bang tien trinh MOI."
    Ket-Thuc 0
}
Write-Host "CHUA XONG: xem dong co dau <<< o tren. Dung coi la da khoi dong lai."
Ket-Thuc 1
