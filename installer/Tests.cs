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
