using System;
using System.IO;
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
            foreach (System.Windows.Forms.Control c in form.Controls)
                if (c is System.Windows.Forms.CheckBox && ((System.Windows.Forms.CheckBox)c).Checked) options++;
            if (options!=2) throw new Exception("Expected two independent shortcut options");
        }
        Console.WriteLine("Program Files default, launcher detection and all four shortcut combinations passed.");
    }

    [STAThread]
    static void Main(string[] args)
    {
        string folder = Path.Combine(Path.GetTempPath(), "TTI setup test " + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        try
        {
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
            CheckLauncher(folder,app,args[1].TrimStart('v','V'));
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
