namespace Flaxen.Core.Services;

public interface IAppLog
{
    void Info(string message);
    void Error(string message, Exception? exception = null);
}

public sealed class FileLog(string directory) : IAppLog
{
    private readonly Lock _gate = new();

    public void Info(string message) => Write("INFO", message);
    public void Error(string message, Exception? exception = null) => Write("ERROR", $"{message} {exception}");

    private void Write(string level, string message)
    {
        var now = DateTimeOffset.Now;
        try
        {
            lock (_gate)
            {
                Directory.CreateDirectory(directory);
                File.AppendAllText(Path.Combine(directory, $"flaxen-{now:yyyyMMdd}.log"),
                    $"{now:O} {level} {message}{Environment.NewLine}");
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            Console.Error.WriteLine($"{level} {message} (log unavailable: {e.Message})");
        }
    }
}
