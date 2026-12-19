using System.Diagnostics;
using System.Text;
using System.Text.Json;
using SyncplayWin.Core.Models;

namespace SyncplayWin.Core.Services;

public sealed class SyncplayBridgeService : IAsyncDisposable, IDisposable
{
    private readonly SemaphoreSlim _writeLock = new(1, 1);
    private Process? _process;
    private StreamWriter? _stdinWriter;
    private CancellationTokenSource? _readerCts;
    private string? _lastRepoRoot;
    private bool _disposed;

    public event Action<BridgeEvent>? EventReceived;

    public bool IsRunning => _process is { HasExited: false };

    public async Task RestartAsync(SyncplayConfig? config = null, string? repoRoot = null)
    {
        await StopAsync().ConfigureAwait(false);
        Start(repoRoot ?? _lastRepoRoot, config);
    }

    public void Start(string? repoRoot = null, SyncplayConfig? initialConfig = null)
    {
        if (IsRunning)
        {
            return;
        }

        _lastRepoRoot = repoRoot ?? _lastRepoRoot;

        var bundledCore = RepoPathResolver.ResolveBundledCoreExe();
        string fileName;
        string workingDirectory;
        var includeScriptArg = false;

        if (bundledCore is not null)
        {
            fileName = bundledCore;
            workingDirectory = Path.GetDirectoryName(bundledCore) ?? AppContext.BaseDirectory;
        }
        else
        {
            var resolvedRoot = repoRoot ?? RepoPathResolver.ResolveRepoRoot();
            if (string.IsNullOrWhiteSpace(resolvedRoot))
            {
                EventReceived?.Invoke(new ErrorBridgeEvent(
                    "Could not locate syncplay-core.exe or syncplayClient.py. Set SYNCPLAY_REPO_ROOT or run SyncplayWin from inside the repository.",
                    true));
                EventReceived?.Invoke(new ConnectionStateBridgeEvent(false, "Offline"));
                return;
            }

            fileName = RepoPathResolver.ResolvePythonExecutable(resolvedRoot);
            workingDirectory = resolvedRoot;
            includeScriptArg = true;
        }

        var psi = new ProcessStartInfo
        {
            FileName = fileName,
            WorkingDirectory = workingDirectory,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
            StandardInputEncoding = Encoding.UTF8,
        };

        if (includeScriptArg)
        {
            psi.ArgumentList.Add("syncplayClient.py");
        }
        psi.ArgumentList.Add("--no-gui");

        if (initialConfig is not null)
        {
            if (!string.IsNullOrWhiteSpace(initialConfig.Host))
            {
                psi.ArgumentList.Add("--host");
                psi.ArgumentList.Add(initialConfig.ServerAddress);
            }
            if (!string.IsNullOrWhiteSpace(initialConfig.Username))
            {
                psi.ArgumentList.Add("--name");
                psi.ArgumentList.Add(initialConfig.Username);
            }
            if (!string.IsNullOrWhiteSpace(initialConfig.Room))
            {
                psi.ArgumentList.Add("--room");
                psi.ArgumentList.Add(initialConfig.Room);
            }
            if (!string.IsNullOrWhiteSpace(initialConfig.PlayerPath))
            {
                psi.ArgumentList.Add("--player-path");
                psi.ArgumentList.Add(initialConfig.PlayerPath);
            }
        }

        psi.Environment["SYNCPLAY_JSON_BRIDGE"] = "1";
        psi.Environment["PYTHONUTF8"] = "1";
        psi.Environment["PYTHONUNBUFFERED"] = "1";

        try
        {
            var proc = Process.Start(psi);
            if (proc is null)
            {
                EventReceived?.Invoke(new ErrorBridgeEvent("Failed to launch Syncplay core process.", true));
                EventReceived?.Invoke(new ConnectionStateBridgeEvent(false, "Offline"));
                return;
            }

            _process = proc;
            _stdinWriter = proc.StandardInput;
            _readerCts = new CancellationTokenSource();

            EventReceived?.Invoke(new ConnectionStateBridgeEvent(true, "Connecting…"));

            _ = ReadStreamAsync(proc.StandardOutput, isError: false, _readerCts.Token);
            _ = ReadStreamAsync(proc.StandardError, isError: true, _readerCts.Token);
            _ = MonitorExitAsync(proc);
        }
        catch (Exception ex)
        {
            EventReceived?.Invoke(new ErrorBridgeEvent($"Failed to start Syncplay core ({fileName}): {ex.Message}", true));
            EventReceived?.Invoke(new ConnectionStateBridgeEvent(false, "Offline"));
        }
    }

