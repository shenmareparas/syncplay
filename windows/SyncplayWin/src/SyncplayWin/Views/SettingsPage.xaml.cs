using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Navigation;
using SyncplayWin.Core.Models;
using SyncplayWin.Core.ViewModels;
using SyncplayWin.Helpers;

namespace SyncplayWin.Views;

public sealed partial class SettingsPage : Page
{
    public SettingsViewModel? ViewModel { get; private set; }

    public SettingsPage()
    {
        InitializeComponent();
    }

    protected override void OnNavigatedTo(NavigationEventArgs e)
    {
        base.OnNavigatedTo(e);
        if (ViewModel is not null)
        {
            ViewModel.PropertyChanged -= OnViewModelPropertyChanged;
        }

        ViewModel = e.Parameter as SettingsViewModel;
        if (ViewModel is null)
        {
            return;
        }

        ViewModel.PropertyChanged += OnViewModelPropertyChanged;
        ServerAddressComboBox.ItemsSource = ViewModel.PublicServers;
        DiscoveredPlayersComboBox.ItemsSource = ViewModel.DiscoveredPlayers;

        PopulateFields();
    }

    protected override void OnNavigatedFrom(NavigationEventArgs e)
    {
        base.OnNavigatedFrom(e);
        if (ViewModel is not null)
        {
            ViewModel.PropertyChanged -= OnViewModelPropertyChanged;
        }
    }

    private void OnViewModelPropertyChanged(object? sender, System.ComponentModel.PropertyChangedEventArgs e)
    {
        if (e.PropertyName == nameof(SettingsViewModel.StatusMessage) && ViewModel?.StatusMessage is { Length: > 0 } msg)
        {
            SettingsInfoBar.Message = msg;
            SettingsInfoBar.Severity = msg.StartsWith("Disconnected", StringComparison.OrdinalIgnoreCase)
                ? InfoBarSeverity.Error
                : InfoBarSeverity.Success;
            SettingsInfoBar.IsOpen = true;
        }
    }

    private void PopulateFields()
    {
        if (ViewModel is null)
        {
            return;
        }

        ServerAddressComboBox.Text = ViewModel.ServerAddress;
        UsernameTextBox.Text = ViewModel.Username;
        DefaultRoomTextBox.Text = ViewModel.DefaultRoom;
        PlayerPathTextBox.Text = ViewModel.PlayerPath;
        SharedPlaylistsToggle.IsOn = ViewModel.EnableSharedPlaylists;
        PauseOnLeaveToggle.IsOn = ViewModel.PauseOnLeave;
        UnpauseIfAlreadyReadyToggle.IsOn = ViewModel.UnpauseIfAlreadyReady;
        SlowOnDesyncToggle.IsOn = ViewModel.SlowOnDesync;
        RewindOnDesyncToggle.IsOn = ViewModel.RewindOnDesync;
        ChatInputEnabledToggle.IsOn = ViewModel.ChatInputEnabled;
        ShowOsdToggle.IsOn = ViewModel.ShowOsd;

        foreach (var item in PrivacyModeComboBox.Items.OfType<ComboBoxItem>())
        {
            if (string.Equals(item.Tag as string, ViewModel.FilenamePrivacyMode, StringComparison.OrdinalIgnoreCase))
            {
                PrivacyModeComboBox.SelectedItem = item;
                break;
            }
        }
    }

    private void PushFieldsToViewModel()
    {
        if (ViewModel is null)
        {
            return;
        }

        ViewModel.ServerAddress = ServerAddressComboBox.Text;
        ViewModel.Username = UsernameTextBox.Text;
        ViewModel.DefaultRoom = DefaultRoomTextBox.Text;
        ViewModel.PlayerPath = PlayerPathTextBox.Text;
        ViewModel.EnableSharedPlaylists = SharedPlaylistsToggle.IsOn;
        ViewModel.PauseOnLeave = PauseOnLeaveToggle.IsOn;
        ViewModel.UnpauseIfAlreadyReady = UnpauseIfAlreadyReadyToggle.IsOn;
        ViewModel.SlowOnDesync = SlowOnDesyncToggle.IsOn;
        ViewModel.RewindOnDesync = RewindOnDesyncToggle.IsOn;
        ViewModel.ChatInputEnabled = ChatInputEnabledToggle.IsOn;
        ViewModel.ShowOsd = ShowOsdToggle.IsOn;

        if (PrivacyModeComboBox.SelectedItem is ComboBoxItem { Tag: string tag })
        {
            ViewModel.FilenamePrivacyMode = tag;
        }
    }

    private void DiscoveredPlayersComboBox_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (DiscoveredPlayersComboBox.SelectedItem is DiscoveredPlayer player)
        {
            PlayerPathTextBox.Text = player.Path;
        }
    }

    private async void BrowsePlayerButton_Click(object sender, RoutedEventArgs e)
    {
        if (App.CurrentApp.MainWindow is null)
        {
            return;
        }

        var path = await FilePickerHelper.PickFileAsync(App.CurrentApp.MainWindow, new[] { ".exe" });
        if (!string.IsNullOrWhiteSpace(path))
        {
            PlayerPathTextBox.Text = path;
        }
    }

    private async void SaveAndApplyButton_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is null)
        {
            return;
        }

        PushFieldsToViewModel();
        await ViewModel.SaveAndApplyCommand.ExecuteAsync(null);
        SettingsInfoBar.Message = ViewModel.StatusMessage ?? "Settings saved.";
        SettingsInfoBar.IsOpen = true;
    }

    private async void SaveAndReconnectButton_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is null)
        {
            return;
        }

        PushFieldsToViewModel();
        await ViewModel.ReconnectCommand.ExecuteAsync(null);
        SettingsInfoBar.Message = ViewModel.StatusMessage ?? "Reconnecting…";
        SettingsInfoBar.IsOpen = true;
    }
}
