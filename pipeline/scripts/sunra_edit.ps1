[CmdletBinding()]
param([Parameter(Mandatory)] [string]$Image, [Parameter(Mandatory)] [string]$PromptFile, [Parameter(Mandatory)] [string]$OutDir, [string]$RefImage = '')
# Nano Banana Pro (google/gemini-3-pro-image, image-editing) on the Sunra API, 2K 16:9. Key: $env:SUNRA_KEY or the DPAPI file. Never printed.
$ErrorActionPreference = 'Stop'; $api = 'https://api.sunra.ai/v1'
$secret = $env:SUNRA_KEY
if ([string]::IsNullOrWhiteSpace($secret)) { $secret = [System.Net.NetworkCredential]::new('', ((Get-Content -Raw "$env:LOCALAPPDATA\Sunra\api-key.dpapi").Trim() | ConvertTo-SecureString)).Password.Trim() }
$h = @{ Authorization = "Key $secret" }
function Send-Image($path) {
    $up = Invoke-RestMethod -Method Post -Uri "$api/storage/upload/initiate" -Headers $h -ContentType 'application/json' -Body '{"file_name":"input.png","content_type":"image/png"}'
    Invoke-WebRequest -UseBasicParsing -Method Put -Uri $up.upload_url -ContentType 'image/png' -Body ([IO.File]::ReadAllBytes($path)) | Out-Null
    [string]$up.file_url
}
function Read-Error($e) { try { $s = $e.Exception.Response.GetResponseStream(); (New-Object IO.StreamReader($s)).ReadToEnd() } catch { $e.Exception.Message } }
$urls = @(Send-Image $Image); if ($RefImage) { $urls += Send-Image $RefImage }
$body = [Text.Encoding]::UTF8.GetBytes((@{ prompt = [string][IO.File]::ReadAllText($PromptFile); images = $urls; aspect_ratio = '16:9'; resolution = '2K'; output_format = 'png' } | ConvertTo-Json))
try { $job = Invoke-RestMethod -Method Post -Uri "$api/queue/google/gemini-3-pro-image/image-editing" -Headers $h -ContentType 'application/json' -Body $body } catch { "SUBMIT FAILED: $(Read-Error $_)"; exit 1 }
"request=$($job.request_id)"
for ($i = 0; $i -lt 80; $i++) { Start-Sleep -Seconds 5; $st = Invoke-RestMethod -Uri "$api/queue/requests/$($job.request_id)/status" -Headers $h; if ($st.status -notin 'IN_QUEUE','IN_PROGRESS') { break } }
if ($st.status -ne 'COMPLETED' -or $st.success -eq $false) { "FAILED: $($st.status) $($st.error | ConvertTo-Json -Compress)"; exit 1 }
$res = Invoke-RestMethod -Uri "$api/queue/requests/$($job.request_id)" -Headers $h
$u = $res.images[0].url; if (-not $u) { $u = $res.output.images[0].url }
$name = [IO.Path]::GetFileNameWithoutExtension($PromptFile); $out = Join-Path $OutDir "$name.png"
Invoke-WebRequest -UseBasicParsing -Uri $u -OutFile $out
for ($i = 0; $i -lt 5 -and -not $st.billing; $i++) { Start-Sleep 3; $st = Invoke-RestMethod -Uri "$api/queue/requests/$($job.request_id)/status" -Headers $h }
@{ service = 'sunra'; request = $job.request_id; prompt_file = $PromptFile; source = $Image; output = $out; billing = $st.billing } | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $OutDir "$name.receipt.json")
"saved=$out billing=$($st.billing | ConvertTo-Json -Compress)"
