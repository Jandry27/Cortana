# Configuración de voz estilo Cortana de Halo
Add-Type -AssemblyName System.Speech

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer

# Configurar parámetros de voz para sonar más como Cortana
$synth.Rate = 0  # Velocidad normal
$synth.Volume = 100  # Volumen máximo

# Seleccionar la mejor voz disponible (Helena es femenina en español)
$voices = $synth.GetInstalledVoices()
foreach ($voice in $voices) {
    if ($voice.VoiceInfo.Name -like "*Helena*") {
        $synth.SelectVoice($voice.VoiceInfo.Name)
        break
    }
}

# Guardar configuración
$configPath = "$env:APPDATA\CortanaVoiceConfig.xml"
$synth | Export-Clixml -Path $configPath

Write-Host "Configuración de voz Cortana aplicada. Voz seleccionada: $($synth.Voice.Name)" -ForegroundColor Green