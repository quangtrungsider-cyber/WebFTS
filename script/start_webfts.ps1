# Khoi dong WebFTS (WebATM.py) - dung cho Task Scheduler chay khi dang nhap.
#
# Script nay:
#   - Kiem tra cong 8082 da co ai chiem chua (tranh chay hai ban cung luc)
#   - Doi o dia/thu muc du an san sang (khi bat may, o D: co the chua mount)
#   - Chay ung dung bang Python cua moi truong ao (KHONG dung "py" -- tren may
#     nay "py" tro toi mot ban Python da bi xoa)
#   - Ghi log ra logs\webfts_startup.log, giu lai 5 ban gan nhat
#
# VI SAO CHI KHOI DONG MOT MINH WebATM.py?
# Khac voi start-webatm.ps1 o thu muc goc (ban chay tay, khoi dong 4 thanh
# phan), o day chi can mot. Ba thanh phan con lai da duoc lo san -- da kiem
# chung ngay 2026-12-14, khong phai suy doan:
#
#   - Vatm-Engine (BlueSky.py, cong 11000/11001): WebATM.py TU khoi dong no
#     neu cong 11000 con trong -- xem WebATM/main.py dong 45-71.
#   - Cloudflare Tunnel (dua ra https://fts.vatmfts.com): da cai thanh
#     Windows Service ten "Cloudflared", StartType = Automatic, nen Windows
#     tu chay truoc ca khi dang nhap.
#   - Node API cong 4000 (FTS Server/server.ts, /api/aerodrome-layout/*):
#     KHONG can. Giao dien goi duong dan tuong doi '/api/aerodrome-layout'
#     (frontend/src/services/aerodromeLayoutApi.ts) nen request di vao Flask
#     cong 8082, va Flask da co du ca 7 endpoint trong
#     WebATM/server/aerodrome_layout_api.py. Ban Node la ban cu con sot lai.
#
# Neu sau nay giao diện doi sang goi thang cong 4000 thi phai them no vao day.
#
# QUAN TRONG -- khong dung "& $Python $App *>&1 | ForEach-Object { ... }" de
# bat output: duoi phien AN cua Task Scheduler (khong co console that), kieu
# dan output qua pipeline tuong tac nay da lam tien trinh Python TREO CUNG
# truoc khi kip mo cong (0% CPU, khong bao gio toi dong log ke tiep) -- du
# chinh ung dung nay chay binh thuong khi goi truc tiep tu dong lenh co
# console that. Dung Start-Process voi -RedirectStandardOutput/-Error ghi
# THANG ra file (khong qua pipe cua PowerShell) de tranh loi nay.
#
# Chay thu bang tay:
#   powershell -ExecutionPolicy Bypass -File "D:\Coding\Dự án FTS\WebFTS v4\script\start_webfts.ps1"

$ErrorActionPreference = 'Stop'

$Root    = Split-Path -Parent $PSScriptRoot      # goc du an
$Python  = Join-Path $Root '.venv\Scripts\python.exe'
$App     = Join-Path $Root 'WebATM.py'
$LogDir  = Join-Path $Root 'logs'
$LogFile = Join-Path $LogDir 'webfts_startup.log'
$Port    = 8082

function Ghi([string]$msg) {
    $dong = "{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Write-Output $dong
    try { Add-Content -LiteralPath $LogFile -Value $dong -Encoding utf8 } catch { }
}

