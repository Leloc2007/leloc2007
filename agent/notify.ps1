# KidGuard - hiện thông báo cho người đang dùng máy (chạy trong phiên của con).
# Dòng đầu "#water" = nhắc uống nước (cửa sổ tự đóng sau 2 phút); còn lại = tin nhắn của bố mẹ.
$file = Join-Path $env:ProgramData 'KidGuard\message.txt'
if (-not (Test-Path $file)) { return }
$text = [IO.File]::ReadAllText($file, [Text.Encoding]::UTF8)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

if ($text.StartsWith('#water')) {
    $msg = $text.Substring(6).Trim()
    $f = New-Object Windows.Forms.Form
    $f.Text = 'Nhắc uống nước'; $f.TopMost = $true; $f.StartPosition = 'CenterScreen'
    $f.FormBorderStyle = 'FixedDialog'; $f.MaximizeBox = $false; $f.MinimizeBox = $false
    $f.ClientSize = New-Object Drawing.Size(460, 230); $f.BackColor = [Drawing.Color]::FromArgb(232, 244, 255)
    $drop = New-Object Windows.Forms.Label
    $drop.Text = 'Uống nước nào!'; $drop.Font = New-Object Drawing.Font('Segoe UI', 18, [Drawing.FontStyle]::Bold)
    $drop.ForeColor = [Drawing.Color]::FromArgb(21, 101, 192); $drop.AutoSize = $false
    $drop.SetBounds(20, 16, 420, 40); $drop.TextAlign = 'MiddleCenter'
    $lbl = New-Object Windows.Forms.Label
    $lbl.Text = $msg; $lbl.Font = New-Object Drawing.Font('Segoe UI', 13); $lbl.AutoSize = $false
    $lbl.SetBounds(20, 62, 420, 100); $lbl.TextAlign = 'MiddleCenter'
    $btn = New-Object Windows.Forms.Button
    $btn.Text = 'Con uống rồi ✓'; $btn.Font = New-Object Drawing.Font('Segoe UI', 12, [Drawing.FontStyle]::Bold)
    $btn.SetBounds(140, 172, 180, 42); $btn.BackColor = [Drawing.Color]::FromArgb(33, 150, 243); $btn.ForeColor = [Drawing.Color]::White
    $btn.FlatStyle = 'Flat'; $btn.Add_Click({ $f.Close() })
    $f.Controls.AddRange(@($drop, $lbl, $btn)); $f.AcceptButton = $btn
    $t = New-Object Windows.Forms.Timer; $t.Interval = 120000; $t.Add_Tick({ $f.Close() }); $t.Start()
    $f.Add_Shown({ $f.Activate() })
    [void]$f.ShowDialog()
    return
}

[System.Windows.Forms.MessageBox]::Show($text, 'Tin nhắn từ Bố Mẹ',
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Information,
    [System.Windows.Forms.MessageBoxDefaultButton]::Button1,
    [System.Windows.Forms.MessageBoxOptions]::DefaultDesktopOnly) | Out-Null
