using System;
using System.IO;
using System.Web.Script.Serialization;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Security.Principal;

internal static class Locations
{
    const string Key = @"Software\Through The Inferno\Mission Configurator";
    internal static readonly string Default = Under(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles));
    internal static readonly string Personal = Under(Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs"));

    internal static bool AppFolder(string path)
    {
        return Regex.IsMatch(Path.GetFileName(path), @"\A" + Regex.Escape(Package.Title) +
            @"( \([0-9]+\))?\z",RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    }

    internal static bool Linked(string path)
    {
        return (File.GetAttributes(path) & FileAttributes.ReparsePoint)!=0;
    }

    internal static bool EmptyOrMissing(string path)
    {
        if (File.Exists(path)) return false;
        if (!Directory.Exists(path)) return true;
        try
        {
            if (Linked(path)) return false;
            using (var files = Directory.EnumerateFileSystemEntries(path).GetEnumerator())
                return !files.MoveNext();
        }
        catch (UnauthorizedAccessException) { return false; }
        catch (IOException) { return false; }
    }

    internal static string Available(string requested)
    {
        if (EmptyOrMissing(requested) || Repairable(requested)) return requested;
        string parent = Path.GetDirectoryName(requested);
        for (int i=2;i<=1000;i++)
        {
            string alternate = Path.Combine(parent, Package.Title+" ("+i+")");
            if (EmptyOrMissing(alternate) || Repairable(alternate)) return alternate;
        }
        throw new IOException("No free app folder. Choose another parent folder.");
    }

    // A matching folder name alone is never approval to replace files.
    internal static bool Repairable(string root)
    {
        try
        {
            if (!AppFolder(root) || !Directory.Exists(root) || Linked(root)) return false;
            string data=Path.Combine(root,Package.Data);
            string file=Path.Combine(data,"release.json");
            if (!File.Exists(file) || Linked(data) || Linked(file) || new FileInfo(file).Length > 1048576)
                return false;
            var stamp = new JavaScriptSerializer().Deserialize<Package.Stamp>(File.ReadAllText(file));
            if (stamp==null || !Regex.IsMatch(stamp.version ?? "", @"\A\d+\.\d+(\.\d+)?[a-zA-Z]?\z") ||
                !Regex.IsMatch(stamp.default_pack ?? "", @"\A[a-f0-9]{64}\z")) return false;
            return File.Exists(Path.Combine(root,Package.Exe)) || File.Exists(Path.Combine(data,"TTI-Updater.exe"));
        }
        catch (Exception) { return false; }
    }

    internal static string Under(string parent)
    {
        string folder = Path.GetFullPath(parent).TrimEnd('\\');
        if (AppFolder(folder)) return folder;
        return Path.Combine(Path.GetFullPath(parent), Package.Title);
    }

    internal static bool Elevated()
    {
        using (var id = WindowsIdentity.GetCurrent())
            return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
    }

    internal static string VersionAt(string root)
    {
        try
        {
            if (String.IsNullOrEmpty(root) || !Path.IsPathRooted(root) ||
                !File.Exists(Path.Combine(root,Package.Exe)) ||
                !File.Exists(Path.Combine(root,Package.Data,"TTI-Updater.exe"))) return null;
            string file = Path.Combine(root,Package.Data,"release.json");
            if (!File.Exists(file) || new FileInfo(file).Length > 1048576) return null;
            var stamp = new JavaScriptSerializer().Deserialize<Package.Stamp>(File.ReadAllText(file));
            return stamp == null ? null : stamp.version;
        }
        catch (Exception) { return null; }
    }

    internal static string Find()
    {
        string saved = null;
        try { using (var k = Registry.CurrentUser.OpenSubKey(Key)) if (k != null) saved = k.GetValue("Folder") as string; }
        catch (Exception) { }
        foreach (string candidate in new[]{saved,Default,Personal})
            if (!String.IsNullOrEmpty(candidate) && Repairable(candidate)) return candidate;
        return Default;
    }

    internal static void Remember(string root)
    {
        using (var key = Registry.CurrentUser.CreateSubKey(Key)) key.SetValue("Folder", root);
    }

    internal static string Preference(string name)
    {
        try
        {
            using (var k = Registry.CurrentUser.OpenSubKey(Key))
                return k == null ? null : k.GetValue(name) as string;
        }
        catch (Exception) { return null; }
    }

    internal static void SavePreference(string name, string value)
    {
        using (var k = Registry.CurrentUser.CreateSubKey(Key)) k.SetValue(name,value);
    }

    internal static string DcsExe(string folder)
    {
        if (String.IsNullOrEmpty(folder) || !Regex.IsMatch(folder, @"^[A-Za-z]:\\") ||
            folder.IndexOf('"') >= 0 || !Directory.Exists(folder)) return null;
        foreach (string dir in new[]{ "bin", "bin-mt", "" })
        {
            string file = Path.Combine(folder,dir,"DCS.exe");
            if (File.Exists(file)) return file;
        }
        return null;
    }

    internal static System.Diagnostics.ProcessStartInfo DcsStart(string folder)
    {
        string file = DcsExe(folder);
        if (file == null) throw new FileNotFoundException("Choose the DCS World installation folder that contains bin\\DCS.exe.");
        return new System.Diagnostics.ProcessStartInfo(file) {
            WorkingDirectory=Path.GetDirectoryName(file), UseShellExecute=false
        };
    }

    internal static void Shortcut(string folder, string root)
    {
        if (String.IsNullOrEmpty(folder)) throw new IOException("Windows shortcut folder is unavailable.");
        Directory.CreateDirectory(folder);
        string link = Path.Combine(folder,Package.Title+".lnk");
        string target = Path.Combine(root,Package.Exe);
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut = shell.CreateShortcut(link);
        if (File.Exists(link))
        {
            if (String.Equals((string)shortcut.TargetPath,target,StringComparison.OrdinalIgnoreCase)) return;
            throw new IOException("There is already a shortcut to another copy.");
        }
        shortcut.TargetPath = target;
        shortcut.WorkingDirectory = root;
        shortcut.Description = Package.Title;
        shortcut.Save();
        if (!File.Exists(link)) throw new IOException("Shortcut creation failed.");
    }

    internal static string Links(string root, bool desktop, bool menu, string desktopDir, string programsDir)
    {
        var failures = new List<string>();
        if (desktop)
            try { Shortcut(desktopDir,root); } catch (Exception) { failures.Add("Desktop"); }
        if (menu)
            try { Shortcut(programsDir,root); } catch (Exception) { failures.Add("Start menu"); }
        return String.Join(" and ",failures);
    }
}
