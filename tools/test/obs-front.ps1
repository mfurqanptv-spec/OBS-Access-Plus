# Test helper: brings the OBS main window to the front and prints the foreground AutomationId.
Add-Type -AssemblyName UIAutomationClient
Add-Type 'using System;using System.Runtime.InteropServices;public static class FW{[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);[DllImport("user32.dll")]public static extern void keybd_event(byte vk,byte sc,uint f,IntPtr e);}'
$p = Get-Process obs64 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { "OBS not running"; exit 1 }
[FW]::keybd_event(0x12,0x38,0,[IntPtr]::Zero); [FW]::keybd_event(0x12,0x38,2,[IntPtr]::Zero)
[FW]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 800
[System.Windows.Automation.AutomationElement]::FromHandle([FW]::GetForegroundWindow()).Current.AutomationId
