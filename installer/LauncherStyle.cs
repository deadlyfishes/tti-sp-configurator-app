using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

// A self-contained header, including when the launcher runs offline.
internal sealed class LauncherBanner : Control
{
    readonly Bitmap photo;
    internal LauncherBanner()
    {
        DoubleBuffered = true;
        using (var stream = typeof(LauncherBanner).Assembly.GetManifestResourceStream("hornet.jpg"))
        using (var original = Image.FromStream(stream))
            photo = new Bitmap(original);
        AccessibleName = Package.Title;
        AccessibleRole = AccessibleRole.StaticText;
        TabStop = false;
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing && photo != null) photo.Dispose();
        base.Dispose(disposing);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.ScaleTransform(Width / 664f, Height / 150f);
        g.InterpolationMode = InterpolationMode.HighQualityBicubic;
        g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        var night = Color.FromArgb(13,22,34);
        g.Clear(night);
        g.DrawImage(photo, 304,-42,386,253);
        using (var shade = new LinearGradientBrush(new Rectangle(302,0,363,150),night,
                   Color.FromArgb(0,night),0f))
        {
            shade.InterpolationColors = new ColorBlend {
                Positions = new float[]{0,.18f,.52f,1},
                Colors = new Color[]{night,Color.FromArgb(250,night),Color.FromArgb(40,night),Color.FromArgb(6,night)}
            };
            g.FillRectangle(shade,302,0,362,150);
        }
        using (var wash = new LinearGradientBrush(new Rectangle(0,0,664,151),
                   Color.Transparent,Color.FromArgb(140,night),90f))
            g.FillRectangle(wash,0,0,664,150);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using (var orange = new SolidBrush(LauncherStyle.Gold))
        using (var small = new Font("Segoe UI",12,FontStyle.Bold,GraphicsUnit.Pixel))
        using (var heading = new Font("Segoe UI",32,FontStyle.Bold,GraphicsUnit.Pixel))
        using (var detail = new Font("Segoe UI",14,FontStyle.Regular,GraphicsUnit.Pixel))
        using (var ice = new SolidBrush(Color.FromArgb(206,221,237)))
        {
            for (int i=0; i<3; i++)
            {
                int x = 29 + 8*i;
                g.FillPolygon(orange,new Point[]{new Point(x,43),new Point(x+5,30),
                    new Point(x+10,30),new Point(x+5,43)});
            }
            g.DrawString("THROUGH THE INFERNO",small,orange,61,27);
            g.DrawString("Mission Configurator",heading,Brushes.White,24,48);
            g.DrawString(Text,detail,ice,28,102);
        }
    }
}

// Keep Button's keyboard, default-action and accessibility behavior.
internal sealed class LauncherButton : Button
{
    bool hover, space;

    public LauncherButton()
    {
        DoubleBuffered = true;
        SetStyle(ControlStyles.ResizeRedraw, true);
    }

    protected override void OnMouseEnter(EventArgs e) { base.OnMouseEnter(e); hover=true; Invalidate(); }
    protected override void OnMouseLeave(EventArgs e) { base.OnMouseLeave(e); hover=false; Invalidate(); }
    protected override void OnMouseCaptureChanged(EventArgs e) { base.OnMouseCaptureChanged(e); Invalidate(); }
    protected override void OnLostFocus(EventArgs e) { space=false; base.OnLostFocus(e); Invalidate(); }

    protected override void OnKeyDown(KeyEventArgs e)
    {
        if (e.KeyCode==Keys.Space) { space=true; Invalidate(); }
        base.OnKeyDown(e);
    }

    protected override void OnKeyUp(KeyEventArgs e)
    {
        if (e.KeyCode==Keys.Space) { space=false; Invalidate(); }
        base.OnKeyUp(e);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        if (SystemInformation.HighContrast) { base.OnPaint(e); return; }
        var g = e.Graphics;
        g.Clear(Parent == null ? LauncherStyle.Background : Parent.BackColor);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        float stroke = Math.Max(1f, Height / 36f);
        float d = Height * .50f;
        float start = stroke / 2;
        float right = Width - d - start, bottom = Height - d - start;
        bool pressed = space || (hover && Capture && (MouseButtons & MouseButtons.Left)!=0);
        Color fill = !Enabled ? LauncherStyle.Surface : pressed ? FlatAppearance.MouseDownBackColor :
                     hover ? FlatAppearance.MouseOverBackColor : BackColor;
        Color ink = Enabled ? ForeColor : LauncherStyle.Muted;
        using (var outline = new GraphicsPath())
        {
            outline.AddArc(start,start,d,d,180,90);
            outline.AddArc(right,start,d,d,270,90);
            outline.AddArc(right,bottom,d,d,0,90);
            outline.AddArc(start,bottom,d,d,90,90);
            outline.CloseFigure();
            using (var brush = new SolidBrush(fill)) g.FillPath(brush,outline);
            if (FlatAppearance.BorderSize>0)
                using (var pen = new Pen(FlatAppearance.BorderColor,stroke)) g.DrawPath(pen,outline);
        }
        TextRenderer.DrawText(g,Text,Font,ClientRectangle,ink,
            TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter |
            TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix);
        if (Focused && ShowFocusCues)
            ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(ClientRectangle,-7,-5),ink,fill);
    }
}

internal static class LauncherStyle
{
    internal static readonly Color Gold = Color.FromArgb(255,183,72);
    internal static readonly Color Background = Color.FromArgb(17,26,39);
    internal static readonly Color Surface = Color.FromArgb(30,44,62);
    internal static readonly Color Line = Color.FromArgb(57,74,94);
    internal static readonly Color Muted = Color.FromArgb(188,205,224);
    internal static readonly Color Ink = Color.FromArgb(18,25,33);
    internal static void Style(Button button, bool primary)
    {
        button.FlatStyle = FlatStyle.Flat;
        button.UseVisualStyleBackColor = false;
        button.Cursor = Cursors.Hand;
        button.FlatAppearance.BorderSize = primary ? 0 : 1;
        button.FlatAppearance.BorderColor = Line;
        button.BackColor = primary ? Gold : Surface;
        button.ForeColor = primary ? Ink : Color.White;
        button.FlatAppearance.MouseOverBackColor = primary ? Color.FromArgb(255,204,120) : Color.FromArgb(45,62,84);
        button.FlatAppearance.MouseDownBackColor = primary ? Color.FromArgb(235,154,43) : Line;
        if (primary) button.Font = new Font("Segoe UI",10.5f,FontStyle.Bold);
    }
    internal static void Select(Button button, bool selected)
    {
        button.BackColor = selected ? Color.FromArgb(56,46,35) : Surface;
        button.ForeColor = selected ? Gold : Color.White;
        button.FlatAppearance.BorderColor = selected ? Gold : Line;
        button.AccessibleDescription = selected ? "Selected installation location" : null;
    }
}
