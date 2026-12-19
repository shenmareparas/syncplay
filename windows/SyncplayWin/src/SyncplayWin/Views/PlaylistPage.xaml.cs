using System.Collections.Specialized;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Navigation;
using SyncplayWin.Core.ViewModels;
using SyncplayWin.Helpers;

namespace SyncplayWin.Views;

public sealed partial class PlaylistPage : Page
{
    public MainViewModel? ViewModel { get; private set; }

    public PlaylistPage()
    {
        InitializeComponent();
    }

    protected override void OnNavigatedTo(NavigationEventArgs e)
    {
        base.OnNavigatedTo(e);
        if (ViewModel is not null)
        {
            ViewModel.Playlist.CollectionChanged -= Playlist_CollectionChanged;
        }

        ViewModel = e.Parameter as MainViewModel;
        if (ViewModel is not null)
        {
            PlaylistListView.ItemsSource = ViewModel.Playlist;
            ViewModel.Playlist.CollectionChanged += Playlist_CollectionChanged;
            UpdateEmptyState();
        }
    }

    protected override void OnNavigatedFrom(NavigationEventArgs e)
    {
        base.OnNavigatedFrom(e);
        if (ViewModel is not null)
        {
            ViewModel.Playlist.CollectionChanged -= Playlist_CollectionChanged;
        }
    }

    private void Playlist_CollectionChanged(object? sender, NotifyCollectionChangedEventArgs e)
    {
        UpdateEmptyState();
    }

    private void UpdateEmptyState()
    {
        var hasItems = ViewModel is { Playlist.Count: > 0 };
        EmptyStatePanel.Visibility = hasItems ? Visibility.Collapsed : Visibility.Visible;
        PlaylistListView.Visibility = hasItems ? Visibility.Visible : Visibility.Collapsed;
    }

    private async void AddToPlaylistButton_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is null || App.CurrentApp.MainWindow is null)
        {
            return;
        }

        var path = await FilePickerHelper.PickFileAsync(App.CurrentApp.MainWindow);
        if (!string.IsNullOrWhiteSpace(path))
        {
            await ViewModel.AddToPlaylistCommand.ExecuteAsync(path);
        }
    }

    private int GetIndex(object sender)
    {
        if (ViewModel is null || sender is not FrameworkElement { Tag: string item })
        {
            return -1;
        }
        return ViewModel.Playlist.IndexOf(item);
    }

    private async void PlayItemButton_Click(object sender, RoutedEventArgs e)
    {
        var idx = GetIndex(sender);
        if (idx >= 0 && ViewModel is not null)
        {
            await ViewModel.SelectPlaylistItemCommand.ExecuteAsync(idx);
        }
    }

    private async void ContextPlay_Click(object sender, RoutedEventArgs e)
    {
        var idx = GetIndex(sender);
        if (idx >= 0 && ViewModel is not null)
        {
            await ViewModel.SelectPlaylistItemCommand.ExecuteAsync(idx);
        }
    }

    private async void RemoveItemButton_Click(object sender, RoutedEventArgs e)
    {
        var idx = GetIndex(sender);
        if (idx >= 0 && ViewModel is not null)
        {
            await ViewModel.RemoveFromPlaylistCommand.ExecuteAsync(idx);
        }
    }

    private async void ContextRemove_Click(object sender, RoutedEventArgs e)
    {
        var idx = GetIndex(sender);
        if (idx >= 0 && ViewModel is not null)
        {
            await ViewModel.RemoveFromPlaylistCommand.ExecuteAsync(idx);
        }
    }

    private async void ShuffleRemaining_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is not null)
        {
            await ViewModel.ShuffleRemainingCommand.ExecuteAsync(null);
        }
    }

    private async void ShuffleEntire_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is not null)
        {
            await ViewModel.ShuffleEntireCommand.ExecuteAsync(null);
        }
    }

    private async void UndoPlaylist_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is not null)
        {
            await ViewModel.UndoPlaylistCommand.ExecuteAsync(null);
        }
    }
}
