# Prueba de voz Cortana
Add-Type -AssemblyName System.Speech

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer

# Cargar configuración si existe
$configPath = "$env:APPDATA\CortanaVoiceConfig.xml"
if (Test-Path $configPath) {
    $synth = Import-Clixml -Path $configPath
}

# Hablar con el tono de Cortana
$synth.Speak("Soy Cortana, inteligencia artificial de clase Smart. Lista para servir, Jefe.")