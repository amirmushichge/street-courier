[CmdletBinding()]
param([Parameter(Mandatory)] [string]$PromptFile, [Parameter(Mandatory)] [string]$OutDir, [string]$Aspect = '4:5', [string]$Model = 'gemini-3-pro-image')
# Text-to-image on the Pika API. Key from DPAPI, never printed.
$ErrorActionPreference = 'Stop'; $api = 'https://api.dev.pika.art'
$secret = $env:PIKA_API_KEY
if ([string]::IsNullOrWhiteSpace($secret)) { $secret = [System.Net.NetworkCredential]::new('', ((Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'PikaCodex/api-key.dpapi')).Trim() | ConvertTo-SecureString)).Password }
$h = @{ 'X-API-Key' = $secret }; New-Item -ItemType Directory -Force $OutDir | Out-Null
$prompt = [string][IO.File]::ReadAllText($PromptFile)
$body = [Text.Encoding]::UTF8.GetBytes((@{ prompt = $prompt; num_images = 1; aspect_ratio = $Aspect; output_format = 'png'; resolution = '2K' } | ConvertTo-Json))
$job = Invoke-RestMethod -Method Post -Uri "$api/v1/media/google/$Model/text-to-image" -Headers ($h + @{ 'Idempotency-Key' = [guid]::NewGuid().ToString() }) -ContentType 'application/json' -Body $body
do { Start-Sleep -Seconds 5; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h } while ($job.status -in 'queued','running')
if ($job.status -ne 'completed') { "FAILED: $($job.error.code) $($job.error.message)"; exit 1 }
$name = [IO.Path]::GetFileNameWithoutExtension($PromptFile); $out = Join-Path $OutDir "$name.png"
Invoke-WebRequest -UseBasicParsing -Uri $job.output.images[0].url -OutFile $out
for ($i = 0; $i -lt 4 -and $job.billing.state -eq 'pending'; $i++) { Start-Sleep 2; $job = Invoke-RestMethod -Uri "$api/v1/media/jobs/$($job.id)" -Headers $h }
@{ job = $job.id; prompt_file = $PromptFile; output = $out; billing = $job.billing } | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $OutDir "$name.receipt.json")
"saved=$out charge_usd=$(if ($job.billing.charge_micro_usd -ne $null) { $job.billing.charge_micro_usd / 1e6 } else { 'n/a' })"
