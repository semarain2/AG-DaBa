# -*- coding: utf-8 -*-
"""Deploy all dashboards to FTP"""
import ftplib
import os
from pathlib import Path

# FTP Configuration
FTP_SERVER = "semarain.beget.tech"
FTP_USER = "semarain_da2"
FTP_PASS = "4K8xPF7Jg%Jn"
FTP_BASE_PATH = "/"

# Local paths
BASE_DIR = Path(r"e:\AG\Big Query Da analytic")

# Files and folders to upload
# Dashboard goes to root, production to subfolder
UPLOAD_ITEMS = [
    # Dashboard files go directly to root
    ("dashboard/index.html", "index.html"),
    ("dashboard/dashboard.js", "dashboard.js"),
    ("dashboard/styles.css", "styles.css"),
    ("dashboard/data", "data"),  # data folder
    # Production dashboard in subfolder
    ("production_dashboard", "production"),
]

def upload_file(ftp, local_path, remote_path):
    """Upload a single file"""
    print(f"  Uploading: {local_path.name}")
    with open(local_path, 'rb') as f:
        ftp.storbinary(f'STOR {remote_path}', f)

def upload_folder(ftp, local_folder, remote_folder):
    """Recursively upload a folder"""
    # Create remote folder
    try:
        ftp.mkd(remote_folder)
    except ftplib.error_perm:
        pass  # Folder exists
    
    ftp.cwd(remote_folder)
    
    for item in local_folder.iterdir():
        if item.is_file():
            # Skip certain files
            if item.suffix in ['.py', '.bat', '.pyc']:
                continue
            print(f"  Uploading: {remote_folder}/{item.name}")
            with open(item, 'rb') as f:
                ftp.storbinary(f'STOR {item.name}', f)
        elif item.is_dir():
            upload_folder(ftp, item, item.name)
    
    ftp.cwd('..')

def main():
    print("=" * 60)
    print("DEPLOYING DASHBOARDS TO FTP")
    print(f"Server: {FTP_SERVER}")
    print(f"Path: {FTP_BASE_PATH}")
    print("=" * 60)
    
    try:
        # Connect to FTP
        print("\nConnecting to FTP...")
        ftp = ftplib.FTP(FTP_SERVER)
        ftp.login(FTP_USER, FTP_PASS)
        ftp.encoding = 'utf-8'
        print("Connected!")
        
        # Navigate to base folder step by step
        path_parts = FTP_BASE_PATH.strip('/').split('/')
        for part in path_parts:
            try:
                ftp.cwd(part)
            except ftplib.error_perm:
                print(f"Creating directory: {part}")
                ftp.mkd(part)
                ftp.cwd(part)
        
        print(f"Working directory: {ftp.pwd()}")
        
        # Upload items
        for local_name, remote_name in UPLOAD_ITEMS:
            local_path = BASE_DIR / local_name
            
            if local_path.is_file():
                print(f"\nUploading file: {local_name}")
                upload_file(ftp, local_path, remote_name)
            elif local_path.is_dir():
                print(f"\nUploading folder: {local_name} -> {remote_name}/")
                # Go to base path first
                ftp.cwd(FTP_BASE_PATH)
                upload_folder(ftp, local_path, remote_name)
        
        ftp.quit()
        
        print("\n" + "=" * 60)
        print("DEPLOYMENT COMPLETE!")
        print("=" * 60)
        print(f"\nURL: https://doors.kg/analytics/")
        print("  - https://doors.kg/analytics/dashboard/")
        print("  - https://doors.kg/analytics/production/")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
