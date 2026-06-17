# Claude Optimization Review — Reminder Script
# Registrado en Windows Task Scheduler para ejecutarse cada 2 meses
# Envía un email recordatorio para correr /optimization-review en Claude Code

$to      = "nazareno.rapisardi@mercadolibre.com"
$subject = "Recordatorio: Claude Optimization Review"
$body    = @"
Es momento de tu revision bimestral del setup de Claude.

Para ejecutarla, abri Claude Code y corré:
  /optimization-review

El reporte se guardará automáticamente en:
  C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\optimization-reviews\

Revisiones anteriores disponibles en esa misma carpeta.
"@

try {
    $outlook = New-Object -ComObject Outlook.Application
    $mail = $outlook.CreateItem(0)
    $mail.To = $to
    $mail.Subject = $subject
    $mail.Body = $body
    $mail.Send()
    Write-Host "✅ Email de recordatorio enviado a $to"
} catch {
    # Fallback: abrir cliente de email por defecto
    Write-Host "⚠️  Outlook no disponible. Abriendo cliente de email..."
    $encoded = [System.Uri]::EscapeDataString($body)
    Start-Process "mailto:${to}?subject=${subject}&body=${encoded}"
}
