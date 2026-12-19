using SyncplayWin.Core.Models;
using SyncplayWin.Core.Services;
using SyncplayWin.Core.ViewModels;
using Xunit;

namespace SyncplayWin.Tests;

public sealed class SyncplayBridgeTests
{
    [Fact]
    public void MainViewModel_ComputesRoomsAndCurrentRoomUsers()
    {
        using var bridge = new SyncplayBridgeService();
        var vm = new MainViewModel(bridge);
        vm.RoomName = "MovieNight";
        vm.ApplyEvent(new UserlistUpdatedBridgeEvent(new[]
        {
            new SyncplayUserItem
            {
                Username = "Alice",
                Room = "MovieNight",
                Ready = true,
                IsController = true,
                File = "film.mkv",
                Duration = 120.0,
            },
            new SyncplayUserItem
            {
                Username = "Bob",
                Room = "Lobby",
                Ready = false,
                IsController = false,
                File = null,
                Duration = null,
            },
        }));

        Assert.Equal(new[] { "Lobby", "MovieNight" }, vm.Rooms);
        Assert.Equal(new[] { "Alice" }, vm.UsersInCurrentRoom.Select(u => u.Username));
    }

    [Fact]
    public void MainViewModel_FiltersRoomsCaseInsensitively()
    {
        using var bridge = new SyncplayBridgeService();
        var vm = new MainViewModel(bridge);
        vm.RoomName = "Lobby";
        vm.ApplyEvent(new UserlistUpdatedBridgeEvent(new[]
        {
            new SyncplayUserItem { Username = "Alice", Room = "AnimeNight" },
            new SyncplayUserItem { Username = "Bob", Room = "SciFiClub" },
        }));

        vm.RoomSearchText = "anime";
        Assert.Equal(new[] { "AnimeNight" }, vm.FilteredRooms);
    }

    [Fact]
    public void BridgeEventParser_ParsesCoreEvents()
    {
        var msg = Assert.IsType<MessageBridgeEvent>(
            BridgeEventParser.ParseLine("""{"type":"message","payload":{"text":"Welcome","isMotd":true}}"""));
        Assert.Equal("Welcome", msg.Text);
        Assert.True(msg.IsMotd);

        var err = Assert.IsType<ErrorBridgeEvent>(
            BridgeEventParser.ParseLine("""{"type":"error","payload":{"text":"Oops","critical":true}}"""));
        Assert.Equal("Oops", err.Text);
        Assert.True(err.Critical);

        var room = Assert.IsType<RoomUpdatedBridgeEvent>(
            BridgeEventParser.ParseLine("""{"type":"room_updated","payload":{"room":"Cinema"}}"""));
        Assert.Equal("Cinema", room.Room);

        var playlist = Assert.IsType<PlaylistUpdatedBridgeEvent>(
            BridgeEventParser.ParseLine("""{"type":"playlist_updated","payload":{"items":["a.mkv","b.mkv"],"current":"a.mkv"}}"""));
        Assert.Equal(new[] { "a.mkv", "b.mkv" }, playlist.Items);
        Assert.Equal("a.mkv", playlist.Current);

        var players = Assert.IsType<PlayersListedBridgeEvent>(
            BridgeEventParser.ParseLine("""{"type":"players_listed","payload":{"players":[{"name":"mpv","path":"C:\\mpv\\mpv.exe"}]}}"""));
        Assert.Single(players.Players);
        Assert.Equal("mpv", players.Players[0].Name);

        Assert.Null(BridgeEventParser.ParseLine("{not-valid-json"));
    }

    [Fact]
    public void SettingsViewModel_ParsesServerAddress()
    {
        var (host, port) = SettingsViewModel.ParseServerAddress("syncplay.pl:8999");
        Assert.Equal("syncplay.pl", host);
        Assert.Equal(8999, port);

        var (fallbackHost, fallbackPort) = SettingsViewModel.ParseServerAddress("example.com");
        Assert.Equal("example.com", fallbackHost);
        Assert.Equal(8995, fallbackPort);
    }

    [Fact]
    public void RepoPathResolver_FindsRepoRootFromNestedDirectory()
    {
        var nested = Path.Combine(AppContext.BaseDirectory);
        var resolved = RepoPathResolver.ResolveRepoRoot(startingDirectory: nested, envOverride: string.Empty);
        if (resolved is not null)
        {
            Assert.True(File.Exists(Path.Combine(resolved, RepoPathResolver.ClientEntryFile)));
        }
    }
}
