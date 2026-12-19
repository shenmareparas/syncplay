using System.ComponentModel;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Navigation;
using SyncplayWin.Core.ViewModels;

namespace SyncplayWin.Views;

public sealed partial class RoomsPage : Page
{
    public MainViewModel? ViewModel { get; private set; }

    public RoomsPage()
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

        ViewModel = e.Parameter as MainViewModel;
        if (ViewModel is not null)
        {
            RoomSearchBox.Text = ViewModel.RoomSearchText;
            ViewModel.PropertyChanged += OnViewModelPropertyChanged;
            RefreshRooms();
        }
    }

    protected override void OnNavigatedFrom(NavigationEventArgs e)
    {
        base.OnNavigatedFrom(e);
        if (ViewModel is not null)
        {
            ViewModel.PropertyChanged -= OnViewModelPropertyChanged;
        }
    }

    private void OnViewModelPropertyChanged(object? sender, PropertyChangedEventArgs e)
    {
        if (e.PropertyName is nameof(MainViewModel.FilteredRooms) or nameof(MainViewModel.Rooms) or nameof(MainViewModel.RoomName))
        {
            RefreshRooms();
        }
    }

    private void RefreshRooms()
    {
        if (ViewModel is not null)
        {
            RoomsListView.ItemsSource = ViewModel.FilteredRooms;
        }
    }

    private void RoomSearchBox_TextChanged(AutoSuggestBox sender, AutoSuggestBoxTextChangedEventArgs args)
    {
        if (ViewModel is not null)
        {
            ViewModel.RoomSearchText = sender.Text;
        }
    }

    private async void JoinButton_Click(object sender, RoutedEventArgs e)
    {
        if (ViewModel is not null && sender is FrameworkElement { Tag: string room })
        {
            await ViewModel.JoinRoomCommand.ExecuteAsync(room);
        }
    }
}
