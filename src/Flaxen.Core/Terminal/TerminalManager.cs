using System.Collections.ObjectModel;
using Flaxen.Core.Services;

namespace Flaxen.Core.Terminal;

/// <summary>Owns every session. Call from the UI thread.</summary>
public sealed class TerminalManager(ITerminalProcessFactory factory, Action<Action> post, IAppLog log)
{
    private readonly List<Task> _closing = [];

    public ObservableCollection<TerminalSession> Sessions { get; } = [];

    public TerminalSession Create(ShellInfo shell, string workingDirectory)
    {
        var folder = Path.GetFileName(Path.TrimEndingDirectorySeparator(workingDirectory));
        var label = $"{shell.Name} - {(folder.Length > 0 ? folder : workingDirectory)}";
        var name = label;
        for (var n = 2; Sessions.Any(s => s.Name == name); n++) name = $"{label} ({n})";
        var session = new TerminalSession(name, shell, workingDirectory, factory, post, log);
        Sessions.Add(session);
        return session;
    }

    /// <summary>Removes the session first so the view lets go of its terminal, then ends the process.</summary>
    public Task CloseAsync(TerminalSession session)
    {
        if (!Sessions.Remove(session)) return Task.CompletedTask;
        var closing = session.CloseAsync();
        _closing.RemoveAll(t => t.IsCompleted);
        _closing.Add(closing);
        return closing;
    }

    /// <summary>
    /// Ends every process when the application exits. The collection is left alone, and nothing here needs the
    /// UI thread again, so the caller may block on the result.
    /// </summary>
    public Task ShutdownAsync() => Task.WhenAll([.. Sessions.Select(s => s.CloseAsync()), .. _closing]);
}
