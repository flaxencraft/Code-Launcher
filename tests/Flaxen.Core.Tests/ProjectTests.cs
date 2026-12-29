using System.Diagnostics;
using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;
using Flaxen.Core.ViewModels;

static class ProjectTests
{
    static readonly OsKind Os = OperatingSystem.IsWindows() ? OsKind.Windows : OperatingSystem.IsMacOS() ? OsKind.MacOS : OsKind.Linux;

    sealed class Runner : IProcessRunner
    {
        public List<ProcessStartInfo> Started { get; } = [];
        public Exception? Failure;
        public void Start(ProcessStartInfo info) { if (Failure is not null) throw Failure; Started.Add(info); }
    }

    sealed class Picker : IPathPicker
    {
        public string? Folder, File;
        public Task<string?> PickFolderAsync(string title) => Task.FromResult(Folder);
        public Task<string?> PickFileAsync(string title) => Task.FromResult(File);
    }

    // Everything lives under the test's temporary root; "home" is a folder inside it.
    sealed class Fixture
    {
        public readonly string Root, Home, Work;
        public readonly AppSettings Settings = new();
        public readonly SettingsStore Store;
        public readonly ProjectLibrary Library;
        public readonly IAppLog Log;

        public Fixture(AppPaths paths, SettingsStore store)
        {
            Root = Path.GetDirectoryName(paths.ConfigDirectory)!;
            Home = Dir("home");
            Work = Dir("home", "work");
            Store = store;
            Log = new FileLog(paths.LogDirectory);
            Library = new(Settings, store, Log, Os, Home);
        }

        public string Dir(params string[] parts) => Directory.CreateDirectory(Path.Combine([Root, .. parts])).FullName;
        public ScanResult Scan() => Library.ScanAsync().GetAwaiter().GetResult();
        public string Names() => string.Join(",", Scan().Projects.Select(p => p.Name));
    }

