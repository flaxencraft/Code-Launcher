namespace Flaxen.Core.Terminal;

/// <summary>A shell running in a pseudo-terminal, together with everything it starts.</summary>
public interface ITerminalProcess : IDisposable
{
    int Id { get; }
    bool HasExited { get; }
    /// <summary>Null while running. A shell ended by a signal reports 128 plus the signal number.</summary>
    int? ExitCode { get; }
    /// <summary>Raised on a background thread. Not replayed to late subscribers, so check HasExited after subscribing.</summary>
    event EventHandler? Exited;
    /// <summary>Sends Ctrl+C to the terminal.</summary>
    void Interrupt();
    Task TerminateAsync();
}

public interface ITerminalProcessFactory
{
    Task<ITerminalProcess> StartAsync(ShellInfo shell, string workingDirectory);
}
