using Flaxen.Core.Configuration;
using Flaxen.Core.Localization;
using Flaxen.Core.Models;
using Flaxen.Core.Services;
using Flaxen.Core.Terminal;
using Flaxen.Core.ViewModels;

static class TerminalTests
{
    sealed class FakeProcess : ITerminalProcess
    {
        static int _next;
        public int Id { get; } = ++_next;
        public bool HasExited { get; private set; }
        public int? ExitCode { get; private set; }
        public int Interrupts, Terminations, Disposals;
        public event EventHandler? Exited;
        public void Exit(int code) { HasExited = true; ExitCode = code; Exited?.Invoke(this, EventArgs.Empty); }
        public void Interrupt() => Interrupts++;
        public Task TerminateAsync() { Terminations++; Exit(137); return Task.CompletedTask; }
        public void Dispose() => Disposals++;
    }

    sealed class FakeFactory : ITerminalProcessFactory
    {
        public readonly List<(ShellInfo Shell, string Folder, FakeProcess Process)> Started = [];
        public Exception? Failure;
        public bool ExitImmediately;
        public TaskCompletionSource? Gate; // holds a start open
        public async Task<ITerminalProcess> StartAsync(ShellInfo shell, string folder)
        {
            if (Gate is not null) await Gate.Task;
            if (Failure is not null) throw Failure;
            var process = new FakeProcess();
            if (ExitImmediately) process.Exit(3);
            Started.Add((shell, folder, process));
            return process;
        }
    }

    sealed class Picker : IPathPicker
    {
        public string? Folder;
        public Task<string?> PickFolderAsync(string title) => Task.FromResult(Folder);
        public Task<string?> PickFileAsync(string title) => Task.FromResult<string?>(null);
    }

    sealed class Fixture(AppPaths paths, SettingsStore store)
    {
        public readonly FakeFactory Factory = new();
        public readonly AppSettings Settings = new();
        public readonly IAppLog Log = new FileLog(paths.LogDirectory);
        public readonly ShellInfo Shell = new("sh", "/bin/sh", []);
        public readonly string Folder = Directory.CreateDirectory(Path.Combine(Path.GetDirectoryName(paths.ConfigDirectory)!, "my project")).FullName;
        public SettingsStore Store => store;
        public TerminalManager Manager() => new(Factory, a => a(), Log);
    }

