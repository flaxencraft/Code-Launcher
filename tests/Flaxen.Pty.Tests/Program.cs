// Runs real shells in real pseudo-terminals. Needs the Porta.Pty package.
using System.Diagnostics;
using System.Text;
using Flaxen.Core.Terminal;
using Flaxen.Pty;

var windows = OperatingSystem.IsWindows();
var comspec = Environment.GetEnvironmentVariable("ComSpec") ?? @"C:\Windows\System32\cmd.exe";
var shell = windows ? new ShellInfo("cmd", comspec, []) : new ShellInfo("sh", "/bin/sh", ["-i"]);
var factory = new PortaTerminalFactory();
var failed = 0;
var total = 0;

async Task Test(string name, Func<string, Task> body)
{
    total++;
    var folder = Directory.CreateTempSubdirectory("flaxen-pty-").FullName;
    try { await body(folder).WaitAsync(TimeSpan.FromSeconds(30)); Console.WriteLine($"PASS {name}"); }
    catch (Exception e) { failed++; Console.WriteLine($"FAIL {name}: {e.Message}"); }
    finally { try { Directory.Delete(folder, true); } catch (IOException) { } }
}

async Task<Screen> Open(string folder, ShellInfo? other = null)
{
    var process = (PortaTerminalProcess)await factory.StartAsync(other ?? shell, folder);
    var screen = new Screen(process);
    await Task.Delay(500);
    return screen;
}

static async Task Until(Func<bool> done, string what)
{
    for (var i = 0; i < 200; i++) { if (done()) return; await Task.Delay(50); }
    throw new Exception("timed out waiting for " + what);
}

await Test("output streams while the command is still running", async folder =>
{
    using var s = await Open(folder);
    s.Send(windows ? "echo first-%OS% & ping -n 6 127.0.0.1 >nul" : "echo first-$((6*7)); sleep 5");
    await Until(() => s.Text.Contains(windows ? "first-Windows_NT" : "first-42"), "early output");
    await s.Process.TerminateAsync();
});

await Test("the shell starts in the working directory", async folder =>
{
    File.WriteAllText(Path.Combine(folder, "marker-file.txt"), "");
    using var s = await Open(folder);
    s.Send(windows ? "dir /b" : "ls");
    await Until(() => s.Text.Contains("marker-file.txt"), "directory listing");
    await s.Process.TerminateAsync();
});

await Test("exit code is captured", async folder =>
{
    using var s = await Open(folder);
    var raised = false;
    s.Process.Exited += (_, _) => raised = true;
    s.Send("exit 7");
    await Until(() => s.Process.HasExited && raised, "exit");
    if (s.Process.ExitCode != 7) throw new Exception($"exit code {s.Process.ExitCode}");
});

await Test("Ctrl+C stops a command and the shell survives", async folder =>
{
    using var s = await Open(folder);
    s.Send(windows ? "ping -n 100 127.0.0.1" : "sleep 100");
    await Task.Delay(1000);
    s.Process.Interrupt();
    await Task.Delay(500);
    s.Send(windows ? "echo alive-%OS%" : "echo alive-$((6*7))");
    await Until(() => s.Text.Contains(windows ? "alive-Windows_NT" : "alive-42"), "prompt after Ctrl+C");
    await s.Process.TerminateAsync();
});

await Test("sessions are independent", async folder =>
{
    using var one = await Open(folder);
    using var two = await Open(folder);
    one.Send("echo only-in-one");
    await Until(() => one.Text.Contains("only-in-one"), "first output");
    await one.Process.TerminateAsync();
    if (two.Process.HasExited) throw new Exception("closing one ended the other");
    two.Send("echo only-in-two");
    await Until(() => two.Text.Contains("only-in-two"), "second output");
    if (two.Text.Contains("only-in-one")) throw new Exception("output crossed sessions");
    await two.Process.TerminateAsync();
});

await Test("terminate ends commands the shell started", async folder =>
{
    using var s = await Open(folder);
    var name = windows ? "PING" : "sleep";
    var before = Process.GetProcessesByName(name).Select(p => p.Id).ToHashSet();
    int[] Started() => Process.GetProcessesByName(name).Select(p => p.Id).Where(id => !before.Contains(id) && Alive(id)).ToArray();
    s.Send(windows ? "start /b ping -n 100 127.0.0.1 >nul" : "sleep 100 &");
    await Until(() => Started().Length > 0, "background command");
    var child = Started()[0];
    await s.Process.TerminateAsync();
    await Until(() => !Alive(child), "background command to end");
});

await Test("a missing shell or folder is an error", async folder =>
{
    async Task Refused(ShellInfo info, string where)
    {
        try { (await factory.StartAsync(info, where)).Dispose(); }
        catch (IOException) { return; }
        throw new Exception("started anyway");
    }
    await Refused(shell with { Path = Path.Combine(folder, "no-shell") }, folder);
    await Refused(shell, Path.Combine(folder, "no-folder"));
});

Console.WriteLine($"{total - failed}/{total} passed");
return failed == 0 ? 0 : 1;

// A finished process can linger in the process table until it is collected.
static bool Alive(int pid)
{
    try
    {
        if (OperatingSystem.IsLinux()) return File.ReadAllText($"/proc/{pid}/stat").Split(") ")[1][0] != 'Z';
        using var process = Process.GetProcessById(pid);
        return !process.HasExited;
    }
    catch (Exception e) when (e is IOException or ArgumentException or InvalidOperationException) { return false; }
}

sealed class Screen : IDisposable
{
    private readonly StringBuilder _text = new();
    public Screen(PortaTerminalProcess process)
    {
        Process = process;
        new Thread(() =>
        {
            var buffer = new byte[4096];
            try
            {
                int read;
                while ((read = process.Connection.ReaderStream.Read(buffer, 0, buffer.Length)) > 0)
                    lock (_text) _text.Append(Encoding.UTF8.GetString(buffer, 0, read));
            }
            catch (Exception) { } // the stream closes with the terminal
        }) { IsBackground = true }.Start();
    }
    public PortaTerminalProcess Process { get; }
    public string Text { get { lock (_text) return _text.ToString(); } }
    public void Send(string line)
    {
        var bytes = Encoding.UTF8.GetBytes(line + "\r");
        Process.Connection.WriterStream.Write(bytes);
        Process.Connection.WriterStream.Flush();
    }
    public void Dispose() => Process.Dispose();
}
