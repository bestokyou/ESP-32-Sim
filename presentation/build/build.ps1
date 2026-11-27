param([string]$spec, [string]$out, [string]$pngdir)
$ErrorActionPreference = 'Stop'
$deck = Get-Content $spec -Raw -Encoding UTF8 | ConvertFrom-Json

function RGB([string]$hex) {
  $r = [Convert]::ToInt32($hex.Substring(0,2),16); $g = [Convert]::ToInt32($hex.Substring(2,2),16); $b = [Convert]::ToInt32($hex.Substring(4,2),16)
  return [int]($r + 256*$g + 65536*$b)
}
function Has($o, $k) { return $null -ne $o.PSObject.Properties[$k] -and $null -ne $o.$k }

function Fill-Text($shape, $sp) {
  $tf = $shape.TextFrame2
  $tf.WordWrap = -1
  $tf.AutoSize = 0
  $m = [single]0; if (Has $sp 'pad') { $m = [single]$sp.pad }
  $tf.MarginLeft = $m; $tf.MarginRight = $m; $tf.MarginTop = $m; $tf.MarginBottom = $m
  $va = 1; if (Has $sp 'va') { $va = @{t=1; m=3; b=4}[$sp.va] }
  $tf.VerticalAnchor = $va
  $paras = @($sp.paras)
  $full = ($paras | ForEach-Object { ($_.runs | ForEach-Object { $_.t }) -join '' }) -join "`r"
  $tf.TextRange.Text = $full
  $pos = 1
  for ($i = 0; $i -lt $paras.Count; $i++) {
    $p = $paras[$i]
    $pr = $tf.TextRange.Paragraphs($i + 1)
    $al = 1; if (Has $p 'align') { $al = @{l=1; c=2; r=3}[$p.align] }
    $pr.ParagraphFormat.Alignment = $al
    $pr.ParagraphFormat.SpaceAfter = [single]$(if (Has $p 'after') { $p.after } else { 0 })
    $pr.ParagraphFormat.SpaceBefore = 0
    if (Has $p 'line') { $pr.ParagraphFormat.SpaceWithin = [single]$p.line }
    if (Has $p 'bullet') {
      $pr.ParagraphFormat.Bullet.Visible = -1
      $pr.ParagraphFormat.Bullet.Character = 8226
      $pr.ParagraphFormat.Bullet.Font.Fill.ForeColor.RGB = (RGB $p.bullet)
      $pr.ParagraphFormat.LeftIndent = 16; $pr.ParagraphFormat.FirstLineIndent = -16
    } else { $pr.ParagraphFormat.Bullet.Visible = 0 }
    foreach ($r in $p.runs) {
      $len = $r.t.Length
      if ($len -gt 0) {
        $cr = $tf.TextRange.Characters($pos, $len)
        $font = 'Leelawadee UI'; if (Has $r 'font') { $font = $r.font }
        $cr.Font.Name = $font; $cr.Font.NameComplexScript = $font; $cr.Font.NameFarEast = $font
        $cr.Font.Size = [single]$r.size
        $cr.Font.Bold = $(if (Has $r 'bold') { [int]$r.bold * -1 } else { 0 })
        $cr.Font.Fill.ForeColor.RGB = (RGB $r.color)
      }
      $pos += $len
    }
    $pos += 1
  }
}

