using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SyncplayWin.Core.Models;
using SyncplayWin.Core.Services;

namespace SyncplayWin.Core.ViewModels;

public sealed partial class MainViewModel : ObservableObject
{
    private readonly SyncplayBridgeService _bridge;
    private readonly Action<Action> _dispatchToUi;

    public MainViewModel(SyncplayBridgeService bridge, Action<Action>? dispatchToUi = null)
    {
        _bridge = bridge;
        _dispatchToUi = dispatchToUi ?? (action => action());
        _bridge.EventReceived += OnBridgeEventReceived;
    }

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(Rooms))]
    [NotifyPropertyChangedFor(nameof(FilteredRooms))]
    [NotifyPropertyChangedFor(nameof(UsersInCurrentRoom))]
    [NotifyPropertyChangedFor(nameof(CurrentRoomHeader))]
    private string _roomName = "Lobby";

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(ReadyButtonText))]
    private bool _isReady;

    [ObservableProperty]
    private bool _isConnected;

    [ObservableProperty]
    private string _connectionStatusText = "Offline";

    [ObservableProperty]
    private bool _isSslEnabled;

    [ObservableProperty]
    private string? _currentPlaylistItem;

    [ObservableProperty]
    private string _chatInput = string.Empty;

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(FilteredRooms))]
    private string _roomSearchText = string.Empty;

    [ObservableProperty]
    private string? _bannerError;

    [ObservableProperty]
    private NavigationSection _selectedSection = NavigationSection.Chat;

    public ObservableCollection<SyncplayUserItem> Users { get; } = new();
    public ObservableCollection<string> Playlist { get; } = new();
    public ObservableCollection<SyncplayMessageItem> Messages { get; } = new();
    public ObservableCollection<DiscoveredPlayer> DiscoveredPlayers { get; } = new();
    public ObservableCollection<string> PublicServers { get; } = new()
    {
        "syncplay.pl:8995",
        "syncplay.pl:8996",
        "syncplay.pl:8997",
        "syncplay.pl:8998",
        "syncplay.pl:8999",
    };

    public event Action<SyncplayConfig>? ConfigReceived;

    public IReadOnlyList<string> Rooms =>
        Users.Select(u => u.Room)
            .Where(r => !string.IsNullOrWhiteSpace(r))
            .Append(RoomName)
            .Distinct(StringComparer.Ordinal)
            .OrderBy(r => r, StringComparer.OrdinalIgnoreCase)
            .ToList();

    public IReadOnlyList<string> FilteredRooms =>
        Rooms.Where(r =>
            string.IsNullOrWhiteSpace(RoomSearchText) ||
            r.Contains(RoomSearchText, StringComparison.OrdinalIgnoreCase))
            .ToList();

    public IReadOnlyList<SyncplayUserItem> UsersInCurrentRoom =>
        Users.Where(u => u.Room == RoomName || string.IsNullOrWhiteSpace(u.Room)).ToList();

    public string CurrentRoomHeader => $"In {RoomName} ({UsersInCurrentRoom.Count})";
    public string ReadyButtonText => IsReady ? "Ready" : "Not Ready";
    public int PlaylistCount => Playlist.Count;
    public int RoomsCount => Rooms.Count;

    public void StartBridge(string? repoRoot = null)
    {
        _bridge.Start(repoRoot);
    }

    public Task StopBridgeAsync() => _bridge.StopAsync();

    public void ApplyEvent(BridgeEvent bridgeEvent)
    {
        switch (bridgeEvent)
        {
            case MessageBridgeEvent msg:
                Messages.Add(new SyncplayMessageItem { Text = msg.Text, IsMotd = msg.IsMotd });
                break;

            case ErrorBridgeEvent err:
                Messages.Add(new SyncplayMessageItem { Text = err.Text, IsError = true });
                if (err.Critical)
                {
                    BannerError = err.Text;
                }
                break;

            case RoomUpdatedBridgeEvent room when !string.IsNullOrWhiteSpace(room.Room):
                RoomName = room.Room;
                OnPropertyChanged(nameof(RoomsCount));
                break;

            case UserlistUpdatedBridgeEvent userlist:
                Users.Clear();
                foreach (var user in userlist.Users)
                {
                    Users.Add(user);
                }
                OnPropertyChanged(nameof(Rooms));
                OnPropertyChanged(nameof(FilteredRooms));
                OnPropertyChanged(nameof(RoomsCount));
                OnPropertyChanged(nameof(UsersInCurrentRoom));
                OnPropertyChanged(nameof(CurrentRoomHeader));
                break;

            case PlaylistUpdatedBridgeEvent playlist:
                Playlist.Clear();
                foreach (var item in playlist.Items)
                {
                    Playlist.Add(item);
                }
                CurrentPlaylistItem = playlist.Current;
                OnPropertyChanged(nameof(PlaylistCount));
                break;

            case PlaylistIndexUpdatedBridgeEvent idx:
                CurrentPlaylistItem = idx.Current;
                break;

            case PlayersListedBridgeEvent players:
                DiscoveredPlayers.Clear();
                foreach (var p in players.Players)
                {
                    DiscoveredPlayers.Add(p);
                }
                break;

            case PublicServersListedBridgeEvent servers when servers.Servers.Count > 0:
                PublicServers.Clear();
                foreach (var s in servers.Servers)
                {
                    PublicServers.Add(s);
                }
                break;

            case ConfigUpdatedBridgeEvent cfg:
                if (!string.IsNullOrWhiteSpace(cfg.Config.Room))
                {
                    RoomName = cfg.Config.Room;
                }
                ConfigReceived?.Invoke(cfg.Config);
                break;

            case ConnectionStateBridgeEvent conn:
                IsConnected = conn.Connected;
                ConnectionStatusText = conn.Status;
                if (!conn.Connected && Messages.Count == 0)
                {
                    Messages.Add(new SyncplayMessageItem
                    {
                        Text = "Syncplay core is offline. Check your server settings and click Save & Reconnect.",
                        IsMotd = true,
                    });
                }
                break;

            case SslUpdatedBridgeEvent ssl:
                IsSslEnabled = ssl.Enabled;
                break;
        }
    }

    private void OnBridgeEventReceived(BridgeEvent bridgeEvent)
    {
        _dispatchToUi(() => ApplyEvent(bridgeEvent));
    }

    [RelayCommand]
    private async Task SendChatAsync()
    {
        var text = ChatInput.Trim();
        if (string.IsNullOrEmpty(text))
        {
            return;
        }
        ChatInput = string.Empty;
        await _bridge.SendChatAsync(text);
    }

    [RelayCommand]
    private async Task ToggleReadyAsync()
    {
        IsReady = !IsReady;
        await _bridge.SetReadyAsync(IsReady);
    }

    [RelayCommand]
    private async Task JoinRoomAsync(string? room)
    {
        var trimmed = room?.Trim();
        if (string.IsNullOrEmpty(trimmed))
        {
            return;
        }
        await _bridge.SetRoomAsync(trimmed);
    }

    [RelayCommand]
    private Task OpenFileAsync(string? path) =>
        string.IsNullOrWhiteSpace(path) ? Task.CompletedTask : _bridge.OpenFileAsync(path);

    [RelayCommand]
    private Task OpenUrlAsync(string? url) =>
        string.IsNullOrWhiteSpace(url) ? Task.CompletedTask : _bridge.OpenUrlAsync(url);

    [RelayCommand]
    private Task PlayAsync() => _bridge.PlayAsync();

    [RelayCommand]
    private Task PauseAsync() => _bridge.PauseAsync();

    [RelayCommand]
    private Task SeekAsync(double seconds) => _bridge.SeekAsync(seconds);

    [RelayCommand]
    private Task UndoSeekAsync() => _bridge.UndoSeekAsync();

    [RelayCommand]
    private Task AddToPlaylistAsync(string? path) =>
        string.IsNullOrWhiteSpace(path) ? Task.CompletedTask : _bridge.AddToPlaylistAsync(path);

    [RelayCommand]
    private Task RemoveFromPlaylistAsync(int index) =>
        index >= 0 && index < Playlist.Count ? _bridge.RemoveFromPlaylistAsync(index) : Task.CompletedTask;

    [RelayCommand]
    private Task SelectPlaylistItemAsync(int index) =>
        index >= 0 && index < Playlist.Count ? _bridge.SelectPlaylistItemAsync(index) : Task.CompletedTask;

    [RelayCommand]
    private Task ShuffleRemainingAsync() => _bridge.ShufflePlaylistAsync(entire: false);

    [RelayCommand]
    private Task ShuffleEntireAsync() => _bridge.ShufflePlaylistAsync(entire: true);

    [RelayCommand]
    private Task UndoPlaylistAsync() => _bridge.UndoPlaylistAsync();

    [RelayCommand]
    private void DismissBannerError() => BannerError = null;
}
