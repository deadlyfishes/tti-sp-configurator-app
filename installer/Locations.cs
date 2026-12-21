using System;
using System.IO;
using System.Web.Script.Serialization;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Diagnostics;
using System.Security.Principal;

internal static class Locations
{
    const string Key = @"Software\Through The Inferno\Mission Configurator";
    internal static readonly string Default = Under(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles));
    internal static readonly string Personal = Under(Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs"));

    internal static string Under(string parent)
    {
        string folder = Path.GetFullPath(parent).TrimEnd('\\');
        if (String.Equals(Path.GetFileName(folder), Package.Title, StringComparison.OrdinalIgnoreCase)) return folder;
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
            if (!String.IsNullOrEmpty(VersionAt(candidate))) return candidate;
        return Default;
    }

    internal static void Remember(string root)
    {
        using (var key = Registry.CurrentUser.CreateSubKey(Key)) key.SetValue("Folder", root);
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
