# -*- coding: utf-8 -*-
"""Deploy Kanban 103 to FTP"""
import ftplib
import os
from pathlib import Path

# FTP Configuration (from deploy_ftp.py)
FTP_SERVER = "semarain.beget.tech"
FTP_USER = "semarain_da2"
FTP_PASS = "4K8xPF7Jg%Jn"
FTP_BASE_PATH = "/kanban103" # Target folder

# Local paths
BASE_DIR = Path(r"e:\AG\Big Query Da analytic")
LOCAL_FOLDER = BASE_DIR / "kanban103"

def upload_folder(ftp, local_folder):
    """Recursively upload a folder"""
    print(f"Entering folder: {local_folder.name}")
    
    for item in local_folder.iterdir():
        if item.is_file():
            print(f"  Uploading: {item.name}")
            with open(item, 'rb') as f:
                ftp.storbinary(f'STOR {item.name}', f)
        elif item.is_dir():
            try:
                ftp.mkd(item.name)
            except:
                pass
            ftp.cwd(item.name)
            upload_folder(ftp, item)
            ftp.cwd('..')

def main():
    print("=" * 60)
    print("DEPLOYING KANBAN 103")
    print(f"Server: {FTP_SERVER}")
    print(f"Target: {FTP_BASE_PATH}")
    print("=" * 60)
    
    try:
        # Connect to FTP
        print("\nConnecting to FTP...")
        ftp = ftplib.FTP(FTP_SERVER)
        ftp.login(FTP_USER, FTP_PASS)
        ftp.encoding = 'utf-8'
        print("Connected!")
        
        # Create/Navigate to base folder
        try:
            ftp.mkd(FTP_BASE_PATH)
        except:
            pass
            
        ftp.cwd(FTP_BASE_PATH)
        
        # Upload
        upload_folder(ftp, LOCAL_FOLDER)
        
        ftp.quit()
        
        print("\n" + "=" * 60)
        print("DEPLOYMENT COMPLETE!")
        print("=" * 60)
        print(f"\nURL: https://doors.kg/analytics/kanban103/")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    main()
