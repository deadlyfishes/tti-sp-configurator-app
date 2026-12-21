using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Setup : Form
{
    const string Folder = "TTI Mission Configurator";
    readonly TextBox path = new TextBox();
    readonly Label version = new Label();
    readonly Label status = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Button browse = new Button();
    readonly Button install = new Button();
    readonly Button close = new Button();
    readonly CheckBox desktop = new CheckBox();
    Package.Release release;
    CancellationTokenSource job;
    bool finished;

    T Put<T>(T control, string caption, int x, int y, int w, int h) where T : Control
    {
        control.Text = caption;
        control.SetBounds(x,y,w,h);
        Controls.Add(control);
        return control;
    }

    Setup()
    {
        Text = Package.Title + " Setup";
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        AutoScaleDimensions = new SizeF(96,96);
        AutoScaleMode = AutoScaleMode.Dpi;
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(15,29,46);
        ForeColor = Color.White;
        ClientSize = new Size(528,342);
        var title = Put(new Label(), Package.Title,24,19,484,38);
        title.Font = new Font("Segoe UI",17,FontStyle.Bold);
        Put(version, "Latest Windows release from GitHub",26,61,480,26);
        version.ForeColor = Color.FromArgb(130,211,255);
        Put(new Label(),"Install location",26,105,470,23);
        Put(path,Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                             "Programs", Folder),26,131,379,28);
        path.ReadOnly = true;
        Put(browse,"Change...",413,129,89,30);
        Put(desktop,"Create a desktop shortcut",26,169,450,27);
        desktop.Checked = true;
        Put(bar,"",26,208,476,7);
        Put(status,"",26,223,476,50);
        Put(close,"Cancel",264,283,103,36);
        Put(install,"Install",375,283,127,36);
        foreach (Button b in new[] {browse, close, install})
        {
            b.FlatStyle = FlatStyle.Flat;
            b.FlatAppearance.BorderSize = 0;
            b.BackColor = Color.FromArgb(44,67,93);
        }
        install.BackColor = Color.FromArgb(98,201,252);
        install.ForeColor = BackColor;
        AcceptButton = install;
        CancelButton = close;
        close.Click += delegate { Close(); };
        FormClosing += delegate(object sender, FormClosingEventArgs e) {
            if (job != null) { e.Cancel = true; job.Cancel(); status.Text = "Cancelling..."; }
        };
        browse.Click += delegate {
            using (var chooser = new FolderBrowserDialog())
            {
                chooser.Description = "Choose a parent folder. Setup will create a " + Folder + " folder inside.";
                if (chooser.ShowDialog(this) == DialogResult.OK) path.Text = Path.Combine(chooser.SelectedPath,Folder);
            }
        };
        Shown += delegate { Run(false); };
        install.Click += delegate {
            if (finished)
            {
                try { Process.Start(new ProcessStartInfo(Path.Combine(path.Text,Package.Exe)) {
                    WorkingDirectory = path.Text, UseShellExecute = true }); Close(); }
                catch (Exception e) { MessageBox.Show(this,e.Message,Text); }
            }
            else Run(release != null);
        };
    }

    void Shortcut(string location)
    {
        string link = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),Folder + ".lnk");
        if (File.Exists(link)) throw new IOException("A desktop shortcut already exists.");
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut = shell.CreateShortcut(link);
        shortcut.TargetPath = Path.Combine(location, Package.Exe);
        shortcut.WorkingDirectory = location;
        shortcut.Save();
    }

    async void Run(bool download)
    {
        if (job != null) return;
        job = new CancellationTokenSource();
        var stop = job.Token;
        string location = path.Text;
        browse.Enabled = desktop.Enabled = install.Enabled = false;
        status.Text = download ? "Connecting to GitHub..." : "Checking for the latest release...";
        bar.Value = 0;
        var progress = new Progress<Tuple<int,string>>(p => {
            if (job != null && job.Token == stop && !stop.IsCancellationRequested)
            { bar.Value = p.Item1; status.Text = p.Item2; }
        });
        try
        {
            if (!download)
            {
                release = await Task.Run(() => Package.Latest(stop));
                version.Text = String.Format("Windows   /   {0}   /   {1:F1} MB download", release.tag_name,
                                              Package.Select(release).size/1e6);
                install.Text = "Install";
                status.Text = "Installs for your Windows account. No Python setup required.";
            }
            else
            {
                await Task.Run(() => Package.Install(release,location,(n,msg) =>
                    ((IProgress<Tuple<int,string>>)progress).Report(Tuple.Create(n,msg)),stop));
                finished = true;
                bar.Value = 100;
                status.Text = "Installed successfully.";
                install.Text = "Launch";
                close.Text = "Close";
                if (desktop.Checked)
                {
                    try { Shortcut(location); }
                    catch { status.Text = "Installed successfully. Open the EXE in the folder above. No new shortcut was created."; }
                }
            }
        }
        catch (Exception e)
        {
            if (!stop.IsCancellationRequested)
            {
                status.Text = "Setup could not finish. Check the connection and folder, then retry.";
                MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);
                release = null;
                install.Text = "Retry";
            }
        }
        finally
        {
            job.Dispose();
            job = null;
            if (stop.IsCancellationRequested && !finished) Close();
            else { install.Enabled = true; browse.Enabled = desktop.Enabled = !finished; }
        }
    }

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Setup());
    }
}
