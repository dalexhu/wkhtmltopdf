$ErrorActionPreference = 'Stop'
New-Item -Type Directory -Force dist | Out-Null
$zip = Join-Path $PWD 'dist/wkhtmltox-0.12.6-5.windows11-x64.zip'
$work = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -Type Directory $work | Out-Null
Copy-Item LICENSE $work
Push-Location $work
try {
    curl.exe -fsSL --retry 3 https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6-1/wkhtmltox-0.12.6-1.mxe-cross-win64.7z -o win.7z
    if ((Get-FileHash win.7z).Hash -ne '6ce994c89d5f6018fa158e149a2de8fbbbeb14d8ff5cb656c89893bc556e0557') { throw 'Invalid archive' }
    tar.exe -xf win.7z
    if ($LASTEXITCODE) { throw 'Extraction failed' }
    Copy-Item LICENSE wkhtmltox
    Compress-Archive wkhtmltox $zip -Force
    Expand-Archive $zip check
    $bin = '.\check\wkhtmltox\bin'
    foreach ($tool in 'wkhtmltopdf','wkhtmltoimage') {
        $version = & "$bin\$tool.exe" --version
        Write-Host $version
        if ($LASTEXITCODE -or $version -notmatch 'with patched qt') { throw "Failed $tool" }
    }
    Set-Content a.html '<html><body>First report</body></html>' -Encoding ascii
    Set-Content b.html '<html><body>Second report</body></html>' -Encoding ascii
    & "$bin\wkhtmltopdf.exe" -q --header-center ReportHeader --footer-center 'Page [page] of [topage]' a.html b.html report.pdf
    if ($LASTEXITCODE -or (Get-Item report.pdf).Length -lt 1000) { throw 'PDF failed' }
    & "$bin\wkhtmltoimage.exe" -q a.html report.png
    if ($LASTEXITCODE -or (Get-Item report.png).Length -lt 1000) { throw 'PNG failed' }
} finally {
    Pop-Location
    Remove-Item -Recurse -Force $work
}
