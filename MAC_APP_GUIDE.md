# F1 Race Replay - macOS Distribution Guide

This guide explains how to compile the F1 Race Replay application into a standalone `.app` bundle or a CLI executable that you can share with other macOS users.

## 🏗️ Quick Build Instructions

Locally, you can run the provided build script:

```bash
./create_app.sh
```

This will:
1. Ensure `pyinstaller` is installed in your virtual environment.
2. Package the Python code, assets (images, resources), and dependencies into a standalone bundle.
3. Output the results in the `dist/` directory.

## 📦 Distribution Formats

After running the build script, look in the `dist/` folder:

1. **`F1 Race Replay.zip`**: **The recommended way to share.** This contains the `.app` bundle pre-packaged for sharing.
2. **`F1 Race Replay.app`**: The standard macOS application bundle.
3. **`F1 Race Replay CLI/`**: A folder containing the CLI version for power users.

## 🚀 Sending to other users

To send the application to another Mac user:

1. Send them the **`dist/F1 Race Replay.zip`** file created by the build script.
2. The zip includes a **`HOW_TO_RUN.txt`** with these instructions.
3. The recipient just needs to unzip it and follow the text guide inside.

### ⚠️ Security Note (Gatekeeper)
Since the app is not digitally signed with an Apple Developer ID, macOS will block it by default. Recipients should follow these steps the first time:
1. **Right-click** (or Control-click) the app and select **Open**.
2. A dialog will appear saying it's from an unidentified developer. Click **Open** again.
3. Subsequent launches can be done by double-clicking normally.

## 🛠️ Technical Details

We use **PyInstaller** with a custom `.spec` file (`f1_replay.spec`) to handle:
- **Assets**: The `images` and `resources` folders are bundled inside the app.
- **Dependencies**: Libraries like `arcade`, `fastf1`, `pandas`, and `matplotlib` are included.
- **Path Handling**: The code has been updated to use a utility (`src/lib/path_utils.py`) that detects if it's running inside a bundle and finds assets accordingly.

## 🔄 Refreshing Data
The app still requires an internet connection to fetch F1 telemetry data if it hasn't been cached already. The cache is stored in `~/.fastf1-cache` or the local `.fastf1-cache` directory.
