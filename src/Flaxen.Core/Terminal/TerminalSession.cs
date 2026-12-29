using Flaxen.Core.Localization;
using Flaxen.Core.Services;
using Flaxen.Core.ViewModels;

namespace Flaxen.Core.Terminal;

public enum SessionState { Starting, Running, Exited, Failed }

/// <summary>One shell. State changes are delivered through <c>post</c> so that they land on the UI thread.</summary>
public sealed class TerminalSession(string name, ShellInfo shell, string workingDirectory,
    ITerminalProcessFactory factory, Action<Action> post, IAppLog log) : ObservableObject
{
    private readonly object _gate = new();
    private ITerminalProcess? _process;
    private Task? _start, _close;
    private bool _closed;
    private SessionState _state = SessionState.Starting;
    private int? _exitCode;
    private string _error = "";

    public Guid Id { get; } = Guid.NewGuid();
    public string Name => name;
    public ShellInfo Shell => shell;
    public string WorkingDirectory => workingDirectory;
    public ITerminalProcess? Process => _process;
    public SessionState State => _state;
    public bool IsRunning => _state == SessionState.Running;
    public int? ExitCode => _exitCode;

    public string Status => _state switch
    {
        SessionState.Starting => Strings.SessionStarting,
        SessionState.Running => string.Format(Strings.SessionRunning, _process?.Id),
        SessionState.Exited => _exitCode is { } code ? string.Format(Strings.SessionExited, code) : Strings.SessionEnded,
        _ => string.Format(Strings.SessionFailed, _error)
    };

    public Task StartAsync() => _start ??= RunAsync();

    public void Interrupt()
    {
        if (IsRunning) Guard(() => _process!.Interrupt());
    }

    /// <summary>Ends the shell and what it started. The session and its output stay.</summary>
    public async Task TerminateAsync()
    {
        if (_process is { HasExited: false } process) await StopAsync(process).ConfigureAwait(false);
    }

    /// <summary>Terminates and releases everything. Safe to call twice and while still starting.</summary>
    public Task CloseAsync()
    {
        lock (_gate)
        {
            _closed = true;
            return _close ??= ReleaseAsync();
        }
    }

    private async Task ReleaseAsync()
    {
        // A start in progress disposes its own process once it sees the session is closed.
        if (_start is not null) await _start.ConfigureAwait(false);
        if (_process is not { } process) return;
        process.Exited -= OnExited;
        if (!process.HasExited) await StopAsync(process).ConfigureAwait(false);
        Guard(process.Dispose);
    }

    private async Task RunAsync()
    {
        ITerminalProcess process;
        try { process = await factory.StartAsync(shell, workingDirectory).ConfigureAwait(false); }
        catch (Exception e)
        {
            log.Error($"Could not start {shell.Path} in {workingDirectory}.", e);
            post(() => { _error = e.Message; SetState(SessionState.Failed); });
            return;
        }

        bool abandoned;
        lock (_gate)
        {
            abandoned = _closed;
            if (!abandoned) _process = process;
        }
        if (abandoned)
        {
            await StopAsync(process).ConfigureAwait(false);
            Guard(process.Dispose);
            return;
        }

        post(() =>
        {
            if (_closed) return;
            SetState(SessionState.Running);
            process.Exited += OnExited;
            if (process.HasExited) Finish(); // it ended before we were listening
        });
    }

    private void OnExited(object? sender, EventArgs e) => post(Finish);

    private void Finish()
    {
        if (_state != SessionState.Running) return;
        _exitCode = _process!.ExitCode;
        SetState(SessionState.Exited);
    }

    private void SetState(SessionState state)
    {
        _state = state;
        Raise(nameof(State));
        Raise(nameof(IsRunning));
        Raise(nameof(ExitCode));
        Raise(nameof(Process));
        Raise(nameof(Status));
    }

    private async Task StopAsync(ITerminalProcess process)
    {
        try { await process.TerminateAsync().ConfigureAwait(false); }
        catch (Exception e) { log.Error($"Could not terminate process {process.Id}.", e); }
    }

    private void Guard(Action action)
    {
        try { action(); }
        catch (Exception e) { log.Error("Terminal process operation failed.", e); }
    }
}
