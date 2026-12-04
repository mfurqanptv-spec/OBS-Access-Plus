param([string]$KeyList, [int]$DelayMs = 800, [string]$RequireForegroundId = '', [string]$RequireProcess = '')
# Test helper: sends keys one at a time and prints what NVDA said after each (read from %TEMP%\nvda.log).
# Stops if the foreground window is not the expected OBS window or process, so keys never go elsewhere.
# Key syntax: tab, shift+tab, nvda+shift+t, ctrl+a, alt+f, f3, a letter or digit. "nvda" is the Insert key.
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class KB {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
}
"@
$log = Join-Path $env:TEMP 'nvda.log'
$vk = @{ tab=0x09; enter=0x0D; escape=0x1B; space=0x20; pageup=0x21; pagedown=0x22; end=0x23; home=0x24; left=0x25; up=0x26; right=0x27; down=0x28; delete=0x2E; f2=0x71; f3=0x72; f10=0x79; applications=0x5D; backspace=0x08 }
$mods = @{ shift=0x10; ctrl=0x11; control=0x11; alt=0x12; nvda=0x2D; insert=0x2D }
$ext = @(0x21,0x22,0x23,0x24,0x25,0x26,0x27,0x28,0x2E,0x5D)
function Send-Key($spec) {
  $parts = $spec.ToLower().Split('+')
  $main = $parts[-1]
  $code = if ($vk.ContainsKey($main)) { $vk[$main] } else { [byte][char]$main.ToUpper() }
  $held = @()
  if ($parts.Count -gt 1) { $held = @($parts[0..($parts.Count - 2)] | ForEach-Object { $mods[$_] }) }
  foreach ($m in $held) { [KB]::keybd_event($m, [byte][KB]::MapVirtualKey($m, 0), 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 30 }
  $flag = if ($ext -contains $code) { 1 } else { 0 }
  $sc = [byte][KB]::MapVirtualKey($code, 0)
  if ($code -eq 0x5D -and $sc -eq 0) { $sc = 0x5D }
  [KB]::keybd_event($code, $sc, $flag, [IntPtr]::Zero); Start-Sleep -Milliseconds 30; [KB]::keybd_event($code, $sc, $flag -bor 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 30
  [array]::Reverse($held); foreach ($m in $held) { [KB]::keybd_event($m, [byte][KB]::MapVirtualKey($m, 0), 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 30 }
}
foreach ($k in ($KeyList -split ' ' | Where-Object { $_ })) {
  $h = [KB]::GetForegroundWindow()
  if ($RequireForegroundId) {
    $fg = [System.Windows.Automation.AutomationElement]::FromHandle($h).Current.AutomationId
    if ($fg -ne $RequireForegroundId) { "STOP: foreground is '$fg'"; break }
  }
  if ($RequireProcess) {
    $procId = 0; [KB]::GetWindowThreadProcessId($h, [ref]$procId) | Out-Null
    $pn = (Get-Process -Id $procId).ProcessName
    if ($pn -ne $RequireProcess) { "STOP: foreground process is '$pn'"; break }
  }
  if (-not $RequireForegroundId -and -not $RequireProcess) { "STOP: give -RequireForegroundId or -RequireProcess"; break }
  $before = (Get-Content $log).Count
  Send-Key $k
  Start-Sleep -Milliseconds $DelayMs
  $new = Get-Content $log | Select-Object -Skip $before
  $said = $new | Where-Object { $_ -like 'Speaking*' } | ForEach-Object {
    ([regex]::Matches($_, "'([^']*)'|""([^""]*)""") | ForEach-Object { if ($_.Groups[1].Success) { $_.Groups[1].Value } else { $_.Groups[2].Value } } | Where-Object { $_ -ne 'en' }) -join ' | '
  }
  $errs = $new | Where-Object { $_ -match '^ERROR|Error executing|error executing' }
  "{0,-18} => {1}" -f $k, (($said | Where-Object { $_ }) -join '  //  ')
  if ($errs) { "                    !! " + ($errs -join ' ; ') }
}
