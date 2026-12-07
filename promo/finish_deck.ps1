# Put the trailer into the promo deck, in PowerPoint itself (Windows, needs
# PowerPoint): on each slide with a "VIDEO_SLOT" picture the trailer goes on
# top of it, shows the poster until it plays, starts on the next click and
# rewinds to the poster when it ends. Also exports every slide as a PNG.
#
# Run: powershell -File promo\finish_deck.ps1 <deck-raw.pptx> <build dir> <out.pptx>
param([string]$Raw, [string]$Build, [string]$Out)

$ErrorActionPreference = "Stop"
$work = Join-Path $env:TEMP "arqade-promo"
New-Item -ItemType Directory -Force $work | Out-Null
Copy-Item $Raw (Join-Path $work "raw.pptx") -Force
foreach ($look in "arqade", "mqt") {
    Copy-Item (Join-Path $Build "trailer-$look.mp4") $work -Force
    Copy-Item (Join-Path $Build "poster-$look.png") $work -Force
}

$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open((Join-Path $work "raw.pptx"), 0, 0, 0)
    foreach ($slide in $pres.Slides) {
        $slot = $null
        foreach ($shape in $slide.Shapes) { if ($shape.Name -like "VIDEO_SLOT:*") { $slot = $shape } }
        if ($null -eq $slot) { continue }
        $look = $slot.Name.Split(":")[1]
        $video = $slide.Shapes.AddMediaObject2((Join-Path $work "trailer-$look.mp4"), 0, -1, $slot.Left, $slot.Top, $slot.Width, $slot.Height)
        $video.Name = "Trailer"
        $video.ZOrder(1)  # msoSendToBack: its margin must not cover the text beside it
        $video.AlternativeText = "Trailer of the Munich Quantum Arqade (40 s, no sound)"
        $video.MediaFormat.SetDisplayPictureFromFile((Join-Path $work "poster-$look.png"))
        $slot.Delete()
        # msoAnimEffectMediaPlay (83), on the next click (msoAnimTriggerOnPageClick, 1).
        $null = $slide.TimeLine.MainSequence.AddEffect($video, 83, 0, 1)
        $video.AnimationSettings.PlaySettings.RewindMovie = -1
    }
    $final = Join-Path $work "final.pptx"
    $pres.SaveAs($final, 24)
    $i = 0
    foreach ($slide in $pres.Slides) {
        $i++
        $slide.Export((Join-Path $work "slide-$i.png"), "PNG", 1920, 1080)
    }
    $pres.Close()
    Copy-Item $final $Out -Force
    Write-Output "saved $Out; previews in $work"
} finally {
    $app.Quit()
}
