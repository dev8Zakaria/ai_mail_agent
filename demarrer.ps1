# Ouvre le backend et le frontend dans deux fenetres PowerShell.
$py = "$HOME\.venvs\nlp-agent\Scripts\python.exe"
Start-Process powershell -WorkingDirectory "$PSScriptRoot\backend" -ArgumentList '-NoExit', '-Command', "& '$py' -m uvicorn app.main:app --port 8000"
Start-Process powershell -WorkingDirectory "$PSScriptRoot\frontend" -ArgumentList '-NoExit', '-Command', 'npm.cmd run dev'
Write-Host 'Interface : http://localhost:5173 (le backend met environ 30 secondes a demarrer)'
