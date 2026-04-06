$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("C:\Users\PC\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\Cortana.lnk")
$Shortcut.TargetPath = "C:\Users\PC\Desktop\Cortana\iniciar_Cortana.bat"
$Shortcut.WorkingDirectory = "C:\Users\PC\Desktop\Cortana"
$Shortcut.Save()
Write-Host "Acceso directo creado exitosamente"