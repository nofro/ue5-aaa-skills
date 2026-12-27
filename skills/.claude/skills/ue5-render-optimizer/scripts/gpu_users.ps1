# Programs using more than 5% of the GPU (3D engine), the desktop left out. No output = free to measure.
#   powershell -NoProfile -ExecutionPolicy Bypass -File gpu_users.ps1
$t=@{}; try { (Get-Counter '\GPU Engine(*engtype_3D)\Utilization Percentage' -SampleInterval 2 -MaxSamples 1 -EA Stop).CounterSamples | % { $id=[int]($_.InstanceName -replace 'pid_(\d+)_.*','$1'); $t[$id]+=$_.CookedValue } } catch { 'unknown'; exit }
$t.GetEnumerator() | ? { $_.Value -gt 5 } | % { $n=(Get-Process -Id $_.Key -EA 0).Name; if ($n -and $n -ne 'dwm') { '{0}={1:n0}%' -f $n,$_.Value } }