$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Add(0)
try {
  $pres.PageSetup.SlideWidth = 960; $pres.PageSetup.SlideHeight = 540
  $idx = 0
  foreach ($sd in $deck.slides) {
    $idx++
    $s = $pres.Slides.Add($idx, 12)
    $s.FollowMasterBackground = 0
    $s.Background.Fill.Solid()
    $s.Background.Fill.ForeColor.RGB = (RGB $sd.bg)
    foreach ($sp in $sd.shapes) {
      $shape = $null
      switch ($sp.type) {
        'model' {
          $shape = $s.Shapes.Add3DModel($deck.glb, 0, -1, [single]0, [single]0, [single]960, [single]540)
          $f = $shape.Model3D
          $f.RotationX = [single]$sp.rx; $f.RotationY = [single]$sp.ry; $f.RotationZ = [single]$sp.rz
          $f.AutoFit = 0
          $shape.LockAspectRatio = -1
          $shape.Width = [single]$sp.w; $shape.Left = [single]$sp.l; $shape.Top = [single]$sp.t
          $shape.AlternativeText = $sp.alt
        }
        'shape' {
          $kind = @{rect=1; rrect=5; oval=9}[$sp.kind]
          $shape = $s.Shapes.AddShape($kind, [single]$sp.l, [single]$sp.t, [single]$sp.w, [single]$sp.h)
          if ($sp.kind -eq 'rrect') { $shape.Adjustments.Item(1) = [single]$(if (Has $sp 'radius') { $sp.radius } else { 0.12 }) }
          if (Has $sp 'grad') {
            $shape.Fill.TwoColorGradient(2, 1)
            $shape.Fill.ForeColor.RGB = (RGB $sp.fill); $shape.Fill.BackColor.RGB = (RGB $sp.fill)
            $gs = $shape.Fill.GradientStops
            $gs.Item(1).Transparency = [single]$sp.grad[0]
            $gs.Item(2).Transparency = 1
            $gs.Insert((RGB $sp.fill), [single]$sp.grad[1], [single]$sp.grad[2])
          } elseif (Has $sp 'fill') {
            $shape.Fill.Visible = -1; $shape.Fill.Solid(); $shape.Fill.ForeColor.RGB = (RGB $sp.fill)
            if (Has $sp 'fillT') { $shape.Fill.Transparency = [single]$sp.fillT }
          } else { $shape.Fill.Visible = 0 }
          if (Has $sp 'line') {
            $shape.Line.Visible = -1; $shape.Line.ForeColor.RGB = (RGB $sp.line); $shape.Line.Weight = [single]$sp.lineW
            if (Has $sp 'dash') { $shape.Line.DashStyle = 4 }
          } else { $shape.Line.Visible = 0 }
          $shape.Shadow.Visible = 0
          if (Has $sp 'paras') { Fill-Text $shape $sp } else { $shape.TextFrame2.TextRange.Text = '' }
        }
        'text' {
          $shape = $s.Shapes.AddTextbox(1, [single]$sp.l, [single]$sp.t, [single]$sp.w, [single]$sp.h)
          Fill-Text $shape $sp
        }
        'line' {
          $shape = $s.Shapes.AddLine([single]$sp.x1, [single]$sp.y1, [single]$sp.x2, [single]$sp.y2)
          $shape.Line.ForeColor.RGB = (RGB $sp.color); $shape.Line.Weight = [single]$sp.w
          if (Has $sp 'arrow') { $shape.Line.EndArrowheadStyle = 2 }
        }
      }
      if (Has $sp 'name') { $shape.Name = $sp.name }
      if (Has $sp 'anim') {
        $a = $sp.anim
        $trig = $(if ($a.with) { 2 } else { 3 })
        $eff = $s.TimeLine.MainSequence.AddEffect($shape, 10, 0, $trig)
        $eff.Timing.Duration = [single]$(if (Has $a 'dur') { $a.dur } else { 0.45 })
        if (Has $a 'delay') { $eff.Timing.TriggerDelayTime = [single]$a.delay }
      }
    }
    if ($idx -gt 1) {
      $s.SlideShowTransition.EntryEffect = 3953
      $s.SlideShowTransition.Duration = [single]$(if (Has $sd 'tdur') { $sd.tdur } else { 1.6 })
    } else {
      $s.SlideShowTransition.EntryEffect = 1793
      $s.SlideShowTransition.Duration = 1.0
    }
    if (Has $sd 'notes') { $s.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text = $sd.notes }
  }
  $pres.SaveAs($out, 24)
  if ($pngdir) {
    $i = 0
    foreach ($s in $pres.Slides) { $i++; $s.Export((Join-Path $pngdir ("slide-{0:D2}.png" -f $i)), 'PNG', 1920, 1080) }
  }
  'saved'
} finally { $pres.Saved = -1; $pres.Close() }
