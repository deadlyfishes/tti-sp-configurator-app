// Built with the Windows .NET Framework compiler. No bundled runtime.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Collections.Generic;
using System.Web.Script.Serialization;

internal static class Package
{
    internal const string Title = "TTI Mission Configurator";
    internal const string Exe = "TTI-Mission-Configurator.exe";
    internal const string Data = "tti_configurator_data";
    const string Docs = "Documentation";
    static readonly string[] Manuals = {"Quick Start Guide.pdf", "TTI-SP-Mission-Features-Guide.pdf", "Setup and Configuration Guide.pdf"};
    internal const string Releases = "https://github.com/deadlyfishes/tti-sp-configurator-app/releases";
    const string Api = "https://api.github.com/repos/deadlyfishes/tti-sp-configurator-app/releases/latest";
    const long MaxFile = 512L * 1024 * 1024;
    static readonly string[] Hosts = { "github.com", "release-assets.githubusercontent.com",
        "objects.githubusercontent.com", "github-releases.githubusercontent.com" };

    public class Asset
    {
        public string name, state, browser_download_url, digest;
        public long size;
    }
    public class Release
    {
        public string tag_name, published_at;
        public bool? draft, prerelease;
        public Asset[] assets;
    }
    public class Stamp { public string version, default_pack; }

    internal static Asset Select(Release r)
    {
        if (r == null || r.draft != false || r.prerelease != false ||
            String.IsNullOrEmpty(r.published_at) || r.assets == null ||
            !Regex.IsMatch(r.tag_name ?? "", @"\A[vV]?\d{1,6}\.\d{1,6}(\.\d{1,6})?[a-zA-Z]?\z"))
            throw new InvalidDataException("No published Windows release is available.");
        string version = r.tag_name.TrimStart('v','V');
        Asset found = null;
        string portable = "TTI-Mission-Configurator-v" + version + "-Portable.zip";
        bool modern = Array.Exists(r.assets, a => a != null && a.name == portable);
        foreach (Asset a in r.assets)
        {
            if (a == null || a.state != "uploaded" || (modern ? a.name != portable : a.name != "TTI-Mission-Configurator-Windows.zip" &&
                a.name != "TTI-Mission-Configurator-v" + version + "-Windows.zip")) continue;
            if (found != null || a.size <= 0 || a.size > MaxFile ||
                a.browser_download_url != Releases + "/download/" + r.tag_name + "/" + a.name ||
                !Regex.IsMatch(a.digest ?? "", @"\Asha256:[a-f0-9]{64}\z"))
                throw new InvalidDataException("Could not verify the GitHub release details.");
            found = a;
        }
        if (found == null) throw new InvalidDataException("This release has no Windows ZIP. Try again later.");
        return found;
    }

    static void Fetch(string url, Stream output, long limit, Action<long> progress, CancellationToken stop)
    {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        Uri uri = new Uri(url);
        for (int redirect = 0; redirect < 6; redirect++)
        {
            stop.ThrowIfCancellationRequested();
            if (uri.Scheme != "https" || !uri.IsDefaultPort || uri.UserInfo.Length > 0 ||
                (url == Api ? uri.AbsoluteUri != Api : Array.IndexOf(Hosts, uri.Host) < 0))
                throw new InvalidDataException("Unexpected download address.");
            var request = (HttpWebRequest)WebRequest.Create(uri);
            request.UserAgent = "TTI-Mission-Configurator-Setup/1";
            request.Accept = url == Api ? "application/vnd.github+json" : "application/octet-stream";
            request.AllowAutoRedirect = false;
            request.Timeout = request.ReadWriteTimeout = 30000;
            using (stop.Register(request.Abort))
            using (var response = (HttpWebResponse)request.GetResponse())
            {
                int status = (int)response.StatusCode;
                if (status == 301 || status == 302 || status == 303 || status == 307 || status == 308)
                {
                    uri = new Uri(uri, response.Headers["Location"]);
                    continue;
                }
                if (status != 200 || response.ContentLength > limit)
                    throw new InvalidDataException("Unexpected response from GitHub.");
                using (var input = response.GetResponseStream())
                {
                    byte[] buffer = new byte[131072];
                    int n;
                    while ((n = input.Read(buffer, 0, buffer.Length)) > 0)
                    {
                        stop.ThrowIfCancellationRequested();
                        if (output.Length + n > limit) throw new InvalidDataException("Download exceeds expected size.");
                        output.Write(buffer, 0, n);
                        if (progress != null) progress(output.Length);
                    }
                }
                return;
            }
        }
        throw new InvalidDataException("Too many GitHub redirects.");
    }

    internal static Release Latest(CancellationToken stop)
    {
        using (var data = new MemoryStream())
        {
            Fetch(Api, data, 1048576, null, stop);
            var r = new JavaScriptSerializer().Deserialize<Release>(Encoding.UTF8.GetString(data.ToArray()));
            Select(r);
            return r;
        }
    }