# --- Chuan bi thu muc log, xoay vong giu 5 ban ---------------------------
if (-not (Test-Path -LiteralPath $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}
if ((Test-Path -LiteralPath $LogFile) -and ((Get-Item -LiteralPath $LogFile).Length -gt 2MB)) {
    $cu = Join-Path $LogDir ("webfts_startup_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
    Move-Item -LiteralPath $LogFile -Destination $cu -Force
    Get-ChildItem -LiteralPath $LogDir -Filter 'webfts_startup_*.log' |
        Sort-Object LastWriteTime -Descending | Select-Object -Skip 5 |
        Remove-Item -Force -ErrorAction SilentlyContinue
}

Ghi "=== Task Scheduler goi start_webfts.ps1 ==="

# --- Doi thu muc du an san sang ------------------------------------------
# Khi may vua khoi dong, o dia D: co the chua san sang ngay.
$san_sang = $false
foreach ($lan in 1..30) {
    if ((Test-Path -LiteralPath $App) -and (Test-Path -LiteralPath $Python)) { $san_sang = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $san_sang) {
    Ghi "LOI: sau 60 giay van khong thay $App hoac $Python -- dung lai."
    exit 1
}

# --- Da co ban nao dang chay chua? ---------------------------------------
# Script nay con duoc goi lai dinh ky (xem trigger lap trong
# cai_dat_tu_khoi_dong.ps1) de lam nhiem vu canh gac: neu ung dung da chet thi
# dung no len lai. Nen doan nay phai tra loi dung cau hoi "ung dung co dang
# PHUC VU khong", chu khong chi "cong co ai giu khong" -- mot tien trinh treo
# van giu cong nhung khong tra loi request nao.
$dang_chay = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($dang_chay) {
    $pid_giu = $dang_chay[0].OwningProcess
    $p = Get-Process -Id $pid_giu -ErrorAction SilentlyContinue
    $ten = if ($p) { $p.ProcessName } else { '?' }

    # Hoi thang bang HTTP. Ma tra ve la gi cung duoc (200, 302 chuyen sang
    # trang dang nhap...) -- mien la co tra loi thi ung dung con song.
    $con_song = $false
    try {
        Invoke-WebRequest -Uri ("http://127.0.0.1:{0}/" -f $Port) -UseBasicParsing `
            -TimeoutSec 10 -MaximumRedirection 0 -ErrorAction Stop | Out-Null
        $con_song = $true
    } catch {
        # Loi do ma HTTP (404/401/302...) van chung to ung dung dang tra loi.
        if ($_.Exception.Response) { $con_song = $true }
    }

    if ($con_song) {
        Ghi ("Cong {0} dang duoc phuc vu binh thuong (PID {1} - {2}). Khong chay them ban nua." -f $Port, $pid_giu, $ten)
    } else {
        Ghi ("CANH BAO: PID {0} ({1}) van giu cong {2} nhung KHONG tra loi HTTP sau 10 giay -- nhieu kha nang da treo." -f $pid_giu, $ten, $Port)
        Ghi ("         Script nay KHONG tu giet tien trinh do (tranh giet nham ban dang chay tay)." )
        Ghi ("         Xu ly bang tay: chay stop-webatm.bat roi start-webatm.bat o thu muc goc.")
    }
    exit 0
}

# --- Chuan bi file log rieng cho output cua ung dung (xoay vong giu 5 ban) --
$AppOutLog = Join-Path $LogDir 'webfts_app_stdout.log'
$AppErrLog = Join-Path $LogDir 'webfts_app_stderr.log'
foreach ($f in @($AppOutLog, $AppErrLog)) {
    if ((Test-Path -LiteralPath $f) -and ((Get-Item -LiteralPath $f).Length -gt 5MB)) {
        $cu = $f -replace '\.log$', ("_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
        Move-Item -LiteralPath $f -Destination $cu -Force
        Get-ChildItem -LiteralPath $LogDir -Filter ((Split-Path -Leaf $f) -replace '\.log$', '_*.log') |
            Sort-Object LastWriteTime -Descending | Select-Object -Skip 5 |
            Remove-Item -Force -ErrorAction SilentlyContinue
    }
}

# --- Chay ung dung --------------------------------------------------------
Ghi "Khoi dong: $Python $App (stdout -> $AppOutLog, stderr -> $AppErrLog)"
Set-Location -LiteralPath $Root
$env:PYTHONUTF8 = '1'          # duong dan du an co dau tieng Viet
$env:PYTHONIOENCODING = 'utf-8'

$proc = Start-Process -FilePath $Python -ArgumentList @("`"$App`"") -WorkingDirectory $Root `
    -RedirectStandardOutput $AppOutLog -RedirectStandardError $AppErrLog `
    -NoNewWindow -PassThru -Wait

Ghi "Ung dung da dung (ma thoat $($proc.ExitCode))."
exit $proc.ExitCode
