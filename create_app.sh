#!/bin/bash

# Configuration
APP_NAME="F1 Race Replay"
SPEC_FILE="f1_replay.spec"
VENV_PATH=".venv"

echo "🚀 Starting build process for $APP_NAME..."

# Ensure we are in the right directory
cd "$(dirname "$0")"

# Clean previous builds
echo "🧹 Cleaning previous builds..."
# Use a more robust clean
rm -rf dist build 2>/dev/null || true
mkdir -p dist

# Check if venv exists
if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Virtual environment not found at $VENV_PATH"
    exit 1
fi

# Install PyInstaller if not present
echo "pip checking PyInstaller..."
"$VENV_PATH/bin/pip" install pyinstaller

# Run PyInstaller
echo "🛠️ Running PyInstaller..."
"$VENV_PATH/bin/pyinstaller" --noconfirm --clean "$SPEC_FILE"

# Fix arcade VERSION issue if it exists as a directory
echo "🔧 Checking for arcade VERSION directory issue..."
find dist -name "VERSION" -type d | grep "arcade/VERSION" | while read -r dir; do
    if [ -f "$dir/VERSION" ]; then
        echo "   Fixing $dir"
        mv "$dir/VERSION" "$dir.tmp"
        rm -rf "$dir"
        mv "$dir.tmp" "$dir"
    fi
done

echo "🛡️ Re-signing for macOS Security Policy..."
# On ARM Macs, all binaries and libraries MUST be signed. 
# We sign everything individually from bottom to top.
if command -v codesign >/dev/null 2>&1; then
    echo "   Signing all libraries and binaries in dist..."
    # Sign all libraries (.so, .dylib) and executables
    find dist -type f \( -name "*.so" -o -name "*.dylib" -o -perm +111 \) -exec codesign --force --sign - --timestamp=none {} 2>/dev/null \;
    
    echo "   Signing App Bundle..."
    codesign --force --deep --sign - --timestamp=none "dist/$APP_NAME.app" 2>/dev/null || true
fi

echo "--------------------------------------------------"
if [ -d "dist/$APP_NAME.app" ]; then
    echo "📦 Packaging for distribution..."
    
    # Create an instruction file inside dist
    cat <<EOF > "dist/HOW_TO_RUN.txt"
🏎️ F1 RACE REPLAY - macOS INSTRUCTIONS 🏁

To run this app on your Mac:

1. Right-Click (or Control-Click) the "F1 Race Replay" app icon.
2. Select "Open" from the menu.
3. A security warning will appear (since the app isn't signed with an Apple Developer ID).
4. Click "Open" again.

After doing this once, you can just double-click the app normally!

Note: If you see an error saying the app is "damaged", simply repeat the 
Right-Click -> Open steps above. This is a common macOS security behavior 
for un-signed apps.

TERMINAL USERS:
If you want to run with flags (e.g. --year 2024), run the binary inside the app:
./F1\ Race\ Replay.app/Contents/MacOS/f1-race-replay-cli --year 2024

Enjoy!
EOF

    cd dist
    zip -r -q "$APP_NAME.zip" "$APP_NAME.app" "HOW_TO_RUN.txt"
    cd ..

    echo "--------------------------------------------------"
    echo "✅ Success! macOS App bundle created at: dist/$APP_NAME.app"
    echo "🎁 Single file for sharing: dist/$APP_NAME.zip (Includes instructions!)"
    echo "--------------------------------------------------"
    echo ""
    echo "🚀 HOW TO TEST LOCALLY:"
    echo "   To run GUI normally:"
    echo "     open \"dist/$APP_NAME.app\""
    echo ""
    echo "   To run with flags (e.g. --year 2024) and see logs:"
    echo "     ./dist/\"$APP_NAME.app\"/Contents/MacOS/f1-race-replay-cli --year 2024"
    echo ""
    echo "🚀 HOW TO SHARE WITH FRIENDS:"
    echo "1. Send them 'dist/$APP_NAME.zip'."
    echo "2. Tell them to follow the 'HOW_TO_RUN.txt' inside the zip."
    echo "--------------------------------------------------"
else
    echo "❌ Build failed. Check the output above for errors."
    exit 1
fi
