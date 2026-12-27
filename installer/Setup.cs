using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Setup : Form
{
    readonly Button change = new LauncherButton();
    readonly Label heading = new Label();
    readonly Panel dividerLine = new Panel(), footerLine = new Panel();
    readonly Label platform = new Label();
    readonly Panel tools = new Panel();
    readonly Label dcsFolder = new Label();
    readonly Button locateDcs = new LauncherButton(), launchDcs = new LauncherButton();
    string dcsPath;
    LinkLabel portable, releases, missions;
    readonly ToolTip locationTip = new ToolTip();
    readonly TextBox path = new TextBox();
    readonly LauncherBanner version = new LauncherBanner();
    readonly Label status = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Button browse = new LauncherButton(), personal = new LauncherButton(), standard = new LauncherButton();
    readonly Button action = new LauncherButton(), close = new LauncherButton(), reinstall = new LauncherButton();
    readonly CheckBox desktop = new CheckBox(), menu = new CheckBox();
    readonly bool installOnly;
    Package.Release release;
    CancellationTokenSource job;
    bool ready, waiting, repair, alternate;
    internal bool Installed;

    T Put<T>(T control, string caption, int x, int y, int w, int h) where T : Control
    {
        control.Text = caption;
        control.SetBounds(x,y,w,h);
        Controls.Add(control);
        return control;
    }

    LinkLabel AddLink(string caption, int x, int y, int width, Func<string> getUrl)
    {
        var link = Put(new LinkLabel(),caption,x,y,width,26);
        link.LinkColor = link.VisitedLinkColor = Color.FromArgb(151,204,247);
        link.LinkBehavior = LinkBehavior.HoverUnderline;
        link.TextAlign = ContentAlignment.MiddleLeft;
        link.Font = new Font("Segoe UI",9.5f);
        link.ActiveLinkColor = Color.White;
        link.LinkClicked += delegate {
            string url = getUrl();
            try { Process.Start(new ProcessStartInfo(url){UseShellExecute=true}); }
            catch { MessageBox.Show(this,url,caption); }
        };
        return link;
    }

    internal Setup(string protectedFolder, bool protectedRepair=false)
    {
        installOnly = protectedFolder != null;
        repair = protectedRepair;
        Text = Package.Title + (installOnly ? " Setup" : " Launcher");
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        AutoScaleDimensions = new SizeF(96,96);
        AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Segoe UI",10);
        DoubleBuffered = true;
        BackColor = LauncherStyle.Background;
        ForeColor = Color.FromArgb(242,247,251);
        ClientSize = new Size(664,installOnly ? 444 : 698);
        Put(version,"Windows launcher",0,0,664,150);
        version.TextChanged += delegate { version.Invalidate(); };

        Put(heading,"Install location",28,169,600,26);
        heading.Font = new Font("Segoe UI",11,FontStyle.Bold);
        int fieldY = installOnly ? 204 : 245;
        Put(standard,"Program Files",30,201,194,35);
        Put(personal,"Just for me",235,201,194,35);
        Put(browse,"Choose folder...",440,201,194,35);
        Put(path,protectedFolder ?? Locations.Find(),43,fieldY+10,578,24);
        path.TextChanged += delegate { locationTip.SetToolTip(path,path.Text); };
        locationTip.SetToolTip(path,path.Text);
        path.AccessibleName = "Installation folder";
        path.BorderStyle = BorderStyle.None;
        path.BackColor = LauncherStyle.Ink;
        path.ForeColor = LauncherStyle.Muted;
        path.ReadOnly = true;

        Put(desktop,"Create a desktop shortcut",30,298,284,28);
        Put(menu,"Add to the Start menu",330,298,300,28);
        desktop.Checked = menu.Checked = true;
        desktop.Cursor = menu.Cursor = Cursors.Hand;
        Put(change,"Change location",30,295,165,34);
        change.Visible = false;
        change.Click += delegate {
            Compact(false);
            standard.Focus();
        };
        Put(reinstall,"Reinstall...",206,295,146,34);
        reinstall.Visible=false;
        reinstall.Click += delegate {
            Compact(false);
            repair=true;
            ready=false;
            reinstall.Visible=false;
            desktop.Visible=menu.Visible=true;
            desktop.Enabled=menu.Enabled=true;
            if (release==null) Run(false); else ShowRelease();
        };

        int divider = installOnly ? 317 : 350;
        Put(dividerLine,"",30,divider,604,1).BackColor = LauncherStyle.Line;
        Put(bar,"",30,divider-2,604,5);
        bar.Visible = false;
        bar.BringToFront();
        Put(status,"",28,divider+15,608,64);
        status.ForeColor = LauncherStyle.Muted;
        int buttons = installOnly ? 380 : 444;
        Put(close,"Cancel",365,buttons,112,40);
        Put(action,"Install",489,buttons,145,40);
        foreach (Button b in new[] {change,reinstall,standard,personal,browse,close,action})
            LauncherStyle.Style(b,b==action);
        AcceptButton = action;
        CancelButton = close;
        if (installOnly)
        {
            standard.Visible = personal.Visible = browse.Visible = desktop.Visible = menu.Visible = false;
            Put(new Label(),"Administrator approval applies only to this installation.\nThe original window will create shortcuts and launch the app.",28,258,608,51);
        }
        else
        {
            AddTools();
            portable = AddLink("Download portable ZIP (optional)",396,660,238,
                () => release == null ? Package.Releases+"/latest" : Package.Select(release).browser_download_url);
            portable.TextAlign = ContentAlignment.MiddleRight;
            portable.AccessibleDescription = "Run a separate copy without installing it. You can skip this download when using Install.";
            Put(footerLine,"",0,649,664,1).BackColor = LauncherStyle.Line;
            releases = AddLink("GitHub Releases",29,660,142,() => Package.Releases);
            missions = AddLink("Download TTI SP Missions",182,660,207,() => MissionUpdates.Downloads);
            Put(platform,"Windows   /   x64",29,buttons+7,181,26);
            platform.TextAlign = ContentAlignment.MiddleLeft;
            platform.Font = new Font("Segoe UI",9);
            platform.ForeColor = Color.FromArgb(143,164,189);
        }
        close.Click += delegate { Close(); };
        FormClosing += delegate(object sender, FormClosingEventArgs e) {
            if (job == null) return;
            e.Cancel = true;
            if (!waiting) { job.Cancel(); status.Text = "Cancelling..."; }
        };
        standard.Click += delegate { SetLocation(Locations.Default); };
        personal.Click += delegate { SetLocation(Locations.Personal); };
        browse.Click += delegate {
            using (var chooser = new FolderBrowserDialog())
            {
                chooser.Description = "Choose a parent folder for TTI Mission Configurator.";
                if (chooser.ShowDialog(this)==DialogResult.OK) SetLocation(Locations.Under(chooser.SelectedPath));
            }
        };
        Shown += delegate { SetLocation(path.Text); };
        action.Click += delegate {
            if (ready) Launch();
            else Run(release!=null);
        };
    }

    void AddTools()
    {
        tools.SetBounds(0,505,664,144);
        Controls.Add(tools);
        tools.Controls.Add(new Panel {Width=664,Height=1,BackColor=LauncherStyle.Line});
        var title = new Font("Segoe UI",11,FontStyle.Bold);
        tools.Controls.Add(new Label {Text="DCS World",Bounds=new Rectangle(28,13,300,23),Font=title});
        dcsFolder.SetBounds(28,38,300,25);
        dcsFolder.AutoEllipsis=true;
        dcsFolder.UseMnemonic=false;
        dcsFolder.ForeColor=LauncherStyle.Muted;
        tools.Controls.Add(dcsFolder);
        locateDcs.SetBounds(340,18,144,40);
        launchDcs.SetBounds(494,18,140,40);
        launchDcs.Text="Launch DCS";
        tools.Controls.Add(new Label {Text="TTI SP Missions",Bounds=new Rectangle(28,82,380,23),Font=title});
        tools.Controls.Add(new Label {Text="Compare Saved Games with the TTI website.",
            Bounds=new Rectangle(28,107,394,26),ForeColor=LauncherStyle.Muted});
        var check = new LauncherButton {Text="Check TTI Updates",Bounds=new Rectangle(443,87,191,40)};
        foreach (Button button in new[]{locateDcs,launchDcs,check})
        {
            tools.Controls.Add(button);
            LauncherStyle.Style(button,false);
        }
        dcsPath=Locations.Preference("DcsFolder");
        RefreshDcs();
        locateDcs.Click+=delegate {
            using (var chooser=new FolderBrowserDialog())
            {
                chooser.Description="Choose the DCS World installation folder containing bin\\DCS.exe, or the bin folder itself.";
                chooser.ShowNewFolderButton=false;
                if (Directory.Exists(dcsPath)) chooser.SelectedPath=dcsPath;
                if (chooser.ShowDialog(this)!=DialogResult.OK) return;
                if (Locations.DcsExe(chooser.SelectedPath)==null)
                {
                    MessageBox.Show(this,"DCS.exe was not found. Select the DCS World installation folder or its bin folder.","DCS World");
                    return;
                }
                dcsPath=chooser.SelectedPath;
                RefreshDcs();
                try { Locations.SavePreference("DcsFolder",dcsPath); }
                catch { MessageBox.Show(this,"This path is available for this session only.","DCS World"); }
            }
        };
        launchDcs.Click+=delegate {
            try { using (Process.Start(Locations.DcsStart(dcsPath))) {} }
            catch (Exception e) { RefreshDcs(); MessageBox.Show(this,e.Message,"Could not launch DCS"); }
        };
        check.Click+=delegate { using (var dialog=new MissionWindow()) dialog.ShowDialog(this); };
    }

    void RefreshDcs()
    {
        string file=Locations.DcsExe(dcsPath);
        launchDcs.Enabled=file!=null;
        locateDcs.Text=file==null ? "Set DCS Path..." : "Change Path...";
        dcsFolder.Text=file!=null ? dcsPath : String.IsNullOrEmpty(dcsPath) ?
            "Choose your DCS installation folder." : "DCS.exe missing. Choose a new path.";
        locationTip.SetToolTip(dcsFolder,file ?? dcsPath ?? "Select the folder where DCS World is installed.");
        locationTip.SetToolTip(launchDcs,file ?? "Set the DCS path first.");
    }

    // Use the actual client width as the scale for controls moved after WinForms
    // has applied its initial DPI pass. Keep all interactive controls native.
    int Units(int pixels) { return (int)Math.Round(pixels * ClientSize.Width / 664.0); }

    void Compact(bool compact)
    {
        if (installOnly) return;
        SuspendLayout();
        heading.Text = compact ? "Installed Configurator" : "Install location";
        standard.Visible = personal.Visible = browse.Visible = !compact;
        change.Visible = compact;
        close.Visible = status.Visible = dividerLine.Visible = !compact;
        path.Top = Units(compact ? 212 : 255);
        reinstall.Top = Units(compact ? 270 : 295);
        change.Top = reinstall.Top;
        action.Top = Units(compact ? 267 : 444);
        tools.Top = Units(compact ? 333 : 505);
        footerLine.Top = Units(compact ? 477 : 649);
        portable.Top = releases.Top = missions.Top = Units(compact ? 488 : 660);
        platform.Visible = !compact;
        ClientSize = new Size(ClientSize.Width,Units(compact ? 526 : 698));
        ResumeLayout();
        Invalidate(true);
    }

    void LaunchCaption(bool readyToOpen)
    {
        if (installOnly) return;
        action.Left=Units(readyToOpen ? 438 : 489);
        action.Width=Units(readyToOpen ? 196 : 145);
        close.Left=Units(readyToOpen ? 314 : 365);
        if (readyToOpen) action.Text="Open Configurator";
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing) locationTip.Dispose();
        base.Dispose(disposing);
    }

    protected override bool ProcessDialogKey(Keys key)
    {
        if (key == Keys.Escape && change.Visible)
        {
            Close();
            return true;
        }
        return base.ProcessDialogKey(key);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        // Keep the path frame aligned with the DPI-scaled native text field.
        if (path == null) return;
        int x = Units(30);
        int top = path.Top - Units(10);
        var frame = new Rectangle(x,top,ClientSize.Width-2*x-1,path.Height+2*(path.Top-top));
        using (var brush = new SolidBrush(LauncherStyle.Ink))
        using (var pen = new Pen(LauncherStyle.Line))
        {
            e.Graphics.FillRectangle(brush,frame);
            e.Graphics.DrawRectangle(pen,frame);
        }
    }

    void SetLocation(string location)
    {
        if (!installOnly)
        {
            string selected = Locations.Available(location);
            alternate = selected!=location;
            location = selected;
            repair = Locations.Repairable(location) && String.IsNullOrEmpty(Locations.VersionAt(location));
        }
        path.Text = location;
        bool isStandard = String.Equals(location,Locations.Default,StringComparison.OrdinalIgnoreCase);
        bool isPersonal = String.Equals(location,Locations.Personal,StringComparison.OrdinalIgnoreCase);
        LauncherStyle.Select(standard,isStandard);
        LauncherStyle.Select(personal,isPersonal);
        LauncherStyle.Select(browse,!isStandard && !isPersonal);
        path.SelectionStart = path.TextLength;
        path.ScrollToCaret();
        bar.Value = 0;
        string installed = Locations.VersionAt(location);
        ready = !installOnly && !String.IsNullOrEmpty(installed);
        Compact(ready);
        LaunchCaption(ready);
        reinstall.Visible = ready;
        desktop.Enabled = menu.Enabled = !ready;
        desktop.Visible = menu.Visible = !ready && !installOnly;
        if (ready)
        {
            version.Text = "Installed    /    v" + installed;
            status.Text = "Ready to launch. Reinstalling will back up your current app files.";
            action.Enabled = true;
            close.Text = "Close";
            action.Focus();
        }
        else if (repair ? !Locations.Repairable(location) : !Locations.EmptyOrMissing(location))
        {
            version.Text = "Folder already in use";
            status.Text = "Existing files will be left alone. Choose a different location.";
            action.Enabled = false;
        }
        else if (release==null) Run(false);
        else ShowRelease();
    }

    void ShowRelease()
    {
        LaunchCaption(false);
        version.Text = String.Format("{0}    /    {1:F1} MB download",release.tag_name,Package.Select(release).size/1e6);
        close.Text = "Cancel";
        action.Text = repair ? "Reinstall" : "Install";
        action.Enabled = true;
        if (repair)
        {
            status.Text = "Close the configurator first. Setup will back up the old app files and keep custom data and icons.";
            return;
        }
        if (alternate)
        {
            status.Text = "The original folder has other files. Setup will leave it untouched and use the numbered folder above.";
            return;
        }
        status.Text = installOnly ? "Confirm this installation location to continue." :
            path.Text==Locations.Default ? "Program Files requires administrator approval for installs and updates. Choose Just for me to install without administrator access." :
            "Setup installs the latest public version. Protected folders require administrator permission.";
    }

    void Launch()
    {
        try
        {
            if (String.IsNullOrEmpty(Locations.VersionAt(path.Text))) { SetLocation(path.Text);return; }
            Process.Start(new ProcessStartInfo(Path.Combine(path.Text,Package.Exe)) {
                WorkingDirectory=path.Text,UseShellExecute=false });
            Close();
        }
        catch (Exception e) { MessageBox.Show(this,e.Message,Text); }
    }

    async Task ProtectedInstall(string location)
    {
        // Only the installation gets elevated. Never launch user apps or create
        // user shortcuts in the elevated child or trust a caller-supplied ZIP.
        waiting = true;
        close.Enabled = false;
        status.Text = "Complete installation in the Windows setup window.";
        try
        {
            var start = new ProcessStartInfo(Application.ExecutablePath,
                (repair ? "--repair-only " : "--install-only ") + "\"" + location + "\"") { UseShellExecute=true,Verb="runas" };
            using (var child = Process.Start(start))
            {
                await Task.Run(()=>child.WaitForExit());
                if (child.ExitCode != 0) throw new OperationCanceledException();
            }
            if (String.IsNullOrEmpty(Locations.VersionAt(location)))
                throw new IOException("Setup could not confirm installation.");
        }
        catch (System.ComponentModel.Win32Exception e)
        {
            if (e.NativeErrorCode==1223) throw new OperationCanceledException();
            throw;
        }
        finally { waiting=false;close.Enabled=true; }
    }

    async void Run(bool download)
    {
        if (job!=null) return;
        LaunchCaption(false);
        if (download && repair && MessageBox.Show(this,
            "Reinstall "+release.tag_name+" in this folder?\n\n"+path.Text+
            "\n\nThe existing EXE, bundled documentation and tti_configurator_data will be moved to a dated TTI Backup folder here. Other files will stay in place.",
            "Confirm reinstall",MessageBoxButtons.YesNo,MessageBoxIcon.Question,
            MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
        job = new CancellationTokenSource();
        var stop = job.Token;
        string location = path.Text;
        close.Text = "Cancel";
        bar.Visible = download;
        if (!download) version.Text = "Checking for updates...";
        action.Text = download ? (repair ? "Reinstalling..." : "Installing...") : "Checking...";
        standard.Enabled=personal.Enabled=browse.Enabled=desktop.Enabled=menu.Enabled=action.Enabled=false;
        status.Text = download ? "Connecting to GitHub..." : "Checking for the latest release...";
        bar.Value = 0;
        var progress = new Progress<Tuple<int,string>>(p => {
            if (job!=null && job.Token==stop && !stop.IsCancellationRequested && !Installed)
            { bar.Value=p.Item1;status.Text=p.Item2; }
        });
        try
        {
            if (!download)
            {
                release = await Task.Run(()=>Package.Latest(stop));
                ShowRelease();
            }
            else
            {
                if (!installOnly && location==Locations.Default && !Locations.Elevated())
                    await ProtectedInstall(location);
                else
                {
                    bool protectedPath=false;
                    try
                    {
                        await Task.Run(()=>Package.Install(release,location,(n,msg)=>
                            ((IProgress<Tuple<int,string>>)progress).Report(Tuple.Create(n,msg)),stop,repair));
                    }
                    catch (UnauthorizedAccessException)
                    {
                        if (installOnly || Locations.Elevated()) throw;
                        protectedPath=true;
                    }
                    if (protectedPath) await ProtectedInstall(location);
                }
                Installed = ready = true;
                if (!installOnly)
                {
                    string failed = Locations.Links(location,desktop.Checked,menu.Checked,
                        Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),
                        Environment.GetFolderPath(Environment.SpecialFolder.Programs));
                    status.Text = failed.Length==0 ? (repair ? "Reinstalled. Your previous files are in the dated TTI Backup folder in the install location." : "Installed successfully.") :
                        "Installed. Could not create the " + failed + " shortcut. Existing shortcuts were preserved.";
                    try { Locations.Remember(location); }
                    catch { status.Text += " The folder could not be remembered."; }
                    bar.Value = 100;
                    LaunchCaption(true);
                    close.Text = "Close";
                }
            }
        }
        catch (OperationCanceledException)
        {
            status.Text = "Installation cancelled. Choose Just for me to install without administrator access.";
        }
        catch (Exception e)
        {
            if (!stop.IsCancellationRequested)
            {
                status.Text = "Setup could not finish. Check your connection and folder, then retry.";
                MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);
                release = null;
                action.Text = "Retry";
            }
        }
        finally
        {
            bar.Visible = false;
            if (Installed && !installOnly)
            {
                version.Text = "Installed    /    " + release.tag_name;
                desktop.Visible=menu.Visible=false;
            }
            else if (release==null)
            {
                version.Text = "Release unavailable";
                action.Text = "Retry";
            }
            else if (download && !Installed)
                action.Text = repair ? "Reinstall" : "Install";
            job.Dispose();
            job=null;
            if ((stop.IsCancellationRequested && !Installed) || (installOnly && Installed)) Close();
            else
            {
                action.Enabled=true;
                standard.Enabled=personal.Enabled=browse.Enabled=desktop.Enabled=menu.Enabled=!Installed;
            }
        }
    }

    [STAThread]
    static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        string fixedLocation=null;
        if (args.Length!=0)
        {
            if (args.Length!=2 || (args[0]!="--install-only" && args[0]!="--repair-only") || !Locations.Elevated()) return 2;
            fixedLocation=Path.GetFullPath(args[1]);
            if (!Locations.AppFolder(fixedLocation)
                || fixedLocation.StartsWith(@"\\") || fixedLocation.IndexOf('"')>=0) return 2;
        }
        using (var form = new Setup(fixedLocation,args.Length==2 && args[0]=="--repair-only"))
        {
            Application.Run(form);
            return form.Installed || fixedLocation==null ? 0 : 1;
        }
    }
}
