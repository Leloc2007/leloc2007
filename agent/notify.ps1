# KidGuard - hiện thông báo cho người đang dùng máy (chạy trong phiên của con).
# Dòng đầu "#water|lesson=0|name=Tin" = nhắc uống nước: chọn ngẫu nhiên 1 trong 10 mẫu cửa sổ
# (mẫu 10 "Bài học nhỏ" dành cho câu bài học), đếm ngược 10 giây rồi tự đóng.
# Còn lại = tin nhắn của bố mẹ.
$file = Join-Path $env:ProgramData 'KidGuard\message.txt'
if (-not (Test-Path $file)) { return }
$text = [IO.File]::ReadAllText($file, [Text.Encoding]::UTF8)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

function C([string]$hex) { return [Drawing.ColorTranslator]::FromHtml($hex) }

if ($text.StartsWith('#water')) {
    $nl = $text.IndexOf("`n")
    if ($nl -lt 0) { $head = $text.Trim(); $msg = '' } else { $head = $text.Substring(0, $nl).Trim(); $msg = $text.Substring($nl + 1).Trim() }
    $lesson = $false; $name = 'con'
    foreach ($part in $head.Split('|')) {
        if ($part -eq 'lesson=1') { $lesson = $true }
        elseif ($part.StartsWith('name=') -and $part.Length -gt 5) { $name = $part.Substring(5) }
    }
    $Name = $name.Substring(0, 1).ToUpper() + $name.Substring(1)

    # 10 mẫu: nền, tiêu đề, màu tiêu đề, màu chữ, nút, màu nút, màu chữ nút, kiểu đếm ngược, màu đếm ngược, phông
    $designs = @(
        @{ bg = '#E8F4FF'; title = '💧 Uống nước nào! 💧'; tc = '#1565C0'; mc = '#1F2937'; btn = 'Con uống rồi 👍'; bb = '#1E88E5'; bf = '#FFFFFF'; cd = 'ring'; cc = '#1E88E5'; font = 'Segoe UI' }
        @{ bg = '#1B1640'; title = '🎮 NHIỆM VỤ MỚI! +100 sức khoẻ'; tc = '#FFD54F'; mc = '#FFFFFF'; btn = 'Nhận thưởng: Con uống rồi! 💧'; bb = '#FFD54F'; bf = '#1B1640'; cd = 'bar'; cc = '#4DD0E1'; font = 'Segoe UI' }
        @{ bg = '#FFF6E0'; title = "🐸 $Name ơi!"; tc = '#D84315'; mc = '#374151'; btn = 'Con uống rồi nè! 🙌'; bb = '#FF7043'; bf = '#FFFFFF'; cd = 'dots'; cc = '#FF7043'; font = 'Segoe UI' }
        @{ bg = '#0B1D3A'; title = '🚀 Tên lửa cần nạp nước!'; tc = '#FFFFFF'; mc = '#E3F2FD'; btn = 'Phóng! Con uống rồi 🚀'; bb = '#E53935'; bf = '#FFFFFF'; cd = 'rocket'; cc = '#FFCA28'; font = 'Segoe UI' }
        @{ bg = '#E0F7FA'; title = "🌊 Sóng nước gọi $Name!"; tc = '#1E3A6B'; mc = '#1F2937'; btn = 'Con uống rồi 🐟'; bb = '#42A5F5'; bf = '#FFFFFF'; cd = 'bubbles'; cc = '#4DD0E1'; font = 'Segoe UI' }
        @{ bg = '#FFEB3B'; title = '💥 BÙM!'; tc = '#E53935'; mc = '#111111'; btn = 'Nạp xong! Con uống rồi ⚡'; bb = '#111111'; bf = '#FFEB3B'; cd = 'burst'; cc = '#E53935'; font = 'Segoe UI' }
        @{ bg = '#F8EEFB'; title = '🌈 Giờ uống nước rồi!'; tc = '#7B1FA2'; mc = '#374151'; btn = 'Con uống rồi ✨'; bb = '#AB47BC'; bf = '#FFFFFF'; cd = 'rainbow'; cc = '#AB47BC'; font = 'Segoe UI' }
        @{ bg = '#EAF6E6'; title = '🦖 Grào! Tới giờ rồi!'; tc = '#2E7D32'; mc = '#1F2937'; btn = 'Con uống rồi, grào! 🦕'; bb = '#558B2F'; bf = '#FFFFFF'; cd = 'paws'; cc = '#558B2F'; font = 'Segoe UI' }
        @{ bg = '#0A0F1E'; title = '🤖 HỆ THỐNG: CẦN NẠP NƯỚC'; tc = '#18FFFF'; mc = '#E0F7FA'; btn = 'ĐÃ NẠP NƯỚC ✓'; bb = '#18FFFF'; bf = '#0A0F1E'; cd = 'digital'; cc = '#18FFFF'; font = 'Consolas' }
        @{ bg = '#FFFDF4'; title = '📚 BÀI HỌC NHỎ'; tc = '#1E3A8A'; mc = '#1F2937'; btn = 'Con hiểu rồi, đi uống nè 📚'; bb = '#1E3A8A'; bf = '#FFFFFF'; cd = 'ring'; cc = '#FB8C00'; font = 'Segoe UI' }
    )
    if ($lesson) { $d = $designs[9] } else { $d = $designs[(Get-Random -Minimum 0 -Maximum 9)] }

    $script:sec = 10
    $f = New-Object Windows.Forms.Form
    $f.Text = 'Nhắc uống nước'; $f.TopMost = $true; $f.StartPosition = 'CenterScreen'
    $f.FormBorderStyle = 'FixedDialog'; $f.MaximizeBox = $false; $f.MinimizeBox = $false
    $f.ClientSize = New-Object Drawing.Size(480, 270); $f.BackColor = C $d.bg
    if ($d.cd -eq 'ring') {
        # mẫu Bài học nhỏ: dòng kẻ vở
        if ($lesson) { $f.Add_Paint({ param($s, $e) $pen = New-Object Drawing.Pen((C '#E6DDC4'), 1); for ($y = 60; $y -lt 200; $y += 24) { $e.Graphics.DrawLine($pen, 16, $y, 464, $y) }; $pen.Dispose() }) }
    }

    $title = New-Object Windows.Forms.Label
    $title.Text = $d.title; $title.Font = New-Object Drawing.Font($d.font, 16, [Drawing.FontStyle]::Bold)
    $title.ForeColor = C $d.tc; $title.BackColor = [Drawing.Color]::Transparent; $title.AutoSize = $false
    $title.SetBounds(16, 12, 390, 42); $title.TextAlign = 'MiddleLeft'

    $lbl = New-Object Windows.Forms.Label
    $lbl.UseMnemonic = $false; $lbl.Text = $msg; $lbl.Font = New-Object Drawing.Font('Segoe UI', 13); $lbl.ForeColor = C $d.mc
    $lbl.BackColor = [Drawing.Color]::Transparent; $lbl.AutoSize = $false
    $lbl.SetBounds(20, 60, 440, 104); $lbl.TextAlign = 'MiddleCenter'

    # ô đếm ngược góc phải trên (vòng tròn, số giây)
    $badge = New-Object Windows.Forms.Panel
    $badge.SetBounds(414, 8, 52, 52); $badge.BackColor = [Drawing.Color]::Transparent
    $badge.Add_Paint({
        param($s, $e)
        $g = $e.Graphics; $g.SmoothingMode = 'AntiAlias'
        $col = C $d.cc
        if ($d.cd -eq 'burst') {
            $br = New-Object Drawing.SolidBrush($col); $g.FillEllipse($br, 2, 2, 46, 46); $br.Dispose()
            $tcol = [Drawing.Color]::White
        } else {
            $p1 = New-Object Drawing.Pen([Drawing.Color]::FromArgb(60, $col), 5); $g.DrawEllipse($p1, 4, 4, 42, 42); $p1.Dispose()
            if ($d.cd -eq 'ring') { $p2 = New-Object Drawing.Pen($col, 5); $g.DrawArc($p2, 4, 4, 42, 42, -90, [single](360 * $script:sec / 10)); $p2.Dispose() }
            $tcol = $col
        }
        $fnt = New-Object Drawing.Font('Segoe UI', 14, [Drawing.FontStyle]::Bold)
        $sf = New-Object Drawing.StringFormat; $sf.Alignment = 'Center'; $sf.LineAlignment = 'Center'
        $tb = New-Object Drawing.SolidBrush($tcol)
        $g.DrawString([string]$script:sec, $fnt, $tb, (New-Object Drawing.RectangleF(0, 0, 51, 51)), $sf)
        $tb.Dispose(); $fnt.Dispose(); $sf.Dispose()
    })

    # dòng đếm ngược phía dưới câu nhắc (thanh, chấm, chữ)
    $cdl = New-Object Windows.Forms.Label
    $cdl.SetBounds(20, 168, 440, 28); $cdl.TextAlign = 'MiddleCenter'; $cdl.AutoSize = $false
    $cdl.BackColor = [Drawing.Color]::Transparent; $cdl.ForeColor = C $d.cc
    $cdl.Font = New-Object Drawing.Font($d.font, 11, [Drawing.FontStyle]::Bold)
    if ($d.cd -in 'bar', 'rainbow') {
        $cdl.Add_Paint({
            param($s, $e)
            $g = $e.Graphics; $g.SmoothingMode = 'AntiAlias'
            $back = New-Object Drawing.SolidBrush([Drawing.Color]::FromArgb(50, (C $d.cc))); $g.FillRectangle($back, 0, 9, 440, 10); $back.Dispose()
            $w = [int](440 * $script:sec / 10)
            if ($w -gt 0) {
                $rect = New-Object Drawing.Rectangle(0, 9, $w, 10)
                if ($d.cd -eq 'rainbow') {
                    $br = New-Object Drawing.Drawing2D.LinearGradientBrush((New-Object Drawing.Rectangle(0, 9, 440, 10)), [Drawing.Color]::Red, [Drawing.Color]::Violet, 0.0)
                    $blend = New-Object Drawing.Drawing2D.ColorBlend
                    $blend.Colors = @((C '#EF5350'), (C '#FFA726'), (C '#FFEE58'), (C '#66BB6A'), (C '#42A5F5'), (C '#AB47BC'))
                    $blend.Positions = @(0.0, 0.2, 0.4, 0.6, 0.8, 1.0); $br.InterpolationColors = $blend
                } else { $br = New-Object Drawing.SolidBrush((C $d.cc)) }
                $g.FillRectangle($br, $rect); $br.Dispose()
            }
        })
    }
    function Update-Countdown {
        $n = $script:sec
        switch ($d.cd) {
            'dots' { $cdl.Text = ('● ' * $n) + ('○ ' * (10 - $n)) }
            'bubbles' { $cdl.Text = ('○ ' * $n) + ('· ' * (10 - $n)) }
            'paws' { $cdl.Text = ('● ' * $n) + ('· ' * (10 - $n)) }
            'rocket' { $cdl.Text = "T trừ $n" }
            'digital' { $cdl.Text = 'TỰ ĐÓNG SAU 00:' + $n.ToString('00') }
            'bar' { $cdl.Text = '' }
            'rainbow' { $cdl.Text = '' }
            default { $cdl.Text = "Tự đóng sau $n giây" }
        }
        $cdl.Invalidate(); $badge.Invalidate()
    }
    Update-Countdown

    $btn = New-Object Windows.Forms.Button
    $btn.Text = $d.btn; $btn.Font = New-Object Drawing.Font($d.font, 12, [Drawing.FontStyle]::Bold)
    $btn.SetBounds(110, 206, 260, 48); $btn.BackColor = C $d.bb; $btn.ForeColor = C $d.bf
    $btn.FlatStyle = 'Flat'; $btn.FlatAppearance.BorderSize = 0; $btn.Add_Click({ $f.Close() })
    $f.Controls.AddRange(@($title, $badge, $lbl, $cdl, $btn)); $f.AcceptButton = $btn

    # đếm ngược 10 giây, hết giờ tự đóng
    $t = New-Object Windows.Forms.Timer; $t.Interval = 1000
    $t.Add_Tick({ $script:sec--; if ($script:sec -le 0) { $t.Stop(); $f.Close() } else { Update-Countdown } })
    $f.Add_Shown({ $f.Activate(); $t.Start() })
    [void]$f.ShowDialog()
    $t.Dispose()
    return
}

[System.Windows.Forms.MessageBox]::Show($text, 'Tin nhắn từ Bố Mẹ',
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Information,
    [System.Windows.Forms.MessageBoxDefaultButton]::Button1,
    [System.Windows.Forms.MessageBoxOptions]::DefaultDesktopOnly) | Out-Null
