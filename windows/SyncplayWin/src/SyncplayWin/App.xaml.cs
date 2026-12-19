using Microsoft.UI.Dispatching;
using Microsoft.UI.Xaml;
using SyncplayWin.Core.Services;
using SyncplayWin.Core.ViewModels;

namespace SyncplayWin;

public partial class App : Application
{
    public static App CurrentApp => (App)Current;

    public SyncplayBridgeService BridgeService { get; }
    public MainViewModel MainViewModel { get; private set; } = null!;
    public SettingsViewModel SettingsViewModel { get; private set; } = null!;
    public MainWindow? MainWindow { get; private set; }

    public App()
    {
        InitializeComponent();
        BridgeService = new SyncplayBridgeService();
    }

    protected override void OnLaunched(LaunchActivatedEventArgs args)
    {
        var dispatcherQueue = DispatcherQueue.GetForCurrentThread();
        MainViewModel = new MainViewModel(
            BridgeService,
            action =>
            {
                if (dispatcherQueue.HasThreadAccess)
                {
                    action();
                }
                else
                {
                    dispatcherQueue.TryEnqueue(() => action());
                }
            });

        SettingsViewModel = new SettingsViewModel(BridgeService, MainViewModel);

        MainWindow = new MainWindow(MainViewModel, SettingsViewModel);
        MainWindow.Closed += OnMainWindowClosed;
        MainWindow.Activate();
    }

    private async void OnMainWindowClosed(object sender, WindowEventArgs args)
    {
        await BridgeService.DisposeAsync();
    }
}