    static void Equal<T>(T expected, T actual)
    {
        if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"expected {expected}, got {actual}");
    }

    public static void Run(Action<string, Action<AppPaths, SettingsStore>> test)
    {
        void With(string name, Action<Fixture> body) => test(name, (p, s) => body(new Fixture(p, s)));

        With("scan lists immediate child folders only", f =>
        {
            f.Dir("home", "work", "beta", "nested");
            f.Dir("home", "work", "Alpha");
            f.Dir("home", "work", ".hidden");
            File.WriteAllText(Path.Combine(f.Work, "file.txt"), "");
            if (OperatingSystem.IsWindows()) File.SetAttributes(Path.Combine(f.Work, ".hidden"), FileAttributes.Hidden | FileAttributes.Directory);
            f.Library.AddLocation(f.Work);
            Equal("Alpha,beta", f.Names());
        });

        With("overlapping and repeated entries give no duplicates", f =>
        {
            var one = f.Dir("home", "work", "group", "one");
            f.Library.AddLocation(f.Work);
            f.Library.AddLocation(Path.Combine(f.Work, "group"));
            Equal(false, f.Library.AddLocation(f.Work + Path.DirectorySeparatorChar).Ok);
            f.Settings.AddedProjects.Add(one + Path.DirectorySeparatorChar);
            Equal("group,one", f.Names());
            Equal(false, f.Library.AddProject(one).Ok);
        });

        With("missing location is reported and missing added project is marked", f =>
        {
            f.Settings.ProjectLocations.Add(Path.Combine(f.Root, "gone"));
            f.Settings.AddedProjects.Add(Path.Combine(f.Root, "lost"));
            var result = f.Scan();
            Equal(1, result.Errors.Count);
            Equal(true, result.Projects.Single().IsMissing);
        });

        With("invalid folders are refused", f =>
        {
            foreach (var bad in new[] { "", "relative/path", Path.Combine(f.Root, "absent") })
            {
                Equal(false, f.Library.AddLocation(bad).Ok);
                Equal(false, f.Library.AddProject(bad).Ok);
            }
            Equal(0, f.Settings.ProjectLocations.Count + f.Settings.AddedProjects.Count);
        });

        With("remove keeps files and survives rescans until restored or re-added", f =>
        {
            var app = f.Dir("home", "work", "app");
            var loose = f.Dir("home", "loose");
            f.Library.AddLocation(f.Work);
            f.Library.AddProject(loose);
            f.Library.RemoveProject(app);
            f.Library.RemoveProject(loose);
            Equal("", f.Names());
            Equal(true, Directory.Exists(app) && Directory.Exists(loose));
            Equal(1, f.Library.HiddenCount);
            Equal(true, f.Library.AddProject(app).Ok);
            f.Library.RemoveProject(app);
            f.Library.RestoreHidden();
            Equal("app", f.Names());
        });

        With("create makes an empty folder and lists it", f =>
        {
            var parent = f.Dir("home", "other");
            Equal(true, f.Library.CreateProject("My Addon", parent).Ok);
            Equal(0, Directory.GetFileSystemEntries(Path.Combine(parent, "My Addon")).Length);
            Equal("My Addon", f.Names());
            Equal(Strings.TargetExists, f.Library.CreateProject("My Addon", parent).Message);
            Equal(Strings.ParentInvalid, f.Library.CreateProject("x", Path.Combine(f.Root, "absent")).Message);
        });

        With("dot folders added or created inside a location are listed", f =>
        {
            f.Library.AddLocation(f.Work);
            var existing = f.Dir("home", "work", ".dotfiles");
            if (OperatingSystem.IsWindows()) File.SetAttributes(existing, FileAttributes.Hidden | FileAttributes.Directory);
            Equal(true, f.Library.AddProject(existing).Ok);
            Equal(".dotfiles", f.Names());
            Equal(true, f.Library.CreateProject("visible", f.Work).Ok);
            Equal(".dotfiles,visible", f.Names());
        });

        With("standard user folders cannot be deleted", f =>
        {
            var documents = f.Dir("home", "Documents");
            Equal(Strings.DeleteProtected, f.Library.DeleteBlocker(documents));
            Equal(null, f.Library.DeleteBlocker(f.Dir("home", "Documents", "app")));
        });

        With("project names are validated per OS", _ =>
        {
            foreach (var bad in new[] { "", "  ", ".", "..", "a/b", "a\\b", " a", "a ", "a\tb" })
                Equal(true, ProjectLibrary.ProjectNameError(bad, OsKind.Linux) is not null);
            foreach (var bad in new[] { "a:b", "a?", "end.", "CON", "nul.txt", "COM1" })
                Equal(true, ProjectLibrary.ProjectNameError(bad, OsKind.Windows) is not null);
            foreach (var good in new[] { "My Addon", ".config", "a&b", "COM10", "console" })
                Equal(null, ProjectLibrary.ProjectNameError(good, OsKind.Windows));
        });

        With("delete refuses the home folder, its parents and locations", f =>
        {
            var inner = f.Dir("home", "work", "outer", "loc");
            f.Library.AddLocation(inner);
            foreach (var path in new[] { f.Home, f.Root, Path.GetPathRoot(f.Root)!, inner, Path.Combine(f.Work, "outer") })
            {
                Equal(Strings.DeleteProtected, f.Library.DeleteBlocker(path));
                Equal(false, f.Library.DeleteProjectAsync(path).GetAwaiter().GetResult().Ok);
            }
            Equal(true, Directory.Exists(inner));
        });

        With("delete removes read-only files and does not follow links", f =>
        {
            var project = f.Dir("home", "work", "app");
            var outside = f.Dir("outside");
            var keep = Path.Combine(outside, "keep.txt");
            File.WriteAllText(keep, "x");
            var locked = Path.Combine(f.Dir("home", "work", "app", ".git"), "object");
            File.WriteAllText(locked, "x");
            File.SetAttributes(locked, FileAttributes.ReadOnly);
            // Creating links needs extra rights on Windows.
            if (!OperatingSystem.IsWindows()) Directory.CreateSymbolicLink(Path.Combine(project, "link"), outside);
            f.Library.AddProject(project);
            Equal(true, f.Library.DeleteProjectAsync(project).GetAwaiter().GetResult().Ok);
            Equal(false, Directory.Exists(project));
            Equal(true, File.Exists(keep));
            Equal(0, f.Settings.AddedProjects.Count);
        });

        With("project settings survive a restart", f =>
        {
            var loose = f.Dir("home", "loose");
            f.Dir("home", "work", "app");
            f.Library.AddLocation(f.Work);
            f.Library.AddProject(loose);
            f.Library.RemoveProject(Path.Combine(f.Work, "app"));
            f.Library.SetViewMode(ProjectViewMode.List);
            f.Settings.VsCodePath = loose;
            f.Store.TrySave(f.Settings);
            var loaded = f.Store.Load();
            Equal(f.Work, loaded.ProjectLocations.Single());
            Equal(loose, loaded.AddedProjects.Single());
            Equal(1, loaded.HiddenProjects.Count);
            Equal(ProjectViewMode.List, loaded.ProjectView);
            Equal(loose, loaded.VsCodePath);
        });

        With("Phase 2 and damaged project settings load safely", f =>
        {
            Directory.CreateDirectory(Path.GetDirectoryName(f.Store.FilePath)!);
            File.WriteAllText(f.Store.FilePath, """{"Theme":"Dark","LastPage":"Settings"}""");
            var old = f.Store.Load();
            Equal(PageKey.Settings, old.LastPage); Equal(0, old.ProjectLocations.Count); Equal(ProjectViewMode.Cards, old.ProjectView);
            File.WriteAllText(f.Store.FilePath, """{"ProjectLocations":null,"AddedProjects":[null,"","relative"],"VsCodePath":null,"ProjectView":7}""");
            var cleaned = f.Store.Load();
            Equal(0, cleaned.ProjectLocations.Count + cleaned.AddedProjects.Count);
            Equal("", cleaned.VsCodePath); Equal(ProjectViewMode.Cards, cleaned.ProjectView);
        });

        With("VS Code detection per OS", f =>
        {
            var files = new HashSet<string>();
            string Fake(params string[] parts) { var p = Path.Combine([f.Root, .. parts]); files.Add(p); return p; }
            VsCodeLocator Locator(OsKind os, params (string Key, string Value)[] env) =>
                new(os, k => env.FirstOrDefault(e => e.Key == k).Value, f.Home, files.Contains);

            var user = Fake("local", "Programs", "Microsoft VS Code", "Code.exe");
            Equal(user, Locator(OsKind.Windows, ("LOCALAPPDATA", Path.Combine(f.Root, "local"))).Detect());
            var portable = Fake("tools", "Code.exe");
            var script = Path.Combine(f.Root, "tools", "bin", "code.cmd");
            Equal(portable, Locator(OsKind.Windows).Usable(script)); // never run a .cmd
            Equal(null, Locator(OsKind.Windows).Usable(Path.Combine(f.Root, "none", "bin", "code.cmd")));

            var linux = Fake("bin", "code");
            Equal(linux, Locator(OsKind.Linux, ("PATH", "relative:" + Path.Combine(f.Root, "bin"))).Detect());
            Equal(null, Locator(OsKind.Linux).Detect());

            var bundle = Fake("home", "Applications", "Visual Studio Code.app", "Contents", "Resources", "app", "bin", "code");
            Equal(bundle, Locator(OsKind.MacOS).Usable(Path.Combine(f.Home, "Applications", "Visual Studio Code.app")));

            // A broken manual choice is reported rather than replaced by a detected install.
            Equal(null, Locator(OsKind.Linux, ("PATH", Path.Combine(f.Root, "bin"))).Resolve(Path.Combine(f.Root, "deleted")));
        });

        With("launch arguments keep paths whole", f =>
        {
            var folder = Path.Combine(f.Root, "My Projects", "a & b");
            var code = ExternalLauncher.CodeStartInfo("/x/code", folder);
            Equal(folder, code.ArgumentList.Single()); Equal(false, code.UseShellExecute); Equal("", code.Arguments);
            Equal(false, code.Environment.ContainsKey("ELECTRON_RUN_AS_NODE"));
            Equal(folder, ExternalLauncher.FolderStartInfo(OsKind.Linux, folder).ArgumentList.Single());
            Equal(folder + Path.DirectorySeparatorChar, ExternalLauncher.FolderStartInfo(OsKind.Windows, folder).FileName);
            Equal($"/select,\"{folder}\"", ExternalLauncher.RevealStartInfo(OsKind.Windows, folder).Arguments);
            Equal("-R|" + folder, string.Join("|", ExternalLauncher.RevealStartInfo(OsKind.MacOS, folder).ArgumentList));
            Equal(Path.GetDirectoryName(folder), ExternalLauncher.RevealStartInfo(OsKind.Linux, folder).ArgumentList.Single());
        });

        With("launch problems become messages", f =>
        {
            var runner = new Runner();
            var program = Path.Combine(f.Root, "code");
            var present = false;
            var launcher = new ExternalLauncher(new(OsKind.Linux, _ => null, f.Home, x => present && x == program), runner, f.Settings, f.Log, OsKind.Linux);
            string Open(string folder) => launcher.OpenInCodeAsync(folder).GetAwaiter().GetResult();
            Equal(Strings.CodeNotFound, Open(f.Work));
            f.Settings.VsCodePath = program;
            Equal(Strings.CodeConfiguredMissing, Open(f.Work));
            present = true;
            Equal("", Open(f.Work));
            Equal(program, runner.Started.Single().FileName);
            Equal(Strings.FolderNotFound, Open(Path.Combine(f.Root, "absent")));
            runner.Failure = new System.ComponentModel.Win32Exception("denied");
            Equal(string.Format(Strings.LaunchFailed, "denied"), Open(f.Work));
        });

        With("manual VS Code choice is validated and saved", f =>
        {
            var program = Path.Combine(f.Root, "code");
            var picker = new Picker { File = Path.Combine(f.Root, "wrong") };
            var page = new VsCodeViewModel(f.Settings, f.Store, new(OsKind.Linux, _ => null, f.Home, x => x == program), picker);
            page.BrowseAsync().GetAwaiter().GetResult();
            Equal(Strings.CodeInvalid, page.Status); Equal("", f.Settings.VsCodePath);
            picker.File = program;
            page.BrowseAsync().GetAwaiter().GetResult();
            Equal(program, f.Store.Load().VsCodePath);
            page.SaveAsync("").GetAwaiter().GetResult();
            Equal("", f.Store.Load().VsCodePath);
        });

        With("projects page: search, view mode, create, confirmed delete", f =>
        {
            f.Dir("home", "work", "alpha");
            var beta = f.Dir("home", "work", "beta");
            var dialog = new DialogViewModel();
            var picker = new Picker { Folder = f.Work };
            var launcher = new ExternalLauncher(new(Os, _ => null, f.Home, _ => false), new Runner(), f.Settings, f.Log, Os);
            ProjectsViewModel Page() => new(f.Library, launcher, picker, dialog, f.Log);
            var page = Page();
            page.RefreshAsync().GetAwaiter().GetResult();
            Equal(Strings.NoProjects, page.EmptyMessage);
            page.AddLocationAsync().GetAwaiter().GetResult();
            Equal(2, page.Items.Count);
            page.Search = "BET";
            Equal("beta", page.Items.Single().Name);
            page.Search = "zzz";
            Equal(Strings.NoMatches, page.EmptyMessage);
            page.Search = "";

            page.ShowListCommand.Execute(null);
            Equal(true, Page().IsListView);

            page.StartCreate();
            page.CreateAsync().GetAwaiter().GetResult();
            Equal(Strings.NameRequired, page.CreateError);
            page.NewName = "gamma";
            page.CreateAsync().GetAwaiter().GetResult();
            Equal(false, page.IsCreating);
            Equal(3, page.Items.Count);

            var item = page.Items.Single(i => i.Name == "beta");
            item.DeleteCommand.Execute(null);
            Equal(true, dialog.IsOpen);
            dialog.CancelCommand.Execute(null);
            Equal(true, Directory.Exists(beta));
            item.DeleteCommand.Execute(null);
            dialog.AcceptCommand.Execute(null);
            for (var i = 0; i < 200 && page.Items.Count != 2; i++) Thread.Sleep(10);
            Equal(false, Directory.Exists(beta));
            Equal(2, page.Items.Count);
        });
    }
}
