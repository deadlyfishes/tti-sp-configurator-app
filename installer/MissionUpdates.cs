using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

// Read only small text entries. Never extract or run any mission code.
internal static class MissionUpdates
{
    internal const string Changelog = "https://throughtheinferno.com/tti-sp-changelog/";
    internal const string Downloads = "https://throughtheinferno.com/single-player-missions/";
    const string VersionPattern = @"[0-9]{1,6}\.[0-9]{1,6}(?:\.[0-9]{1,6})?[a-zA-Z]?";
    const string Prefix = "l10n/DEFAULT/";
    static readonly TimeSpan Limit = TimeSpan.FromMilliseconds(400);

    internal class Mission
    {
        public string Path, Version, Note;
        public string Status(string latest)
        {
            if (Note != null) return Note;
            if (latest == null) return "Website unavailable";
            int diff = Key(Version).CompareTo(Key(latest));
            return diff < 0 ? "Update available" : diff == 0 ? "Up to date" : "Newer than website";
        }
    }

    static Version Key(string value)
    {
        string v = value.ToLowerInvariant();
        int suffix = v[v.Length-1] >= 'a' ? v[v.Length-1]-'a'+1 : 0;
        string[] parts = (suffix==0 ? v : v.Substring(0,v.Length-1)).Split('.');
        return new Version(int.Parse(parts[0]),int.Parse(parts[1]),parts.Length==3 ? int.Parse(parts[2]) : 0,suffix);
    }

    internal static string Published(string html)
    {
        // Only a release heading counts. Never infer a version from download links,
        // a Configurator tag, a date or a historical note in the body text.
        string text = Regex.Replace(html,@"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1\s*>","",
            RegexOptions.IgnoreCase|RegexOptions.Singleline,Limit);
        foreach (Match h in Regex.Matches(text,@"<h[1-4]\b[^>]*>(.*?)</h[1-4]\s*>",
                                        RegexOptions.IgnoreCase|RegexOptions.Singleline,Limit))
        {
            string title = WebUtility.HtmlDecode(Regex.Replace(h.Groups[1].Value,@"<[^>]+>","")).Trim();
            if (!Regex.IsMatch(title,@"^TTI\s+SP\b",RegexOptions.IgnoreCase)) continue;
            var m = Regex.Match(title,@"^TTI\s+SP\s+v("+VersionPattern+@")(?=$|[\s|:–—-])",RegexOptions.IgnoreCase);
            if (!m.Success || Regex.IsMatch(title,@"\b(test|beta|preview|draft|unreleased|rc\d*)\b",RegexOptions.IgnoreCase))
                return null;
            return m.Groups[1].Value;
        }
        return null;
    }

    static string ReadText(Stream stream, int limit, CancellationToken stop)
    {
        using (var data = new MemoryStream())
        {
            byte[] buffer = new byte[16384];
            int n;
            while ((n=stream.Read(buffer,0,buffer.Length))>0)
            {
                stop.ThrowIfCancellationRequested();
                if (data.Length+n>limit) throw new InvalidDataException("Release text too large.");
                data.Write(buffer,0,n);
            }
            return Encoding.UTF8.GetString(data.ToArray()).TrimStart('\uFEFF');
        }
    }

    internal static string Latest(CancellationToken stop)
    {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        var request = (HttpWebRequest)WebRequest.Create(Changelog);
        request.UserAgent = "TTI-Mission-Configurator-Launcher/1";
        request.AllowAutoRedirect = false;
        request.Timeout = request.ReadWriteTimeout = 10000;
        request.AutomaticDecompression = DecompressionMethods.GZip | DecompressionMethods.Deflate;
        using (stop.Register(request.Abort))
        using (var response=(HttpWebResponse)request.GetResponse())
        using (var stream=response.GetResponseStream())
            return response.StatusCode==HttpStatusCode.OK ? Published(ReadText(stream,2097152,stop)) : null;
    }

    static string Field(string lua, string name, string pattern)
    {
        string key = @"^[ \t]*"+name+@"[ \t]*=[ \t]*";
        var assignments = Regex.Matches(lua,key,RegexOptions.Multiline,Limit);
        if (assignments.Count != 1) return null;
        var m = Regex.Match(lua,key+"("+pattern+@")[ \t]*;?[ \t]*\r?$",RegexOptions.Multiline,Limit);
        return m.Success ? m.Groups[1].Value.Trim('"','\'') : null;
    }

