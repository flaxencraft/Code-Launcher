using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;
using Flaxen.Core.ViewModels;

var failed = 0;
var total = 0;

void Test(string name, Action<AppPaths, SettingsStore> body)
{
    total++;
    var root = Directory.CreateTempSubdirectory("flaxen-test-").FullName;
    var paths = new AppPaths(Path.Combine(root, "config"), Path.Combine(root, "data"), Path.Combine(root, "logs"));
    try { body(paths, new SettingsStore(paths, new FileLog(paths.LogDirectory))); Console.WriteLine($"PASS {name}"); }
    catch (Exception e) { failed++; Console.WriteLine($"FAIL {name}: {e.Message}"); }
    finally { Directory.Delete(root, true); }
}
void Equal<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"expected {expected}, got {actual}");
}
MainViewModel Shell(AppSettings s, SettingsStore store, AppPaths p) => new([new SettingsViewModel(s, store, p), new HomeViewModel()], s);

Test("missing file gives defaults", (_, store) => Equal("System", store.Load().Theme));
Test("settings survive a new store instance", (p, store) =>
{
    Equal(true, store.TrySave(new() { Theme = "Dark", LastPage = PageKey.Settings, WindowWidth = 800 }));
    var loaded = new SettingsStore(p, new FileLog(p.LogDirectory)).Load();
    Equal("Dark", loaded.Theme); Equal(PageKey.Settings, loaded.LastPage); Equal(800d, loaded.WindowWidth);
});
Test("damaged file is backed up and logged", (p, store) =>
{
    Directory.CreateDirectory(p.ConfigDirectory);
    File.WriteAllText(store.FilePath, "{ nope");
    Equal("System", store.Load().Theme);
    Equal("{ nope", File.ReadAllText(store.FilePath + ".bad"));
    Equal(1, Directory.GetFiles(p.LogDirectory).Length);
});
Test("non-finite window size is replaced and can be saved", (p, store) =>
{
    Directory.CreateDirectory(p.ConfigDirectory);
    File.WriteAllText(store.FilePath, """{"Theme":"Dark","WindowWidth":1e999,"WindowHeight":-1e999}""");
    var loaded = store.Load();
    Equal("Dark", loaded.Theme); Equal(960d, loaded.WindowWidth); Equal(640d, loaded.WindowHeight);
    Equal(true, store.TrySave(loaded));
});
Test("unwritable location reports failure", (p, store) =>
{
    File.WriteAllText(p.ConfigDirectory, "a file, not a directory");
    Equal(false, store.TrySave(new()));
});
Test("navigation between Home and Settings", (p, store) =>
{
    var settings = new AppSettings();
    var shell = Shell(settings, store, p);
    Equal(PageKey.Home, shell.Current.Key);
    shell.Navigate(PageKey.Settings); Equal(PageKey.Settings, settings.LastPage);
    shell.Current = null!; Equal(PageKey.Settings, shell.Current.Key);
    shell.Navigate(PageKey.Home); Equal(PageKey.Home, shell.Current.Key);
});
Test("last page reopens only when enabled", (p, store) =>
{
    Equal(PageKey.Settings, Shell(new() { LastPage = PageKey.Settings, ReopenLastPage = true }, store, p).Current.Key);
    Equal(PageKey.Home, Shell(new() { LastPage = PageKey.Settings }, store, p).Current.Key);
});
Test("sidebar compacts on narrow windows", (p, store) =>
{
    var shell = Shell(new(), store, p);
    shell.SetWidth(600); Equal(true, shell.IsCompact);
    shell.SetWidth(900); Equal(false, shell.IsCompact);
});
Test("save command persists choices", (p, store) =>
{
    var page = new SettingsViewModel(new(), store, p) { Theme = "Light", ReopenLastPage = true };
    page.SaveCommand.Execute(null);
    Equal(Strings.Saved, page.Status);
    Equal("Light", store.Load().Theme); Equal(true, store.Load().ReopenLastPage);
});
Test("directories for each OS", (_, _) =>
{
    var home = Path.GetFullPath("/home/u");
    string? None(string _) => null;
    Equal(Path.Combine(home, ".config", "flaxen-launcher-dotnet"), AppPaths.Resolve(OsKind.Linux, None, home).ConfigDirectory);
    Equal(Path.Combine(home, ".config", "flaxen-launcher-dotnet"), AppPaths.Resolve(OsKind.Linux, _ => "relative", home).ConfigDirectory);
    Equal(Path.Combine(home, "Library", "Application Support", "FlaxenLauncher.NET"), AppPaths.Resolve(OsKind.MacOS, None, home).ConfigDirectory);
    Equal(Path.Combine(home, "AppData", "Roaming", "FlaxenLauncher.NET"), AppPaths.Resolve(OsKind.Windows, None, home).ConfigDirectory);
});

ProjectTests.Run(Test);
TerminalTests.Run(Test);

Console.WriteLine($"{total - failed}/{total} passed");
return failed == 0 ? 0 : 1;
