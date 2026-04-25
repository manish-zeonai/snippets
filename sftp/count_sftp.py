import paramiko
import getpass
import stat

host = "s-d2b1c12f4fce42348.server.transfer.us-east-1.amazonaws.com"
username = "postcourier_user"
key_path = "./../postcourier_user"

# Passphrase prompt
passphrase = getpass.getpass("Enter private key passphrase: ")

# Load key
private_key = paramiko.RSAKey.from_private_key_file(key_path, password=passphrase)

# Connect
transport = paramiko.Transport((host, 22))
transport.connect(username=username, pkey=private_key)
sftp = paramiko.SFTPClient.from_transport(transport)

def is_dir(attr):
    return stat.S_ISDIR(attr.st_mode)

def count_all_files(start_path):
    total = 0
    queue = [start_path]

    while queue:
        path = queue.pop()

        try:
            items = sftp.listdir_attr(path)
        except:
            continue

        for item in items:
            if item.filename in (".", ".."):
                continue

            full_path = f"{path}/{item.filename}"

            if is_dir(item):
                queue.append(full_path)
            else:
                total += 1

    return total

# Count only inside /org
org_path = "org"

print(f"Counting files inside '{org_path}'...")
total_files = count_all_files(org_path)

print(f"\nTotal files inside /org: {total_files}")

sftp.close()
transport.close()
upd