    static void Equal<T>(T expected, T actual)
    {
        if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"expected {expected}, got {actual}");
    }

    static void Wait(Task task)
    {
        if (!task.Wait(TimeSpan.FromSeconds(5))) throw new Exception("timed out");
    }

    public static void Run(Action<string, Action<AppPaths, SettingsStore>> test)
    {
        void With(string name, Action<Fixture> body) => test(name, (p, s) => body(new Fixture(p, s)));

        With("sessions have their own identity, folder and process", f =>
        {
            var manager = f.Manager();
            var one = manager.Create(f.Shell, f.Folder);
            var two = manager.Create(f.Shell, f.Folder);
            Wait(one.StartAsync()); Wait(two.StartAsync());
            Equal("sh - my project", one.Name);
            Equal("sh - my project (2)", two.Name);
            Equal(false, one.Id == two.Id);
            Equal(false, one.Process!.Id == two.Process!.Id);
            Equal(f.Folder, f.Factory.Started[0].Folder);
            one.Interrupt();
            Equal(1, f.Factory.Started[0].Process.Interrupts);
            Equal(0, f.Factory.Started[1].Process.Interrupts);
        });

        With("closing one session leaves the others running", f =>
        {
            var manager = f.Manager();
            var one = manager.Create(f.Shell, f.Folder);
            var two = manager.Create(f.Shell, f.Folder);
            Wait(one.StartAsync()); Wait(two.StartAsync());
            Wait(manager.CloseAsync(one));
            Wait(manager.CloseAsync(one));
            var first = f.Factory.Started[0].Process;
            Equal(1, first.Terminations); Equal(1, first.Disposals);
            Equal(0, f.Factory.Started[1].Process.Terminations);
            Equal(two, manager.Sessions.Single());
        });

        With("an exit is reported with its code, even one that happened during start", f =>
        {
            var manager = f.Manager();
            var later = manager.Create(f.Shell, f.Folder);
            Wait(later.StartAsync());
            f.Factory.Started[0].Process.Exit(7);
            Equal(SessionState.Exited, later.State); Equal(7, later.ExitCode);
            Equal(string.Format(Strings.SessionExited, 7), later.Status);
            f.Factory.ExitImmediately = true;
            var instant = manager.Create(f.Shell, f.Folder);
            Wait(instant.StartAsync());
            Equal(SessionState.Exited, instant.State); Equal(3, instant.ExitCode);
            Wait(manager.CloseAsync(later));
            Equal(0, f.Factory.Started[0].Process.Terminations); // nothing left to end
            Equal(1, f.Factory.Started[0].Process.Disposals);
        });

        With("terminating keeps the session and records the exit", f =>
        {
            var session = f.Manager().Create(f.Shell, f.Folder);
            Wait(session.StartAsync());
            Wait(session.TerminateAsync());
            Equal(SessionState.Exited, session.State); Equal(137, session.ExitCode);
            Equal(0, f.Factory.Started[0].Process.Disposals);
        });

        With("a start failure becomes a status, not a crash", f =>
        {
            f.Factory.Failure = new FileNotFoundException("no such shell");
            var manager = f.Manager();
            var session = manager.Create(f.Shell, f.Folder);
            Wait(session.StartAsync());
            Equal(SessionState.Failed, session.State);
            Equal(string.Format(Strings.SessionFailed, "no such shell"), session.Status);
            Wait(manager.CloseAsync(session));
        });

        With("a session closed while starting does not leave a process", f =>
        {
            f.Factory.Gate = new();
            var manager = f.Manager();
            var session = manager.Create(f.Shell, f.Folder);
            var start = session.StartAsync();
            var close = manager.CloseAsync(session);
            var shutdown = manager.ShutdownAsync();
            Equal(false, shutdown.IsCompleted);
            f.Factory.Gate.SetResult();
            Wait(start); Wait(close); Wait(shutdown);
            var process = f.Factory.Started.Single().Process;
            Equal(1, process.Terminations); Equal(1, process.Disposals);
        });

        With("shutdown ends every session", f =>
        {
            var manager = f.Manager();
            for (var i = 0; i < 3; i++) Wait(manager.Create(f.Shell, f.Folder).StartAsync());
            Wait(manager.ShutdownAsync());
            Equal(true, f.Factory.Started.All(s => s.Process.Terminations == 1 && s.Process.Disposals == 1));
        });

        With("shells are detected per OS with the default first", f =>
        {
            var files = new HashSet<string>();
            string Fake(params string[] parts) { var p = Path.Combine([f.Folder, .. parts]); files.Add(p); return p; }
            IReadOnlyList<ShellInfo> Detect(OsKind os, params (string Key, string Value)[] env) =>
                new ShellDetector(os, k => env.FirstOrDefault(e => e.Key == k).Value, files.Contains).Detect();

            var pwsh = Fake("pf", "PowerShell", "7", "pwsh.exe");
            var legacy = Fake("win", "System32", "WindowsPowerShell", "v1.0", "powershell.exe");
            var cmd = Fake("win", "System32", "cmd.exe");
            var windows = Detect(OsKind.Windows, ("ProgramFiles", Path.Combine(f.Folder, "pf")),
                ("SystemRoot", Path.Combine(f.Folder, "win")), ("ComSpec", cmd));
            Equal(string.Join("|", pwsh, legacy, cmd), string.Join("|", windows.Select(s => s.Path)));
            Equal("PowerShell", windows[0].Name);

            var zsh = Fake("opt", "zsh");
            var bash = Fake("tools", "bash");
            var mac = Detect(OsKind.MacOS, ("SHELL", zsh), ("PATH", "relative:" + Path.Combine(f.Folder, "tools")));
            Equal(string.Join("|", zsh, bash), string.Join("|", mac.Select(s => s.Path)));
            Equal("-l", mac[0].Arguments.Single());
            var linux = Detect(OsKind.Linux, ("SHELL", bash));
            Equal(0, linux.Single().Arguments.Count);
            Equal(0, Detect(OsKind.Linux, ("SHELL", "bash")).Count);
        });

        With("terminal page: folder, shell choice, confirmed close and termination", f =>
        {
            var bash = Path.Combine(f.Folder, "bash");
            var sh = Path.Combine(f.Folder, "sh");
            var dialog = new DialogViewModel();
            var picker = new Picker { Folder = f.Folder };
            var manager = f.Manager();
            var detector = new ShellDetector(OsKind.Linux, k => k == "SHELL" ? bash : k == "PATH" ? f.Folder : null, p => p == bash || p == sh);
            TerminalViewModel Page() => new(manager, detector, f.Settings, f.Store, picker, dialog, f.Folder);
            var page = Page();
            Equal("bash", page.SelectedShell!.Name);
            page.SelectedShell = page.Shells[1];
            Equal(sh, f.Store.Load().TerminalShell);
            Equal("sh", Page().SelectedShell!.Name);

            Wait(page.BrowseAsync());
            Wait(page.OpenAsync());
            Equal(false, page.IsEmpty); Equal(true, page.IsRunning);

            var cleared = 0;
            page.ClearRequested += _ => cleared++;
            page.ClearCommand.Execute(null);
            Equal(1, cleared);

            var ending = page.TerminateAsync();
            dialog.CancelCommand.Execute(null);
            Wait(ending);
            Equal(true, page.IsRunning);
            ending = page.TerminateAsync();
            dialog.AcceptCommand.Execute(null);
            Wait(ending);
            Equal(false, page.IsRunning);

            Wait(page.CloseAsync()); // exited, so no question
            Equal(false, dialog.IsOpen); Equal(true, page.IsEmpty); Equal(false, page.HasSelection);

            Wait(page.OpenAsync());
            var closing = page.CloseAsync();
            Equal(true, dialog.IsOpen);
            dialog.CancelCommand.Execute(null);
            Wait(closing);
            Equal(false, page.IsEmpty);

            Wait(page.OpenAt(Path.Combine(f.Folder, "absent")));
            Equal(Strings.FolderNotFound, dialog.Notice);
            Equal(1, manager.Sessions.Count);
        });

        With("a project opens a terminal in its folder", f =>
        {
            f.Settings.AddedProjects.Add(f.Folder);
            var dialog = new DialogViewModel();
            var manager = f.Manager();
            var detector = new ShellDetector(OsKind.Linux, k => k == "SHELL" ? Path.Combine(f.Folder, "sh") : null, _ => true);
            var terminal = new TerminalViewModel(manager, detector, f.Settings, f.Store, new Picker(), dialog, Path.GetTempPath());
            var library = new ProjectLibrary(f.Settings, f.Store, f.Log, OsKind.Linux, f.Folder);
            var launcher = new ExternalLauncher(new(OsKind.Linux, _ => null, f.Folder, _ => false), new ProcessRunner(), f.Settings, f.Log, OsKind.Linux);
            var projects = new ProjectsViewModel(library, launcher, new Picker(), dialog, f.Log);
            Wait(projects.RefreshAsync());
            var main = new MainViewModel([new HomeViewModel(), projects, terminal], f.Settings, dialog);
            main.Navigate(PageKey.Projects);
            projects.Items.Single().OpenTerminalCommand.Execute(null);
            Equal(true, main.IsTerminalPage);
            Equal(null, main.PageContent);
            Equal(f.Folder, manager.Sessions.Single().WorkingDirectory);
            main.Navigate(PageKey.Home);
            Equal(false, main.IsTerminalPage);
            Equal(1, manager.Sessions.Count); // sessions outlive navigation
        });
    }
}
