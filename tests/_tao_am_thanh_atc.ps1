# Sinh tep WAV chua giong doc huan lenh ATC bang bo tong hop giong noi co san
# tren Windows (System.Speech). Dung cho tests/test_stt.py va cho phep do thuc te
# do tre phien am ma khong can thu am tay.
#
#   powershell -ExecutionPolicy Bypass -File tests/_tao_am_thanh_atc.ps1 -OutDir <thu muc>
#
# Khong co giong en-US nao cai dat thi script tra ve ma thoat 2; phia Python se
# bo qua cac ca test can am thanh that thay vi gia vo da test.

param(
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$Text = "VJC890, turn left heading two three four.",
    [string]$Name = "clearance",
    [int]$Rate = -1
)

Add-Type -AssemblyName System.Speech

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice = $synth.GetInstalledVoices() |
    Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } |
    Select-Object -First 1

if ($null -eq $voice) {
    Write-Error "Khong tim thay giong doc tieng Anh nao tren may nay."
    exit 2
}

$synth.SelectVoice($voice.VoiceInfo.Name)
$synth.Rate = $Rate

if (-not (Test-Path $OutDir)) {
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
}

$path = Join-Path $OutDir "$Name.wav"
$synth.SetOutputToWaveFile($path)
$synth.Speak($Text)
$synth.SetOutputToNull()
$synth.Dispose()

Write-Output $path
