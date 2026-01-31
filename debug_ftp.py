"""List FTP contents to debug path"""
import ftplib
import os

FTP_SERVER = "semarain.beget.tech"
FTP_USER = "semarain_da2"
FTP_PASS = "4K8xPF7Jg%Jn"

def list_ftp():
    print(f"Connecting to {FTP_SERVER}...")
    ftp = ftplib.FTP(FTP_SERVER)
    ftp.login(FTP_USER, FTP_PASS)
    ftp.encoding = 'utf-8'
    
    print(f"Current directory: {ftp.pwd()}")
    print("\nListing contents:")
    ftp.retrlines('LIST')
    
    try:
        print("\nListing 'dashboard' if exists:")
        ftp.cwd('dashboard')
        print(f"Current directory: {ftp.pwd()}")
        ftp.retrlines('LIST')
    except Exception as e:
        print(f"Could not enter 'dashboard': {e}")

    try:
        ftp.cwd('/') # Back to root
        print("\nListing 'itmaster' if exists:")
        ftp.cwd('itmaster')
        print(f"Current directory: {ftp.pwd()}")
        ftp.retrlines('LIST')
    except Exception as e:
        print(f"Could not enter 'itmaster': {e}")
        
    ftp.quit()

if __name__ == "__main__":
    list_ftp()
