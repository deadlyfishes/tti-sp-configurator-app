using System;
using System.IO;
using System.IO.Compression;
using System.Threading;
using System.Web.Script.Serialization;

class Tests
{
    static void Reject(Action action)
    {
        try { action(); }
        catch (InvalidDataException) { return; }
        throw new Exception("Expected rejection");
    }

    static void CheckLauncher(string folder,string app,string version)
    {
        if (Locations.VersionAt(app) != version || Locations.VersionAt(folder)!=null)
            throw new Exception("Wrong installation detection");
        if (!Locations.Default.Equals(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            Package.Title)) || Locations.Under(Locations.Default)!=Locations.Default)
            throw new Exception("Wrong Program Files default");
        for (int mask=0;mask<4;mask++)
        {
            string d = Path.Combine(folder,"desktop"+mask);
            string m = Path.Combine(folder,"menu"+mask);
            bool desktop = (mask&1)!=0, menu=(mask&2)!=0;
            if (Locations.Links(app,desktop,menu,d,m)!="") throw new Exception("Shortcut failure");
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            foreach (string path in new[]{d,m})
            {
                string link = Path.Combine(path,Package.Title+".lnk");
                if (File.Exists(link)!=(path==d?desktop:menu)) throw new Exception("Wrong shortcut");
                if (!File.Exists(link)) continue;
                dynamic shortcut = shell.CreateShortcut(link);
                if (!String.Equals(Path.GetFullPath((string)shortcut.TargetPath),Path.GetFullPath(Path.Combine(app,Package.Exe)),
                                   StringComparison.OrdinalIgnoreCase) && !File.Exists((string)shortcut.TargetPath))
                    throw new Exception("Shortcut target missing");
                if (Package.Hash((string)shortcut.TargetPath)!=Package.Hash(Path.Combine(app,Package.Exe)))
                    throw new Exception("Wrong shortcut target");
            }
        }
        using (var form=new Setup(null))
        {
            int options=0;
            var links=new System.Collections.Generic.HashSet<string>();
            foreach (System.Windows.Forms.Control c in form.Controls)
            {
                if (c is System.Windows.Forms.CheckBox && ((System.Windows.Forms.CheckBox)c).Checked) options++;
                if (!(c is System.Windows.Forms.LinkLabel)) continue;
                links.Add(c.Text);
                if (c.Top <= ((System.Windows.Forms.Button)form.AcceptButton).Bottom)
                    throw new Exception("Expected all download links in the footer");
                if (!form.ClientRectangle.Contains(c.Bounds) || c.PreferredSize.Width > c.Width)
                    throw new Exception("Clipped launcher link: "+c.Text);
                foreach (System.Windows.Forms.Control other in form.Controls)
                    if (other!=c && c.Bounds.IntersectsWith(other.Bounds))
                        throw new Exception("Overlapping launcher link: "+c.Text);
            }
            if (options!=2) throw new Exception("Expected two independent shortcut options");
            if (!links.SetEquals(new[]{"Download portable ZIP (optional)","GitHub Releases","Download TTI SP Missions"}))
                throw new Exception("Missing launcher download links");
        }
        using (var elevated=new Setup(app))
            foreach (System.Windows.Forms.Control c in elevated.Controls)
                if (c is System.Windows.Forms.LinkLabel) throw new Exception("Unexpected link in administrator window");
        Console.WriteLine("Program Files default, launcher detection and all four shortcut combinations passed.");
    }

    static void CheckInstalledView(string location)
    {
        using (var form = new Setup(null))
        {
            form.Opacity = 0;
            form.ShowInTaskbar = false;
            foreach (System.Windows.Forms.Control control in form.Controls)
                if (control is System.Windows.Forms.TextBox) control.Text = location;
            form.Show();
            System.Windows.Forms.Application.DoEvents();
            var action = (System.Windows.Forms.Button)form.AcceptButton;
            System.Windows.Forms.Button change = null;
            int links = 0;
            foreach (System.Windows.Forms.Control c in form.Controls)
            {
                if (!c.Visible) continue;
                if (c.Text=="Change location") change=(System.Windows.Forms.Button)c;
                if (c is System.Windows.Forms.LinkLabel)
                {
                    links++;
                    if (c.Top <= action.Bottom || c.PreferredSize.Width > c.Width)
                        throw new Exception("Invalid compact footer link: "+c.Text);
                }
                if (c is System.Windows.Forms.CheckBox || !form.ClientRectangle.Contains(c.Bounds))
                    throw new Exception("Unexpected or clipped installed control: "+c.Text);
                foreach (System.Windows.Forms.Control other in form.Controls)
                    if (other!=c && other.Visible && c.Bounds.IntersectsWith(other.Bounds))
                        throw new Exception("Overlapping installed controls: "+c.Text+" and "+other.Text);
            }
            var buttons=new System.Collections.Generic.HashSet<string>();
            foreach (System.Windows.Forms.Control parent in form.Controls)
                foreach (System.Windows.Forms.Control child in parent.Controls)
                {
                    if (!child.Visible) continue;
                    if (!parent.ClientRectangle.Contains(child.Bounds)) throw new Exception("Clipped: "+child.Text);
                    foreach (System.Windows.Forms.Control other in parent.Controls)
                        if (other!=child && other.Visible && child.Bounds.IntersectsWith(other.Bounds))
                            throw new Exception("Overlapping DCS tools: "+child.Text);
                    if (child is System.Windows.Forms.Button) buttons.Add(child.Text);
                }
            if (!buttons.Contains("Launch DCS") || !buttons.Contains("Check TTI Updates"))
                throw new Exception("Missing DCS or mission controls");
            if (links!=3 || change==null || action.Text!="Open Configurator" || !action.Enabled || !action.Visible)
                throw new Exception("Installed copy did not open in compact mode");
            int height = form.Height;
            change.PerformClick();
            if (form.Height<=height || change.Visible || !action.Visible || action.Text!="Open Configurator")
                throw new Exception("Cannot expand installation settings");
            form.Close();
        }
        Console.WriteLine("Compact launch view, links and location controls passed.");
    }

    static void Sample(string folder,string name,string data)
    {
        using (var f=File.Create(Path.Combine(folder,name+".miz")))
        using (var z=new ZipArchive(f,ZipArchiveMode.Create))
        {
            if (data==null) z.CreateEntry("l10n/DEFAULT/TTI_DatabaseSpawning_Blue_Air_SP.lua");
            else using (var text=new StreamWriter(z.CreateEntry("l10n/DEFAULT/Mission Settings.lua").Open()))
                text.Write(data);
        }
    }

    static void MissionTools(string folder)
    {
        string root = Path.Combine(folder,"DCS World");
        string bin = Directory.CreateDirectory(Path.Combine(root,"bin")).FullName;
        if (Locations.DcsExe(root)!=null) throw new Exception("Invalid DCS folder accepted");
        string exe = Path.Combine(bin,"DCS.exe");
        File.WriteAllText(exe,"fixture, never executed");
        var start = Locations.DcsStart(root);
        if (start.FileName!=exe || start.Arguments!="" || start.UseShellExecute ||
            start.WorkingDirectory!=bin || Locations.DcsExe(bin)!=exe)
            throw new Exception("Incorrect launch command");
        string html = "<p>TTI SP v9.9</p><!--<h2>TTI SP v9.8</h2>--><h3>Configurator v0.21a</h3>"+
            "<h2 class='wp-block-heading'><b>TTI SP</b>&nbsp;v2.10.1a &#8211; TTI Mission Configurator v0.20M</h2>"+
            "<h2>TTI SP v2.9.1a</h2>";
        if (MissionUpdates.Published(html)!="2.10.1a" || MissionUpdates.Published("<p>TTI SP v9.8</p>")!=null ||
            MissionUpdates.Published("<h2>TTI SP v2.9.1a TEST</h2>")!=null)
            throw new Exception("Incorrect TTI release heading");
        string missions=Directory.CreateDirectory(Path.Combine(root,"Missions","My exports")).FullName;
        string release="-- tti_mission_version = \"8.8\"\r\n--[[\ntti_mission_version = \"8.7\"\n]]\n"+
            "tti_mission_version = \"2.9.1c\" -- current\r\ntti_mission_status = \"RELEASE\"\n";
        Sample(missions,"My Hornet v9.1",release);
        Sample(missions,"Pilot",release.Replace("2.9.1c","2.10.1A"));
        Sample(missions,"Syria",release.Replace("2.9.1c","2.10.1b"));
        Sample(missions,"Test",release.Replace("RELEASE","TEST") + "tti_mission_revision = 7");
        Sample(missions,"Old v2.4.1a",null);
        Sample(missions,"Other","-- unrelated mission");
        Sample(missions,"Ambiguous",release+release);
        File.WriteAllText(Path.Combine(missions,"broken.miz"),"invalid");
        var report=MissionUpdates.Scan(new[]{root},CancellationToken.None);
        var states=new System.Collections.Generic.HashSet<string>();
        foreach (var m in report.Items) states.Add(m.Status("2.10.1a"));
        if (!states.SetEquals(new[]{"Up to date","Update available","Newer than website","Filename only","Test build 7","Unverified label"})
            || report.Newest!="2.10.1b" || report.Skipped!=1 || report.Items.Count!=6)
            throw new Exception("TTI scan or release comparison failed: "+String.Join(", ",states));
        if (report.Items.Find(m=>m.Version=="2.9.1c" && m.Note==null).Status(null)!="Website unavailable")
            throw new Exception("Guessed release while offline");
        Console.WriteLine("DCS path, mission scan, version comparisons and offline checks passed.");
    }

    static void TestExistingFolders(string folder,string app)
    {
        string desktop = Path.Combine(folder,"Desktop");
        string target = Locations.Under(desktop);
        Directory.CreateDirectory(target);
        File.WriteAllText(Path.Combine(desktop,"leave.txt"),"safe");
        if (target!=Path.Combine(desktop,Package.Title) || Locations.Available(target)!=target)
            throw new Exception("Empty Desktop subfolder not reused");
        File.WriteAllText(Path.Combine(target,"user.txt"),"personal");
        if (Locations.Available(target)!=target+" (2)") throw new Exception("Expected numbered folder");
        try
        {
            Package.Commit(app,target,true);
            throw new Exception("Replaced an unrecognized folder");
        }
        catch (IOException) { }
        if (File.ReadAllText(Path.Combine(target,"user.txt"))!="personal") throw new Exception("User file lost");
        string dest=Locations.Available(target);
        Directory.CreateDirectory(dest);
        Package.Commit(app,dest,false);
        if (!Locations.Repairable(dest) || Locations.Available(dest)!=dest)
            throw new Exception("Valid installation was not detected");
        CheckInstalledView(dest);
        string pack=Path.Combine(dest,Package.Data,"TTI-data.json");
        string mission=Path.Combine(dest,"Pilot.miz");
        string icon=Path.Combine(dest,Package.Data,"assets","unit-icons","test.png");
        Directory.CreateDirectory(Path.GetDirectoryName(icon));
        File.WriteAllText(icon,"custom");
        File.WriteAllText(pack,"custom pack");
        File.WriteAllText(mission,"mission");
        string exe=Path.Combine(dest,Package.Exe);
        string original=Package.Hash(exe);
        foreach (bool fail in new[]{true,false})
        {
            string staged=Path.Combine(folder,fail?"broken":"working");
            string data=Path.Combine(staged,Package.Data);
            Directory.CreateDirectory(data);
            foreach (string file in new[]{"release.json","TTI-Updater.exe"})
                File.Copy(Path.Combine(dest,Package.Data,file),Path.Combine(data,file));
            File.WriteAllText(Path.Combine(staged,"README.pdf"),"guide");
            if (!fail) File.WriteAllText(Path.Combine(staged,Package.Exe),"repaired");
            string backup=null;
            try { backup=Package.Commit(staged,dest,true); }
            catch (IOException) { if (!fail) throw; }
            if (fail && (backup!=null || Package.Hash(exe)!=original)) throw new Exception("Rollback failed");
            if (!fail && (File.ReadAllText(exe)!="repaired" || Package.Hash(Path.Combine(backup,Package.Exe))!=original))
                throw new Exception("Backup or install failed");
            if (File.ReadAllText(pack)!="custom pack" || File.ReadAllText(icon)!="custom" ||
                File.ReadAllText(mission)!="mission" || File.ReadAllText(Path.Combine(desktop,"leave.txt"))!="safe")
                throw new Exception("Personal files changed");
        }
        Console.WriteLine("Desktop isolation, empty folders, unrelated files, backup, custom files and rollback passed.");
    }

    [STAThread]
    static void Main(string[] args)
    {
        string folder = Path.Combine(Path.GetTempPath(), "TTI setup test " + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        try
        {
            MissionTools(folder);
            string app = Path.Combine(folder,"app");
            if (args[0] == "live")
            {
                var latest = Package.Latest(CancellationToken.None);
                if (args.Length > 1 && latest.tag_name != args[1]) throw new Exception("Unexpected release");
                Package.Install(latest, app, delegate(int n,string s){}, CancellationToken.None);
                CheckLauncher(folder,app,latest.tag_name.TrimStart('v','V'));
                Console.WriteLine("Verified public download and fresh install of " + latest.tag_name);
                if (args.Length > 2 && Package.Hash(Path.Combine(app,Package.Exe)) != args[2])
                    throw new Exception("Installed application hash differs");
                TestExistingFolders(folder,app);
                return;
            }
            string zip = args[0];
            string tag = args[1];
            string name = "TTI-Mission-Configurator-" + tag + "-Windows.zip";
            var a = new Package.Asset {name=name, state="uploaded", digest="sha256:"+Package.Hash(zip),
                size=new FileInfo(zip).Length,browser_download_url=Package.Releases+"/download/"+tag+"/"+name};
            var r = new Package.Release {draft=false, prerelease=false,tag_name=tag,
                published_at="2026-12-21", assets=new[]{a}};
            var json = new JavaScriptSerializer();
            r = json.Deserialize<Package.Release>(json.Serialize(r));
            a = r.assets[0];
            Package.Unpack(zip,app,r,CancellationToken.None);
            foreach (string manual in new[]{"Quick Start Guide.pdf","TTI-SP-Mission-Features-Guide.pdf","Setup and Configuration Guide.pdf"})
                if (!File.Exists(Path.Combine(app,"Documentation",manual))) throw new Exception("Missing "+manual);
            CheckLauncher(folder,app,args[1].TrimStart('v','V'));
            TestExistingFolders(folder,app);
            r.draft=true; Reject(()=>Package.Select(r)); r.draft=false;
            r.prerelease=true; Reject(()=>Package.Select(r)); r.prerelease=false;
            r.assets=new[]{a,a}; Reject(()=>Package.Select(r)); r.assets=new[]{a};
            a.digest="sha256:"+new string('0',64);
            Reject(()=>Package.Unpack(zip,Path.Combine(folder,"bad"),r,CancellationToken.None));
            a.browser_download_url="https://example.com/" + name;
            Reject(()=>Package.Select(r));
            foreach (string n in new[]{"../test","C:/test","app.exe",Package.Data+"/../out",
                         Package.Data+"/aux.txt",Package.Data+"/a:b",Package.Data+"/NUL",Package.Data+"/bad. "})
                Reject(()=>Package.CheckName(n));
            Console.WriteLine("Setup ZIP, version, release, hash, URL and path checks passed.");
        }
        finally { Directory.Delete(folder,true); }
    }
}
