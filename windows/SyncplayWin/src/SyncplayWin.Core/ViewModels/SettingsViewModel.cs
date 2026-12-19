using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SyncplayWin.Core.Models;
using SyncplayWin.Core.Services;

namespace SyncplayWin.Core.ViewModels;

public sealed partial class SettingsViewModel : ObservableObject
{
    private readonly SyncplayBridgeService _bridge;

    public SettingsViewModel(SyncplayBridgeService bridge, MainViewModel mainViewModel)
    {
        _bridge = bridge;
        PublicServers = mainViewModel.PublicServers;
        DiscoveredPlayers = mainViewModel.DiscoveredPlayers;
        mainViewModel.ConfigReceived += LoadFromConfig;
        mainViewModel.PropertyChanged += (_, e) =>
        {
            if (e.PropertyName == nameof(MainViewModel.IsConnected) || e.PropertyName == nameof(MainViewModel.ConnectionStatusText))
            {
                if (mainViewModel.IsConnected && string.Equals(mainViewModel.ConnectionStatusText, "Connected", StringComparison.OrdinalIgnoreCase))
                {
                    StatusMessage = "Connected.";
                }
                else if (!mainViewModel.IsConnected && StatusMessage == "Reconnecting…")
                {
                    StatusMessage = "Disconnected. Check your server and player path.";
                }
            }
        };
    }

    public ObservableCollection<string> PublicServers { get; }
    public ObservableCollection<DiscoveredPlayer> DiscoveredPlayers { get; }

    public IReadOnlyList<string> PrivacyModes { get; } = new[]
    {
        "SendRaw",
        "SendHashed",
        "DoNotSend",
    };

    [ObservableProperty]
    private string _serverAddress = "syncplay.pl:8995";

    [ObservableProperty]
    private string _username = string.Empty;

    [ObservableProperty]
    private string _defaultRoom = string.Empty;

    [ObservableProperty]
    private string _playerPath = string.Empty;

    [ObservableProperty]
    private bool _enableSharedPlaylists = true;

    [ObservableProperty]
    private bool _pauseOnLeave;

    [ObservableProperty]
    private bool _unpauseIfAlreadyReady;

    [ObservableProperty]
    private bool _slowOnDesync = true;

    [ObservableProperty]
    private bool _rewindOnDesync = true;

    [ObservableProperty]
    private bool _chatInputEnabled = true;

    [ObservableProperty]
    private bool _showOsd = true;

    [ObservableProperty]
    private string _filenamePrivacyMode = "SendRaw";

    [ObservableProperty]
    private string? _statusMessage;

    public void LoadFromConfig(SyncplayConfig config)
    {
        ServerAddress = string.IsNullOrWhiteSpace(config.Host) ? "syncplay.pl:8995" : config.ServerAddress;
        Username = config.Username;
        DefaultRoom = config.Room;
        PlayerPath = config.PlayerPath;
        EnableSharedPlaylists = config.SharedPlaylistEnabled;
        PauseOnLeave = config.PauseOnLeave;
        UnpauseIfAlreadyReady = string.Equals(config.UnpauseAction, "IfAlreadyReady", StringComparison.OrdinalIgnoreCase);
        SlowOnDesync = config.SlowOnDesync;
        RewindOnDesync = config.RewindOnDesync;
        ChatInputEnabled = config.ChatInputEnabled;
        ShowOsd = config.ShowOsd;
        FilenamePrivacyMode = string.IsNullOrWhiteSpace(config.FilenamePrivacyMode) ? "SendRaw" : config.FilenamePrivacyMode;
    }

    public SyncplayConfig BuildConfig()
    {
        var (host, port) = ParseServerAddress(ServerAddress);
        return new SyncplayConfig
        {
            Host = host,
            Port = port,
            Username = Username.Trim(),
            Room = DefaultRoom.Trim(),
            PlayerPath = PlayerPath.Trim(),
            SharedPlaylistEnabled = EnableSharedPlaylists,
            PauseOnLeave = PauseOnLeave,
            UnpauseAction = UnpauseIfAlreadyReady ? "IfAlreadyReady" : "IfOthersReady",
            SlowOnDesync = SlowOnDesync,
            RewindOnDesync = RewindOnDesync,
            ChatInputEnabled = ChatInputEnabled,
            ShowOsd = ShowOsd,
            FilenamePrivacyMode = FilenamePrivacyMode,
        };
    }

    public static (string Host, int Port) ParseServerAddress(string serverAddress)
    {
        var trimmed = serverAddress.Trim();
        if (string.IsNullOrEmpty(trimmed))
        {
            return ("syncplay.pl", 8995);
        }

        var colonIdx = trimmed.LastIndexOf(':');
        if (colonIdx > 0 && colonIdx < trimmed.Length - 1 &&
            int.TryParse(trimmed[(colonIdx + 1)..], out var port))
        {
            return (trimmed[..colonIdx], port);
        }

        return (trimmed, 8995);
    }

    [RelayCommand]
    private async Task SaveAndApplyAsync()
    {
        var config = BuildConfig();
        if (_bridge.IsRunning)
        {
            await _bridge.SaveConfigAsync(config);
            StatusMessage = "Settings saved to syncplay.ini.";
        }
        else
        {
            await _bridge.RestartAsync(config);
            StatusMessage = "Connecting with new settings…";
        }
    }

    [RelayCommand]
    private async Task ReconnectAsync()
    {
        var config = BuildConfig();
        if (_bridge.IsRunning)
        {
            await _bridge.SaveConfigAsync(config);
        }
        await _bridge.RestartAsync(config);
        StatusMessage = "Reconnecting…";
    }

    [RelayCommand]
    private Task RefreshPlayersAsync() => _bridge.ListPlayersAsync();
}
