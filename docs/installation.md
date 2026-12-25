# Installation

Use PowerShell from a checkout on Windows. Run the [quick start](../README.md#quick-start) with Python 3.11.9. If Python resolves to another version use `py -3.11 -m venv .venv`. The pinned requirements include pywin32. No activation, GPU runtime, ML weights or changes to other Python environments are needed.

```powershell
.venv\Scripts\python -m pip check
.venv\Scripts\python -c "import win32com.client as w; print(w.Dispatch('Photoshop.Application').DoJavaScript('app.version'))"
```

The second command starts the registered Photoshop application. Complete any first-run dialogs before assembly. If registration is unavailable, repair Photoshop through its installer. Run from the checkout root so the config and JSX paths resolve. Use an interactive Windows session and a writable local output folder. Keep source and output files closed during a run.
