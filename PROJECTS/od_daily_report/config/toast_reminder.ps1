Add-Type -AssemblyName Windows.Data
Add-Type -AssemblyName Windows.UI

$xml = @"
<toast duration="long">
  <visual>
    <binding template="ToastGeneric">
      <text>OD Report Semanal</text>
      <text>Hoy es lunes — doble-click en el shortcut del desktop para correr el reporte.</text>
    </binding>
  </visual>
</toast>
"@

$XmlDoc = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data, ContentType=WindowsRuntime]::New()
$XmlDoc.LoadXml($xml)
$toast = [Windows.UI.Notifications.ToastNotification, Windows.UI, ContentType=WindowsRuntime]::New($XmlDoc)
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI, ContentType=WindowsRuntime]::CreateToastNotifier("OD Report Semanal").Show($toast)
