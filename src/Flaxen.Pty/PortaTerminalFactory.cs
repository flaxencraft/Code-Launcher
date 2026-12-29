using System.Diagnostics;
using System.Runtime.InteropServices;
using Flaxen.Core.Localization;
using Flaxen.Core.Terminal;
using Porta.Pty;

namespace Flaxen.Pty;

/// <summary>Starts shells with ConPTY on Windows and a POSIX pseudo-terminal on Linux and macOS.</summary>
public sealed class PortaTerminalFactory : ITerminalProcessFactory
{
    public async Task<ITerminalProcess> StartAsync(ShellInfo shell, string workingDirectory)
    {
        // The PTY layer reports neither of these: the child just exits.
        if (!File.Exists(shell.Path)) throw new FileNotFoundException(string.Format(Strings.ShellMissing, shell.Path));
        if (!Directory.Exists(workingDirectory)) throw new DirectoryNotFoundException(Strings.FolderNotFound);

        // An empty value removes an inherited variable.
        var environment = new Dictionary<string, string> { ["ELECTRON_RUN_AS_NODE"] = "" };
        // Applications started from the macOS Finder have no locale, which breaks non-ASCII text.
        if (OperatingSystem.IsMacOS() && string.IsNullOrEmpty(Environment.GetEnvironmentVariable("LANG")))
            environment["LANG"] = "en_US.UTF-8";

        var options = new PtyOptions
        {
            Name = "Flaxen Launcher",
            App = shell.Path,
            CommandLine = [.. shell.Arguments],
            Cwd = workingDirectory,
            Cols = 80,
            Rows = 24,
            Environment = environment
        };
        // Spawning touches the disk and the OS, so it runs off the UI thread.
        var connection = await Task.Run(() => PtyProvider.SpawnAsync(options, CancellationToken.None)).ConfigureAwait(false);
        return new PortaTerminalProcess(connection);
    }
}

public sealed class PortaTerminalProcess : ITerminalProcess
{
    private readonly object _gate = new();
    private int? _exitCode;

    public PortaTerminalProcess(IPtyConnection connection)
    {
        Connection = connection;
        Id = connection.Pid;
        connection.ProcessExited += OnProcessExited;
    }

    /// <summary>The terminal control reads and writes through this; the session still owns it.</summary>
    public IPtyConnection Connection { get; }
    public int Id { get; }
    public event EventHandler? Exited;
    public bool HasExited => Capture() is not null;
    public int? ExitCode => Capture();

    public void Interrupt()
    {
        if (HasExited) return;
        Connection.WriterStream.WriteByte(3);
        Connection.WriterStream.Flush();
    }

    public Task TerminateAsync() => Task.Run(async () =>
    {
        if (HasExited) return;
        // Closing the Windows job object takes the whole tree. On Unix, shells such as sh do not pass
        // the hang-up on to background jobs, so send it to everything in the shell's session first.
        if (!OperatingSystem.IsWindows()) UnixSession.HangUp(Id);
        await Connection.KillAsync(entireProcessTree: true, grace: TimeSpan.FromSeconds(1)).ConfigureAwait(false);
        Connection.WaitForExit(3000);
    });

    public void Dispose()
    {
        Capture(); // the connection cannot be asked once it is disposed
        Connection.ProcessExited -= OnProcessExited;
        Connection.Dispose();
    }

    private void OnProcessExited(object? sender, PtyExitedEventArgs e)
    {
        lock (_gate) _exitCode ??= e.ExitSignal != 0 ? 128 + e.ExitSignal : e.ExitCode;
        Exited?.Invoke(this, EventArgs.Empty);
    }

    private int? Capture()
    {
        lock (_gate)
        {
            if (_exitCode is null && Connection.WaitForExit(0))
                _exitCode = Connection.ExitSignal != 0 ? 128 + Connection.ExitSignal : Connection.ExitCode;
            return _exitCode;
        }
    }
}

/// <summary>Signals every process in a terminal session. Commands started with nohup ignore it, as intended.</summary>
internal static partial class UnixSession
{
    private const int HangUpSignal = 1;

    [LibraryImport("libc", EntryPoint = "getsid")]
    private static partial int GetSessionId(int pid);

    [LibraryImport("libc", EntryPoint = "kill")]
    private static partial int Signal(int pid, int signal);

    public static void HangUp(int sessionLeader)
    {
        foreach (var process in Process.GetProcesses())
        {
            using (process)
            {
                if (process.Id != sessionLeader && GetSessionId(process.Id) == sessionLeader)
                    _ = Signal(process.Id, HangUpSignal);
            }
        }
    }
}