    internal static Mission Inspect(string path,CancellationToken stop)
    {
        var item = new Mission {Path=path};
        using (var file = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))
        using (var zip = new ZipArchive(file,ZipArchiveMode.Read))
        {
            var settings = zip.GetEntry(Prefix+"Mission Settings.lua");
            bool known = zip.GetEntry(Prefix+"TTI_DatabaseSpawning_Blue_Air_SP.lua") != null;
            if (settings!=null)
            {
                if (settings.Length > 1048576) throw new InvalidDataException();
                string lua;
                using (var input = settings.Open()) lua=ReadText(input,1048576,stop);
                lua=Regex.Replace(lua,@"\[(=*)\[.*?\]\1\]","",RegexOptions.Singleline,Limit);
                lua=Regex.Replace(lua,@"--[^\r\n]*","",RegexOptions.None,Limit);
                if (lua.Contains("tti_mission_version") || lua.Contains("tti_mission_status"))
                {
                    string version = Field(lua,"tti_mission_version","\"[vV]?"+VersionPattern+"\"|'[vV]?"+VersionPattern+"'");
                    string status = Field(lua,"tti_mission_status","\"(?:TEST|RELEASE)\"|'(?:TEST|RELEASE)'");
                    item.Version = version==null ? null : version.TrimStart('v','V');
                    if (version==null || status==null) item.Note="Unverified label";
                    else if (status=="TEST")
                    {
                        string revision = Field(lua,"tti_mission_revision","[0-9]{1,8}");
                        item.Note = "Test build"+(revision==null ? "" : " "+revision);
                    }
                    return item;
                }
            }
            if (!known) return null;
            // Old SP missions predate the declaration. Filename hints must never
            // be compared as verified installed versions, especially for exports.
            var hint = Regex.Match(Path.GetFileNameWithoutExtension(path),@"\bv("+VersionPattern+@")(?=$|[\s_-])",RegexOptions.IgnoreCase);
            item.Version = hint.Success ? hint.Groups[1].Value : null;
            item.Note = hint.Success ? "Filename only" : "No version label";
            return item;
        }
    }

    [DllImport("shell32.dll")]
    static extern int SHGetKnownFolderPath(ref Guid id, uint flags, IntPtr token, out IntPtr folder);

    internal static string[] Defaults()
    {
        Guid id = new Guid("4C5C32FF-BB9D-43b0-B5B4-2D72E54EAAA4");
        IntPtr ptr;
        string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Saved Games");
        if (SHGetKnownFolderPath(ref id,0,IntPtr.Zero,out ptr)==0)
        {
            try { root=Marshal.PtrToStringUni(ptr); }
            finally { Marshal.FreeCoTaskMem(ptr); }
        }
        return new[]{Path.Combine(root,"DCS","Missions"),Path.Combine(root,"DCS.openbeta","Missions")};
    }

    internal class Report
    {
        internal readonly List<Mission> Items = new List<Mission>();
        internal int Skipped, Folders;
        internal string Newest;
    }

    internal static Report Scan(string[] roots, CancellationToken stop)
    {
        var result = new Report();
        var todo = new Stack<string>();
        foreach (string folder in roots)
            if (Directory.Exists(folder)) { todo.Push(folder); result.Folders++; }
        while (todo.Count>0)
        {
            stop.ThrowIfCancellationRequested();
            string folder = todo.Pop();
            try
            {
                foreach (string child in Directory.EnumerateDirectories(folder))
                    if (!Locations.Linked(child)) todo.Push(child);
                foreach (string path in Directory.EnumerateFiles(folder,"*.miz"))
                {
                    stop.ThrowIfCancellationRequested();
                    if (!String.Equals(Path.GetExtension(path),".miz",StringComparison.OrdinalIgnoreCase)) continue;
                    try
                    {
                        if (Locations.Linked(path)) continue;
                        Mission mission = Inspect(path,stop);
                        if (mission==null) continue;
                        result.Items.Add(mission);
                        if (mission.Note==null && (result.Newest==null || Key(mission.Version)>Key(result.Newest)))
                            result.Newest=mission.Version;
                    }
                    catch (OperationCanceledException) { throw; }
                    catch (Exception) { result.Skipped++; }
                }
            }
            catch (UnauthorizedAccessException) { result.Skipped++; }
            catch (IOException) { result.Skipped++; }
        }
        result.Items.Sort((a,b)=>String.Compare(Path.GetFileName(a.Path),Path.GetFileName(b.Path),StringComparison.OrdinalIgnoreCase));
        return result;
    }
}