    internal static string Hash(string path)
    {
        using (var sha = SHA256.Create())
        using (var stream = File.OpenRead(path))
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    internal static void CheckName(string name)
    {
        foreach (string part in name.Split('/'))
        {
            if (part.Length == 0 || part.EndsWith(".") || part.EndsWith(" ") ||
                part.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 || part.Contains("\\") ||
                Regex.IsMatch(part.Split('.')[0].TrimEnd(' ').ToUpperInvariant(),
                    @"\A(CON|NUL|PRN|AUX|CONIN\$|CONOUT\$|(?:LPT|COM)[1-9\u00B9\u00B2\u00B3])\z"))
                throw new InvalidDataException("Unsafe ZIP path.");
        }
        if (name == Docs || Array.Exists(Manuals, file => name == Docs + "/" + file)) return;
        if (name != Exe && name != "README.pdf" && name != Data && !name.StartsWith(Data + "/", StringComparison.Ordinal))
            throw new InvalidDataException("Unrecognized ZIP layout.");
    }

    internal static void Unpack(string zip, string folder, Release r, CancellationToken stop)
    {
        Asset asset = Select(r);
        if (new FileInfo(zip).Length != asset.size || "sha256:" + Hash(zip) != asset.digest)
            throw new InvalidDataException("The ZIP failed verification. Please retry.");
        using (var stream = File.OpenRead(zip))
        using (var z = new ZipArchive(stream, ZipArchiveMode.Read))
        {
            string prefix = z.GetEntry(Exe) != null ? "" : "TTI-Mission-Configurator/";
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            long left = 1024L * 1024 * 1024;
            var buffer = new byte[131072];
            if (z.Entries.Count > 12000) throw new InvalidDataException("Too many ZIP entries.");
            foreach (var item in z.Entries)
            {
                stop.ThrowIfCancellationRequested();
                string full = item.FullName;
                if (!full.StartsWith(prefix, StringComparison.Ordinal)) throw new InvalidDataException("Unexpected ZIP root.");
                if (prefix.Length > 0 && full == prefix) continue;
                string name = full.Substring(prefix.Length).TrimEnd('/');
                CheckName(name);
                if (!seen.Add(name) || item.Length > left) throw new InvalidDataException("Duplicate or oversized ZIP entry.");
                if (full.EndsWith("/")) continue;
                string file = Path.GetFullPath(Path.Combine(folder, name));
                if (!file.StartsWith(Path.GetFullPath(folder) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Invalid destination path.");
                Directory.CreateDirectory(Path.GetDirectoryName(file));
                using (var src = item.Open())
                using (var dst = new FileStream(file, FileMode.CreateNew, FileAccess.Write))
                {
                    int n;
                    while ((n = src.Read(buffer, 0, buffer.Length)) > 0)
                    {
                        stop.ThrowIfCancellationRequested();
                        left -= n;
                        if (left < 0) throw new InvalidDataException("ZIP is too large.");
                        dst.Write(buffer, 0, n);
                    }
                    if (dst.Length != item.Length) throw new InvalidDataException("Incomplete ZIP entry.");
                }
            }
        }
        string data = Path.Combine(folder, Data);
        var stamp = new JavaScriptSerializer().Deserialize<Stamp>(File.ReadAllText(Path.Combine(data,"release.json")));
        bool legacy = File.Exists(Path.Combine(folder,"README.pdf"));
        if (stamp.version != r.tag_name.TrimStart('v','V') || legacy == Directory.Exists(Path.Combine(folder,Docs)) ||
            (!legacy && !Array.TrueForAll(Manuals, file => File.Exists(Path.Combine(folder, Docs, file)))) ||
            stamp.default_pack != Hash(Path.Combine(data, "TTI-data.json")))
            throw new InvalidDataException("The package does not match the published version.");
        foreach (string path in new[] {Path.Combine(folder, Exe), Path.Combine(data,"TTI-Updater.exe")})
            using (var file = File.OpenRead(path))
                if (file.ReadByte()!=77 || file.ReadByte()!=90) throw new InvalidDataException("Invalid Windows executable.");
    }

    static void PreserveSettings(string root, string staged)
    {
        string data = Path.Combine(root,Data), target = Path.Combine(staged,Data);
        var stamp = new JavaScriptSerializer().Deserialize<Stamp>(File.ReadAllText(Path.Combine(data,"release.json")));
        string pack=Path.Combine(data,"TTI-data.json");
        if (File.Exists(pack) && !Locations.Linked(pack) && Hash(pack)!=stamp.default_pack)
            File.Copy(pack,Path.Combine(target,"TTI-data.json"),true);
        string assets=Path.Combine(data,"assets"), icons=Path.Combine(assets,"unit-icons");
        if (!Directory.Exists(icons) || Locations.Linked(assets) || Locations.Linked(icons)) return;
        string dest=Path.Combine(target,"assets","unit-icons");
        Directory.CreateDirectory(dest);
        foreach (var file in Directory.EnumerateFiles(icons))
            if (!Locations.Linked(file) && Regex.IsMatch(Path.GetExtension(file),@"\A\.(png|svg|webp|jpe?g)\z",RegexOptions.IgnoreCase))
                File.Copy(file,Path.Combine(dest,Path.GetFileName(file)),true);
    }

    static void MovePart(string from,string to,string name)
    {
        string source=Path.Combine(from,name), destination=Path.Combine(to,name);
        if (name==Data || name==Docs) Directory.Move(source,destination);
        else File.Move(source,destination);
    }

    // Move only the files owned by setup. A rollback never deletes the destination folder.
    internal static string Commit(string staged,string destination,bool replace)
    {
        if (!replace && !Directory.Exists(destination))
        {
            Directory.Move(staged,destination);
            return null;
        }
        if (!Locations.AppFolder(destination) ||
            (replace ? !Locations.Repairable(destination) : !Locations.EmptyOrMissing(destination)))
            throw new IOException("The installation folder changed. Select it again.");
        string[] parts = {Data,Directory.Exists(Path.Combine(staged,Docs)) ? Docs : "README.pdf",Exe};
        string[] previous = {Exe,File.Exists(Path.Combine(destination,Docs,Manuals[0])) ? Docs : "README.pdf",Data};
        string docs = Path.Combine(destination,Docs);
        if (Directory.Exists(docs) && (Locations.Linked(docs) || previous[1]!=Docs ||
            Array.Exists(Directory.GetFileSystemEntries(docs), p => Locations.Linked(p) || !File.Exists(p) ||
                Array.IndexOf(Manuals,Path.GetFileName(p)) < 0)))
            throw new IOException("Move personal files out of Documentation before reinstalling.");
        var moved = new Stack<string>();
        var placed = new Stack<string>();
        string backup=null;
        if (replace)
        {
            foreach (string name in previous)
            {
                string path=Path.Combine(destination,name);
                if ((File.Exists(path)||Directory.Exists(path)) && Locations.Linked(path))
                    throw new IOException("Setup cannot replace linked files.");
            }
            PreserveSettings(destination,staged);
            backup=Path.Combine(destination,"TTI Backup "+DateTime.Now.ToString("yyyy-MM-dd HHmmss")+"-"+Guid.NewGuid().ToString("N").Substring(0,6));
            Directory.CreateDirectory(backup);
        }
        try
        {
            if (replace)
            {
                foreach (string name in previous)
                {
                    string path=Path.Combine(destination,name);
                    if (!File.Exists(path) && !Directory.Exists(path)) continue;
                    MovePart(destination,backup,name);
                    moved.Push(name);
                }
            }
            foreach (string name in parts)
            {
                MovePart(staged,destination,name);
                placed.Push(name);
            }
            if (String.IsNullOrEmpty(Locations.VersionAt(destination)))
                throw new IOException("Could not verify installation.");
            return backup;
        }
        catch (Exception error)
        {
            try
            {
                while (placed.Count!=0) MovePart(destination,staged,placed.Pop());
                while (moved.Count!=0) MovePart(backup,destination,moved.Pop());
            }
            catch (IOException)
            {
                throw new IOException("Close the configurator and check the backup folder before retrying. " + backup);
            }
            if (backup!=null) try { Directory.Delete(backup,false); } catch (IOException) { }
            throw new IOException("Could not finish. Close any running copies and retry. "+error.Message,error);
        }
    }

    internal static string Install(Release release, string destination, Action<int,string> report, CancellationToken stop, bool replace=false)
    {
        Asset asset = Select(release);
        if (replace ? !Locations.Repairable(destination) : !Locations.EmptyOrMissing(destination))
            throw new IOException("The installation folder changed. Select it again.");
        string parent = Path.GetDirectoryName(destination);
        string temp = Path.Combine(parent, ".tti-setup-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(temp);
        try
        {
            string zip = Path.Combine(temp, "download.zip");
            string staged = Path.Combine(temp, "app");
            using (var output = new FileStream(zip, FileMode.CreateNew, FileAccess.Write))
                Fetch(asset.browser_download_url, output, asset.size, delegate(long n) {
                    report((int)(90 * n / asset.size), String.Format("Downloading {0:F1} of {1:F1} MB", n/1e6, asset.size/1e6));
                }, stop);
            report(92, "Checking the download and extracting files...");
            Unpack(zip, staged, release, stop);
            stop.ThrowIfCancellationRequested();
            return Commit(staged,destination,replace);
        }
        finally
        {
            try { Directory.Delete(temp, true); } catch (IOException) {} catch (UnauthorizedAccessException) {}
        }
    }
}
