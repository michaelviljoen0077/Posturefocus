"""
Setup script for PostureFocus
Checks dependencies and prepares the environment
"""

import sys
import subprocess
import importlib.util
from pathlib import Path


def check_python_version():
    """Check if Python version is sufficient"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"❌ Python 3.8+ required. Current version: {version.major}.{version.minor}")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_package(package_name, import_name=None):
    """Check if a package is installed"""
    if import_name is None:
        import_name = package_name
    
    spec = importlib.util.find_spec(import_name)
    return spec is not None


def install_dependencies():
    """Install required dependencies"""
    print("\nInstalling dependencies...")
    print("This may take a few minutes...\n")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("\n✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("\n❌ Failed to install dependencies")
        return False


def create_directories():
    """Create required directories"""
    print("\nCreating directories...")
    
    directories = ['data', 'exports', 'models', 'logs']
    
    for directory in directories:
        path = Path(directory)
        path.mkdir(exist_ok=True)
        print(f"✅ {directory}/")
    
    return True


def verify_installation():
    """Verify that all required packages are installed"""
    print("\nVerifying installation...")
    
    packages = {
        'opencv-python': 'cv2',
        'ultralytics': 'ultralytics',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'plotly': 'plotly',
        'plyer': 'plyer',
    }
    
    all_installed = True
    for package, import_name in packages.items():
        if check_package(package, import_name):
            print(f"✅ {package}")
        else:
            print(f"❌ {package} not found")
            all_installed = False
    
    return all_installed


def test_camera():
    """Test if camera is accessible"""
    print("\nTesting camera access...")
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("❌ Camera not accessible")
            print("   Please check:")
            print("   - Camera is connected")
            print("   - Camera permissions are granted")
            print("   - No other application is using the camera")
            return False
        
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            print("✅ Camera is working")
            return True
        else:
            print("❌ Failed to capture frame from camera")
            return False
    
    except Exception as e:
        print(f"❌ Error testing camera: {e}")
        return False


def download_models():
    """Download YOLO models"""
    print("\nPreparing YOLO models...")
    print("Models will be downloaded automatically on first run.")
    print("This may take a few minutes depending on your internet connection.")
    
    try:
        from ultralytics import YOLO
        
        # Try to load models (will download if not present)
        print("\nDownloading pose detection model...")
        YOLO('yolov8n-pose.pt')
        print("✅ Pose model ready")
        
        print("\nDownloading object detection model...")
        YOLO('yolov8n.pt')
        print("✅ Object detection model ready")
        
        return True
    
    except Exception as e:
        print(f"⚠️ Models will be downloaded on first run: {e}")
        return True  # Not a critical error


def main():
    """Run setup process"""
    print("=" * 60)
    print("PostureFocus Setup")
    print("=" * 60)
    print()
    
    steps = [
        ("Checking Python version", check_python_version),
        ("Installing dependencies", install_dependencies),
        ("Creating directories", create_directories),
        ("Verifying installation", verify_installation),
        ("Testing camera", test_camera),
        ("Downloading models", download_models),
    ]
    
    results = []
    for step_name, step_func in steps:
        try:
            result = step_func()
            results.append((step_name, result))
        except Exception as e:
            print(f"❌ Error in {step_name}: {e}")
            results.append((step_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Setup Summary")
    print("=" * 60)
    
    all_passed = all(result for _, result in results)
    
    for step_name, result in results:
        status = "✅" if result else "❌"
        print(f"{status} {step_name}")
    
    print("\n" + "=" * 60)
    
    if all_passed:
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("  1. Review configuration in config.json")
        print("  2. Start monitoring: python main.py monitor")
        print("  3. Or use the launcher: python launcher.py")
        print("\nFor help, see QUICKSTART.md")
    else:
        print("\n⚠️ Setup completed with some issues.")
        print("Please address the failed steps before using the application.")
    
    print()


if __name__ == "__main__":
    main()
