[CmdletBinding()]
param([Parameter(Mandatory)] [string]$Endpoint, [Parameter(Mandatory)] [string]$PromptFile, [Parameter(Mandatory)] [string]$OutDir)
# Audio on the Pika API (Lyria, ElevenLabs sfx...). Endpoint like google/lyria-3-pro/text-to-audio. Key from DPAPI, never printed.
$ErrorActionPreference = 'Stop'; $api = 'https://api.dev.pika.art'
$secret = $env:PIKA_API_KEY
if ([string]::IsNullOrWhiteSpace($secret)) { $secret = [System.Net.NetworkCredential]::new('', ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'PikaCodex/api-key.dpapi')).Trim() | ConvertTo-SecureString)).Password }
$h = @{ 'X-API-Key' = $secret }; New-Item -ItemType Directory -Force $OutDir | Out-Null
$prompt = [string][IO.File]::ReadAllText($PromptFile)
$body = [Text.Encoding]::UTF8.GetBytes((@{ prompt = $prompt } | ConvertTo-Json))
$job = Invoke-RestMethod -Method Post -Uri "$api/v1/media/$Endpoint" -Headers ($h + @{ 'Idempotency-Key' = [guid]::NewGuid().ToString() }) -ContentType 'application/json' -Body $body
do { Start-Sleep -Seconds 5; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h } while ($job.status -in 'queued','running')
$name = [IO.Path]::GetFileNameWithoutExtension($PromptFile)
if ($job.status -ne 'completed') { "FAILED: $($job.error.code) $($job.error.message)"; exit 1 }
$url = ([regex]::Match(($job.output | ConvertTo-Json -Depth 8), 'https://[^"]+')).Value
$ext = if ($url -match '\.(mp3|wav|flac|ogg|m4a)') { $Matches[1] } else { 'mp3' }
$out = Join-Path $OutDir "$name.$ext"; Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $out
for ($i = 0; $i -lt 4 -and $job.billing.state -eq 'pending'; $i++) { Start-Sleep 2; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h }
@{ job = $job.id; endpoint = $Endpoint; prompt_file = $PromptFile; output = $out; billing = $job.billing; result = $job.output } | ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 (Join-Path $OutDir "$name.receipt.json")
"saved=$out charge_usd=$(if ($job.billing.charge_micro_usd -ne $null) { $job.billing.charge_micro_usd / 1e6 } else { 'n/a' })"
