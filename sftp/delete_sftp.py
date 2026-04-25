import paramiko
import getpass

host = "s-ca6078f3a355480aa.server.transfer.ap-southeast-2.amazonaws.com"
username = "postcourier_user"
key_path = "./../postcourier_user"
target_dir = "org/PC-2020-2029"

# Prompt securely for passphrase
passphrase = getpass.getpass("Enter private key passphrase: ")

# Load key with passphrase
key = paramiko.RSAKey.from_private_key_file(key_path, password=passphrase)

transport = paramiko.Transport((host, 22))
transport.connect(username=username, pkey=key)
sftp = paramiko.SFTPClient.from_transport(transport)

def remove_dir_recursive(sftp, path):
    """Recursively delete all files and subdirectories in given path"""
    for item in sftp.listdir_attr(path):
        item_path = f"{path}/{item.filename}"
        if str(item).startswith("d"):
            remove_dir_recursive(sftp, item_path)
        else:
            sftp.remove(item_path)
    sftp.rmdir(path)

# Delete all folders inside target_dir, keep parent
for folder in sftp.listdir(target_dir):
    remove_dir_recursive(sftp, f"{target_dir}/{folder}")
    print(f"Deleted: {target_dir}/{folder}")

sftp.close()
transport.close()
print(f"\n All folders inside {target_dir} deleted.")
