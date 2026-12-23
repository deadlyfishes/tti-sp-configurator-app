using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Setup : Form
{
    readonly TextBox path = new TextBox();
    readonly Label version = new Label();
    readonly Label status = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Button browse = new Button(), personal = new Button(), standard = new Button();
    readonly Button action = new Button(), close = new Button(), reinstall = new Button();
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

    void AddLink(string caption, int x, int y, int width, Func<string> getUrl)
    {
        var link = Put(new LinkLabel(),caption,x,y,width,26);
        link.LinkColor = link.VisitedLinkColor = version.ForeColor;
        link.ActiveLinkColor = Color.White;
        link.LinkClicked += delegate {
            string url = getUrl();
            try { Process.Start(new ProcessStartInfo(url){UseShellExecute=true}); }
            catch { MessageBox.Show(this,url,caption); }
        };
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
        BackColor = Color.FromArgb(15,29,46);
        ForeColor = Color.White;
        ClientSize = new Size(552,installOnly ? 434 : 466);
        var title = Put(new Label(),Package.Title,22,17,508,37);
        title.Font = new Font("Segoe UI",17,FontStyle.Bold);
        Put(version,"Windows",24,57,507,24);
        version.ForeColor = Color.FromArgb(130,211,255);
        Put(new Label(),"Install location",24,96,490,22);
        Put(path,protectedFolder ?? Locations.Find(),24,122,503,29);
        path.ReadOnly = true;
        Put(standard,"Program Files",24,157,147,31);
        Put(personal,"Just for me",180,157,145,31);
        Put(browse,"Choose folder...",334,157,193,31);
        Put(desktop,"Create a desktop shortcut",24,202,244,27);
        Put(menu,"Add to the Start menu",275,202,252,27);
        desktop.Checked = menu.Checked = true;
        Put(reinstall,"Reinstall...",24,203,147,32);
        reinstall.Visible=false;
        reinstall.Click += delegate {
            repair=true;
            ready=false;
            reinstall.Visible=false;
            desktop.Visible=menu.Visible=true;
            desktop.Enabled=menu.Enabled=true;
            if (release==null) Run(false); else ShowRelease();
        };
        Put(bar,"",24,248,503,7);
        Put(status,"",24,269,503,66);
        if (!installOnly)
            AddLink("Download portable ZIP",24,369,230,
                () => release == null ? Package.Releases+"/latest" : Package.Select(release).browser_download_url);
        Put(close,"Cancel",267,359,105,39);
        Put(action,"Install",382,359,145,39);
        foreach (Button b in new[] {reinstall,standard, personal, browse, close, action})
        {
            b.FlatStyle = FlatStyle.Flat;
            b.FlatAppearance.BorderSize = 0;
            b.BackColor = Color.FromArgb(44,67,93);
        }
        action.BackColor = Color.FromArgb(98,201,252);
        action.ForeColor = BackColor;
        AcceptButton = action;
        CancelButton = close;
        if (installOnly)
        {
            standard.Visible = personal.Visible = browse.Visible = desktop.Visible = menu.Visible = false;
            Put(new Label(),"Windows administrator approval applies to this install only.\nShortcuts and launch are handled by your original window.",24,167,502,70);
        }
        else
        {
            Put(new Panel(),"",24,413,503,1).BackColor = close.BackColor;
            AddLink("GitHub Releases",24,427,155,() => Package.Releases);
            AddLink("Download TTI SP Missions",188,427,339,() => "https://throughtheinferno.com/single-player-missions/");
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
        path.SelectionStart = path.TextLength;
        path.ScrollToCaret();
        bar.Value = 0;
        string installed = Locations.VersionAt(location);
        ready = !installOnly && !String.IsNullOrEmpty(installed);
        reinstall.Visible = ready;
        desktop.Enabled = menu.Enabled = !ready;
        desktop.Visible = menu.Visible = !ready && !installOnly;
        if (ready)
        {
            version.Text = "Installed   /   v" + installed;
            status.Text = "Launch this copy or reinstall the latest release. Reinstall keeps a backup of the old app files.";
            action.Text = "Launch";
            action.Enabled = true;
            close.Text = "Close";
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
        version.Text = String.Format("Windows   /   {0}   /   {1:F1} MB download",release.tag_name,Package.Select(release).size/1e6);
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
            path.Text==Locations.Default ? "Program Files requires administrator permission for installation and updates. Choose Just for me for updates without elevation." :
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
        if (download && repair && MessageBox.Show(this,
            "Reinstall "+release.tag_name+" in this folder?\n\n"+path.Text+
            "\n\nThe existing EXE, bundled documentation and tti_configurator_data will be moved to a dated TTI Backup folder here. Other files will stay in place.",
            "Confirm reinstall",MessageBoxButtons.YesNo,MessageBoxIcon.Question,
            MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
        job = new CancellationTokenSource();
        var stop = job.Token;
        string location = path.Text;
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
                    action.Text = "Launch";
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
