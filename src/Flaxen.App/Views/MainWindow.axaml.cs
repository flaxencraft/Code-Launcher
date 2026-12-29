using Avalonia.Controls;
using Flaxen.Core.ViewModels;

namespace Flaxen.App.Views;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        SizeChanged += (_, e) => (DataContext as MainViewModel)?.SetWidth(e.NewSize.Width);
    }
}
