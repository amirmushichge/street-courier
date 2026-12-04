$env:SUNRA_KEY = [System.Net.NetworkCredential]::new('', ((Get-Content -Raw "$env:LOCALAPPDATA\Sunra\api-key.dpapi").Trim() | ConvertTo-SecureString)).Password.Trim()
Set-Location 'D:/40_AI/LTX/sprite-game'; python scripts/sunra_audio.py @args
