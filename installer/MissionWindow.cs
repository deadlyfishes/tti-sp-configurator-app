using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class MissionWindow : Form
{
    readonly Label source = new Label(), versions = new Label(), summary = new Label();
    readonly ListView files = new ListView();
    readonly Button browse, defaults, refresh;
    string custom;
    CancellationTokenSource current;

    Button AddButton(string text,int left,int top,int width,Action handler)
    {
        var b = new LauncherButton {Text=text,Bounds=new Rectangle(left,top,width,36)};
        LauncherStyle.Style(b,false);
        b.Click+=delegate { handler(); };
        Controls.Add(b);
        return b;
    }

    void Open(string url)
    {
        try { Process.Start(new ProcessStartInfo(url) {UseShellExecute=true}); }
        catch { MessageBox.Show(this,url,Text); }
    }

    internal MissionWindow()
    {
        Text="TTI SP Mission Updates";
        StartPosition=FormStartPosition.CenterParent;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=MinimizeBox=false;
        ShowInTaskbar=false;
        AutoScaleDimensions=new SizeF(96,96);
        AutoScaleMode=AutoScaleMode.Dpi;
        Font=new Font("Segoe UI",10);
        BackColor=LauncherStyle.Background;
        ForeColor=Color.White;
        ClientSize=new Size(776,534);
        versions.SetBounds(20,18,732,34);
        versions.Font=new Font("Segoe UI",13,FontStyle.Bold);
        summary.SetBounds(21,54,735,42);
        summary.ForeColor=LauncherStyle.Muted;
        source.SetBounds(21,104,387,32);
        source.AutoEllipsis=true;
        source.UseMnemonic=false;
        source.ForeColor=LauncherStyle.Muted;
        Controls.AddRange(new Control[]{versions,summary,source});
        defaults=AddButton("Saved Games",418,96,145,delegate { SelectFolder(""); });
        browse=AddButton("Choose Folder...",574,96,180,Browse);
        files.SetBounds(22,146,732,255);
        files.View=View.Details;
        files.BorderStyle=BorderStyle.None;
        files.BackColor=LauncherStyle.Ink;
        files.ForeColor=Color.White;
        files.FullRowSelect=true;
        files.MultiSelect=false;
        files.ShowItemToolTips=true;
        files.AccessibleName="TTI SP mission versions";
        files.HeaderStyle=ColumnHeaderStyle.Nonclickable;
        files.Columns.Add("Mission file",396);
        files.Columns.Add("Local version",130);
        files.Columns.Add("Status",182);
        Controls.Add(files);
        Controls.Add(new Label {Text="Only the public changelog is requested. Your missions stay on this PC. Download updates separately to keep your custom edits.",
            Bounds=new Rectangle(21,413,731,49), ForeColor=LauncherStyle.Muted});
        AddButton("View Changelog",22,474,163,()=>Open(MissionUpdates.Changelog));
        AddButton("Download Missions",195,474,193,()=>Open(MissionUpdates.Downloads));
        refresh=AddButton("Check Again",477,474,144,Check);
        CancelButton=AddButton("Close",631,474,123,Close);
        custom=Locations.Preference("MissionFolder");
        Shown+=delegate { Check(); };
        FormClosing+=delegate { if (current!=null) current.Cancel(); };
    }

    void Browse()
    {
        using (var chooser=new FolderBrowserDialog())
        {
            chooser.ShowNewFolderButton=false;
            chooser.Description="Choose a Missions folder. Subfolders will also be checked for TTI SP .miz files.";
            if (Directory.Exists(custom)) chooser.SelectedPath=custom;
            if (chooser.ShowDialog(this)==DialogResult.OK) SelectFolder(chooser.SelectedPath);
        }
    }

    void SelectFolder(string path)
    {
        custom=path;
        try { Locations.SavePreference("MissionFolder",path); }
        catch { MessageBox.Show(this,"This folder is selected for this session only.",Text); }
        Check();
    }

    internal void Display(MissionUpdates.Report report, string latest)
    {
        string online=latest==null ? "unavailable" : "v"+latest;
        string local=report.Newest==null ? "unverified" : "v"+report.Newest;
        versions.Text="TTI website   "+online+"       /       Newest local release   "+local;
        int older=0;
        files.BeginUpdate();
        files.Items.Clear();
        foreach (var m in report.Items)
        {
            string status=m.Status(latest);
            var row=new ListViewItem(new[]{Path.GetFileName(m.Path), m.Version==null?"Unknown":"v"+m.Version,status});
            row.ToolTipText=m.Path;
            if (status=="Update available") { older++; row.ForeColor=LauncherStyle.Gold; }
            else if (status=="Up to date") row.ForeColor=Color.FromArgb(151,226,193);
            files.Items.Add(row);
        }
        files.EndUpdate();
        summary.Text=report.Folders==0 ? "Missions folder not found. Choose the folder where you keep your .miz files." :
            report.Items.Count==0 ? "No TTI SP missions found here. Choose a different folder or download a mission." :
            latest==null ? "Could not verify a release on the TTI website. Local labels are shown below." :
            older!=0 ? String.Format("{0} of {1} mission files have an older release. Check for a newer copy before replacing custom missions.",older,report.Items.Count) :
            report.Newest==null ? "No verified local release. Test builds and filename-only labels are listed separately." :
            "No newer release listed for the verified missions. Test builds and filename-only labels are excluded.";
        if (report.Skipped!=0) summary.Text+="   Skipped unreadable items: "+report.Skipped+".";
    }

    async void Check()
    {
        if (current!=null) return;
        current=new CancellationTokenSource();
        CancellationToken token=current.Token;
        refresh.Enabled=browse.Enabled=defaults.Enabled=false;
        bool automatic=String.IsNullOrEmpty(custom);
        source.Text=automatic ? @"Saved Games  /  DCS and DCS.openbeta  /  Missions" : custom;
        versions.Text="Checking TTI SP missions...";
        summary.Text="Reading mission labels and checking the TTI changelog.";
        files.Items.Clear();
        try
        {
            var site=Task.Run(()=> {
                try { return MissionUpdates.Latest(token); }
                catch (Exception) { return null; }
            });
            var report=await Task.Run(()=>MissionUpdates.Scan(automatic ? MissionUpdates.Defaults() : new[]{custom},token));
            if (token.IsCancellationRequested) return;
            if (!site.IsCompleted)
            {
                Display(report,null);
                versions.Text="Checking the TTI website...";
                summary.Text="Local scan complete. Waiting for the public changelog.";
                foreach (ListViewItem row in files.Items)
                    if (row.SubItems[2].Text=="Website unavailable") row.SubItems[2].Text="Checking...";
            }
            string latest=await site;
            if (!token.IsCancellationRequested) Display(report,latest);
        }
        catch (Exception)
        {
            if (!token.IsCancellationRequested)
            {
                versions.Text="Could not read the missions folder";
                summary.Text="Choose another folder and try again.";
            }
        }
        finally
        {
            current.Dispose();
            current=null;
            if (!IsDisposed) refresh.Enabled=browse.Enabled=defaults.Enabled=true;
        }
    }
}
