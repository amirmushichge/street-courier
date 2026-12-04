[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]$Image,
    [Parameter(Mandatory)] [string]$PromptFile,
    [Parameter(Mandatory)] [string]$OutDir,
    [string]$RefImage = '',
    [string]$Aspect = '16:9'
)
# Style frame via Nano Banana (Gemini 3 Pro Image edit) on the Pika API.
# Key: $env:PIKA_API_KEY or the DPAPI file used by earlier projects. Never printed.
$ErrorActionPreference = 'Stop'
$api = 'https://api.dev.pika.art'
$secret = $env:PIKA_API_KEY
if ([string]::IsNullOrWhiteSpace($secret)) {
    $p = Join-Path $env:LOCALAPPDATA 'PikaCodex/api-key.dpapi'
    $secure = (Get-Content -Raw -LiteralPath $p).Trim() | ConvertTo-SecureString
    $secret = [System.Net.NetworkCredential]::new('', $secure).Password
}
$h = @{ 'X-API-Key' = $secret }
New-Item -ItemType Directory -Force $OutDir | Out-Null

$bal = Invoke-RestMethod -Uri "$api/billing/balance" -Headers $h
"balance_usd=$([math]::Round($bal.balance_micro_usd / 1e6, 2))"

$bytes = [IO.File]::ReadAllBytes($Image)
$up = Invoke-RestMethod -Method Post -Uri "$api/v1/media/uploads" -Headers $h -ContentType 'application/json' `
    -Body (@{ content_type = 'image/png'; size_bytes = $bytes.Length } | ConvertTo-Json)
$putHeaders = @{}
$up.headers.PSObject.Properties | ForEach-Object { if ($_.Name -notin 'Content-Type','Content-Length') { $putHeaders[$_.Name] = $_.Value } }
Invoke-WebRequest -UseBasicParsing -Method Put -Uri $up.upload_url -Headers $putHeaders -ContentType $up.headers.'Content-Type' -Body $bytes | Out-Null

$urls = @([string]$up.url)
if ($RefImage) {   # optional second image: identity/look reference (e.g. the hero car seen in another style frame)
    $rb = [IO.File]::ReadAllBytes($RefImage)
    $ru = Invoke-RestMethod -Method Post -Uri "$api/v1/media/uploads" -Headers $h -ContentType 'application/json' -Body (@{ content_type = 'image/png'; size_bytes = $rb.Length } | ConvertTo-Json)
    $rh = @{}; $ru.headers.PSObject.Properties | ForEach-Object { if ($_.Name -notin 'Content-Type','Content-Length') { $rh[$_.Name] = $_.Value } }
    Invoke-WebRequest -UseBasicParsing -Method Put -Uri $ru.upload_url -Headers $rh -ContentType $ru.headers.'Content-Type' -Body $rb | Out-Null
    $urls += [string]$ru.url
}
$prompt = [string][IO.File]::ReadAllText($PromptFile)
$body = [Text.Encoding]::UTF8.GetBytes((@{ prompt = $prompt; num_images = 1; aspect_ratio = $Aspect; output_format = 'png'; resolution = '2K'; image_urls = $urls } | ConvertTo-Json))
$job = Invoke-RestMethod -Method Post -Uri "$api/v1/media/google/gemini-3-pro-image/image-to-image" -Headers ($h + @{ 'Idempotency-Key' = [guid]::NewGuid().ToString() }) -ContentType 'application/json' -Body $body
"job=$($job.id) status=$($job.status)"
do { Start-Sleep -Seconds 5; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h } while ($job.status -in 'queued','running')
if ($job.status -ne 'completed') { "FAILED: $($job.error.code) $($job.error.message)"; exit 1 }
$name = [IO.Path]::GetFileNameWithoutExtension($PromptFile)
$out = Join-Path $OutDir "$name.png"
Invoke-WebRequest -UseBasicParsing -Uri $job.output.images[0].url -OutFile $out
for ($i = 0; $i -lt 4 -and $job.billing.state -eq 'pending'; $i++) { Start-Sleep 2; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h }
@{ job = $job.id; prompt_file = $PromptFile; source = $Image; output = $out; billing = $job.billing } | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $OutDir "$name.receipt.json")
"saved=$out charge_usd=$(if ($job.billing.charge_micro_usd -ne $null) { $job.billing.charge_micro_usd / 1e6 } else { 'n/a' })"
