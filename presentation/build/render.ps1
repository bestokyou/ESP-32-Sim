param([string]$cfg,[string]$outdir)
$ErrorActionPreference='Stop'
$jobs = Get-Content $cfg -Raw | ConvertFrom-Json
$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Add(0)
try {
$pres.PageSetup.SlideWidth=960; $pres.PageSetup.SlideHeight=540
$res=@()
foreach($t in $jobs){
  $s = $pres.Slides.Add($pres.Slides.Count+1, 12)
  $m = $s.Shapes.Add3DModel(($t.glb -replace "/","\"), 0, -1, [single]0, [single]0, [single]960, [single]540)
  $f=$m.Model3D
  $f.RotationX=[single]$t.rx; $f.RotationY=[single]$t.ry; $f.RotationZ=[single]$t.rz
  $fit=@($m.Left,$m.Top,$m.Width,$m.Height)
  if($t.w){ $f.AutoFit=0; $m.LockAspectRatio=-1; $m.Width=[single]$t.w; $m.Left=[single]$t.l; $m.Top=[single]$t.t }
  $s.Export("$outdir\$($t.n).png","PNG",960,540)
  $res += [pscustomobject]@{n=$t.n; fl=$fit[0]; ft=$fit[1]; fw=$fit[2]; fh=$fit[3]; l=$m.Left; t=$m.Top; w=$m.Width; h=$m.Height}
}
$res | ConvertTo-Json -Compress
} finally { $pres.Saved=-1; $pres.Close() }
