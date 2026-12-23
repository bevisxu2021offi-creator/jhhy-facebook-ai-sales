param([string]$Action)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8='1'
Set-Location (Split-Path $PSScriptRoot)
foreach ($cmd in 'py','python','python3') {
  if (Get-Command $cmd -ErrorAction SilentlyContinue) {
    foreach ($v in '3.12','3.13','3.14') {
      $opts=@()
      if ($cmd -eq 'py') { $opts=@("-$v") }
      & $cmd @opts -c "import sys;sys.exit(not ((3,12)<=sys.version_info[:2]<=(3,14)))"
      if ($LASTEXITCODE -eq 0) { & $cmd @opts scripts/local.py $Action;exit $LASTEXITCODE }
      if ($cmd -ne 'py') { break }
    }
  }
}
if (Get-Command uv -ErrorAction SilentlyContinue) { & uv run --no-project --python 3.12 scripts/local.py $Action;exit $LASTEXITCODE }
$arch='x86_64'
$digest='4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'
if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
 $arch='aarch64'
 $digest='8499027486706f43a068b484e8ff22cc2eafe84d9207da46de848832544ff404'
}
$tools=Join-Path $env:LOCALAPPDATA 'JHHY Sales Assistant\tools'
$exe=Join-Path $tools 'uv-0.14.0.exe'
if (!(Test-Path $exe)) {
 New-Item -ItemType Directory -Force $tools | Out-Null
 $temp=Join-Path $env:TEMP ([Guid]::NewGuid().ToString())
 New-Item -ItemType Directory $temp | Out-Null
 $archive=Join-Path $temp 'uv.zip'
 Invoke-WebRequest -UseBasicParsing "https://github.com/astral-sh/uv/releases/download/0.14.0/uv-$arch-pc-windows-msvc.zip" -OutFile $archive
 if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $digest) {throw 'Checksum mismatch'}
 Expand-Archive -Path $archive -DestinationPath $temp
 Move-Item (Join-Path $temp 'uv.exe') $exe
}
& $exe run --no-project --python 3.12 scripts/local.py $Action
exit $LASTEXITCODE
