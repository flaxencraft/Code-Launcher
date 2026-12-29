using System.Windows.Input;

namespace Flaxen.Core.ViewModels;

/// <summary>Window-wide confirmation prompt and message bar.</summary>
public sealed class DialogViewModel : ObservableObject
{
    private TaskCompletionSource<bool>? _pending;
    private bool _isOpen, _isError;
    private string _title = "", _message = "", _confirmText = "", _notice = "";

    public DialogViewModel()
    {
        AcceptCommand = new Command(() => Close(true));
        CancelCommand = new Command(() => Close(false));
        DismissCommand = new Command(() => Notice = "");
    }

    public bool IsOpen { get => _isOpen; private set => Set(ref _isOpen, value); }
    public string Title { get => _title; private set => Set(ref _title, value); }
    public string Message { get => _message; private set => Set(ref _message, value); }
    public string ConfirmText { get => _confirmText; private set => Set(ref _confirmText, value); }
    public string Notice { get => _notice; private set => Set(ref _notice, value); }
    public bool IsError { get => _isError; private set => Set(ref _isError, value); }
    public ICommand AcceptCommand { get; }
    public ICommand CancelCommand { get; }
    public ICommand DismissCommand { get; }

    public void Notify(string message, bool isError = false) { IsError = isError; Notice = message; }

    public Task<bool> ConfirmAsync(string title, string message, string confirmText)
    {
        Close(false); // only one question at a time
        Title = title; Message = message; ConfirmText = confirmText;
        _pending = new();
        IsOpen = true;
        return _pending.Task;
    }

    private void Close(bool accepted)
    {
        var pending = _pending;
        _pending = null;
        IsOpen = false;
        pending?.TrySetResult(accepted);
    }
}