    private async Task ReadStreamAsync(StreamReader reader, bool isError, CancellationToken ct)
    {
        try
        {
            while (!ct.IsCancellationRequested)
            {
                var line = await reader.ReadLineAsync(ct).ConfigureAwait(false);
                if (line is null)
                {
                    break;
                }

                if (isError)
                {
                    if (!string.IsNullOrWhiteSpace(line))
                    {
                        EventReceived?.Invoke(new ErrorBridgeEvent(line, false));
                    }
                    continue;
                }

                var parsed = BridgeEventParser.ParseLine(line);
                if (parsed is not null)
                {
                    EventReceived?.Invoke(parsed);
                }
                else if (!string.IsNullOrWhiteSpace(line))
                {
                    EventReceived?.Invoke(new MessageBridgeEvent(line, false));
                }
            }
        }
        catch (OperationCanceledException)
        {
            // Expected on shutdown.
        }
        catch (Exception ex)
        {
            EventReceived?.Invoke(new ErrorBridgeEvent($"Bridge read error: {ex.Message}", false));
        }
    }

    private async Task MonitorExitAsync(Process proc)
    {
        try
        {
            await proc.WaitForExitAsync().ConfigureAwait(false);
        }
        catch
        {
            // Ignore shutdown races.
        }
        finally
        {
            EventReceived?.Invoke(new ConnectionStateBridgeEvent(false, "Offline"));
        }
    }

    public Task SendChatAsync(string text) =>
        SendCommandAsync("send_chat", new() { ["text"] = text });

    public Task SetReadyAsync(bool ready) =>
        SendCommandAsync("set_ready", new() { ["ready"] = ready });

    public Task SetRoomAsync(string room) =>
        SendCommandAsync("set_room", new() { ["room"] = room });

    public Task OpenFileAsync(string path) =>
        SendCommandAsync("open_file", new() { ["path"] = path });

    public Task OpenUrlAsync(string url) =>
        SendCommandAsync("open_url", new() { ["url"] = url });

    public Task PlayAsync() => SendCommandAsync("play", new());
    public Task PauseAsync() => SendCommandAsync("pause", new());
    public Task SeekAsync(double seconds) => SendCommandAsync("seek", new() { ["seconds"] = seconds });
    public Task UndoSeekAsync() => SendCommandAsync("undo_seek", new());

    public Task AddToPlaylistAsync(string path) =>
        SendCommandAsync("playlist_add", new() { ["path"] = path });

    public Task RemoveFromPlaylistAsync(int index) =>
        SendCommandAsync("playlist_remove", new() { ["index"] = index });

    public Task SelectPlaylistItemAsync(int index) =>
        SendCommandAsync("playlist_select", new() { ["index"] = index });

    public Task ShufflePlaylistAsync(bool entire) =>
        SendCommandAsync("playlist_shuffle", new() { ["entire"] = entire });

    public Task UndoPlaylistAsync() =>
        SendCommandAsync("playlist_undo", new());

    public Task ListPlayersAsync() =>
        SendCommandAsync("list_players", new());

    public Task GetConfigAsync() =>
        SendCommandAsync("get_config", new());

    public Task SaveConfigAsync(SyncplayConfig config) =>
        SendCommandAsync("save_config", new() { ["config"] = config.ToBridgeDictionary() });

    public Task ReconnectAsync() =>
        SendCommandAsync("reconnect", new());

    public async Task StopAsync()
    {
        if (_process is null)
        {
            return;
        }

        try
        {
            if (IsRunning)
            {
                await SendCommandAsync("disconnect", new()).ConfigureAwait(false);
                using var waitCts = new CancellationTokenSource(TimeSpan.FromSeconds(2));
                await _process.WaitForExitAsync(waitCts.Token).ConfigureAwait(false);
            }
        }
        catch
        {
            // Fall through to terminate.
        }
        finally
        {
            _readerCts?.Cancel();
            try
            {
                if (_process is { HasExited: false })
                {
                    _process.Kill(entireProcessTree: true);
                }
            }
            catch
            {
                // Best effort cleanup.
            }

            _stdinWriter = null;
            _process?.Dispose();
            _process = null;
            _readerCts?.Dispose();
            _readerCts = null;
        }
    }

    private async Task SendCommandAsync(string action, Dictionary<string, object?> payload)
    {
        if (_stdinWriter is null || !IsRunning)
        {
            return;
        }

        var json = JsonSerializer.Serialize(new BridgeCommand(action, payload));
        await _writeLock.WaitAsync().ConfigureAwait(false);
        try
        {
            await _stdinWriter.WriteLineAsync(json).ConfigureAwait(false);
            await _stdinWriter.FlushAsync().ConfigureAwait(false);
        }
        catch (Exception ex)
        {
            EventReceived?.Invoke(new ErrorBridgeEvent($"Bridge write error: {ex.Message}", false));
        }
        finally
        {
            _writeLock.Release();
        }
    }

    public void Dispose()
    {
        if (_disposed)
        {
            return;
        }
        _disposed = true;
        try
        {
            _readerCts?.Cancel();
            if (_process is { HasExited: false })
            {
                _process.Kill(entireProcessTree: true);
            }
        }
        catch
        {
            // Best effort cleanup.
        }
        _process?.Dispose();
        _readerCts?.Dispose();
        _writeLock.Dispose();
    }

    public async ValueTask DisposeAsync()
    {
        if (_disposed)
        {
            return;
        }
        _disposed = true;
        await StopAsync().ConfigureAwait(false);
        _writeLock.Dispose();
    }
}
